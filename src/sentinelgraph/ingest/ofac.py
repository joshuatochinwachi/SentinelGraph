"""OFAC SDN Advanced XML parser and versioned label snapshot loader (T1.4)."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx
from sqlalchemy import Connection, text

EVM_ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


@dataclass(frozen=True)
class OfacEvmEntry:
    """Normalized EVM address entry extracted from OFAC SDN_ADVANCED.XML."""

    address: str
    party_ref: str
    tickers: list[str]
    listed_at: date | None


@dataclass(frozen=True)
class OfacParseResult:
    """Parsed OFAC SDN snapshot metadata and unique EVM entries."""

    sha256: str
    published_at: date | None
    entries: list[OfacEvmEntry]


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def download_ofac_xml(url: str, dest: Path, timeout: float = 120.0) -> Path:
    """Stream OFAC SDN_ADVANCED.XML to `dest`."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, timeout=timeout, follow_redirects=True) as resp:
        resp.raise_for_status()
        with dest.open("wb") as f:
            for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                f.write(chunk)
    return dest


def parse_ofac_xml(xml_path: Path) -> OfacParseResult:
    """Stream-parse SDN_ADVANCED.XML for Digital Currency Address EVM entries."""
    sha256 = hashlib.sha256()
    with xml_path.open("rb") as f:
        while chunk := f.read(1024 * 256):
            sha256.update(chunk)

    feature_type_names: dict[str, str] = {}
    evm_map: dict[str, tuple[str, set[str]]] = {}
    published_at: date | None = None

    for _, elem in ET.iterparse(xml_path, events=("end",)):
        tag = _strip_ns(elem.tag)
        if tag == "DateOfIssue" and published_at is None:
            parts = {_strip_ns(c.tag): (c.text or "").strip() for c in elem}
            if all(k in parts and parts[k].isdigit() for k in ("Year", "Month", "Day")):
                published_at = date(int(parts["Year"]), int(parts["Month"]), int(parts["Day"]))
        elif tag == "FeatureType":
            fid = elem.attrib.get("ID")
            fname = (elem.text or "").strip()
            if fid and fname:
                feature_type_names[fid] = fname
        elif tag == "DistinctParty":
            party_ref = elem.attrib.get("FixedRef") or elem.attrib.get("ID") or ""
            for feat in elem.iter():
                if _strip_ns(feat.tag) != "Feature":
                    continue
                ft_id = feat.attrib.get("FeatureTypeID", "")
                ft_name = feature_type_names.get(ft_id, "")
                if not ft_name.startswith("Digital Currency Address"):
                    continue
                ticker = ft_name.replace("Digital Currency Address - ", "").strip()
                addr_val: str | None = None
                for child in feat.iter():
                    if _strip_ns(child.tag) == "VersionDetail" and child.text:
                        addr_val = child.text.strip()
                        break
                if addr_val and EVM_ADDR_RE.match(addr_val):
                    norm = addr_val.lower()
                    if norm in evm_map:
                        evm_map[norm][1].add(ticker)
                    else:
                        evm_map[norm] = (party_ref, {ticker})
            elem.clear()

    entries = [
        OfacEvmEntry(
            address=addr,
            party_ref=party_ref,
            tickers=sorted(tickers),
            listed_at=None,
        )
        for addr, (party_ref, tickers) in sorted(evm_map.items(), key=lambda x: x[0])
    ]
    return OfacParseResult(
        sha256=sha256.hexdigest(),
        published_at=published_at,
        entries=entries,
    )


def load_ofac_snapshot(
    conn: Connection,
    parsed: OfacParseResult,
    source_url: str,
) -> dict[str, object]:
    """Load an OFAC snapshot idempotently into core.label_sources and core.address_labels.

    Reloading an unchanged SHA-256 is a no-op. A changed snapshot marks removed
    addresses inactive without deleting history (AC-ING-09).
    """
    existing = conn.execute(
        text(
            """
            SELECT source_id FROM core.label_sources
            WHERE name = 'OFAC_SDN' AND snapshot_sha256 = :sha256
            """
        ),
        {"sha256": parsed.sha256},
    ).scalar_one_or_none()

    if existing is not None:
        return {
            "changed": False,
            "source_id": int(existing),
            "sha256": parsed.sha256,
            "record_count": len(parsed.entries),
        }

    # Mark previous snapshots non-current
    conn.execute(text("UPDATE core.label_sources SET is_current = FALSE WHERE name = 'OFAC_SDN'"))

    source_id = conn.execute(
        text(
            """
            INSERT INTO core.label_sources (
              name, url, license, trust_tier, published_at,
              snapshot_sha256, record_count, is_current
            )
            VALUES (
              'OFAC_SDN', :url, 'CC0 / US Public Domain', 'TRUSTED_OFFICIAL',
              :published_at, :sha256, :record_count, TRUE
            )
            RETURNING source_id
            """
        ),
        {
            "url": source_url,
            "published_at": parsed.published_at,
            "sha256": parsed.sha256,
            "record_count": len(parsed.entries),
        },
    ).scalar_one()

    for entry in parsed.entries:
        conn.execute(
            text(
                """
                INSERT INTO core.address_labels (
                  source_id, address, chain_scope, label_type, label_value,
                  source_ref, listed_at, tickers, is_active
                )
                VALUES (
                  :source_id, :address, 'EVM', 'SANCTIONED', 'OFAC SDN Digital Currency Address',
                  :source_ref, :listed_at, :tickers, TRUE
                )
                ON CONFLICT (source_id, address, label_type) DO NOTHING
                """
            ),
            {
                "source_id": source_id,
                "address": entry.address,
                "source_ref": f"OFAC:{entry.party_ref}",
                "listed_at": entry.listed_at,
                "tickers": entry.tickers,
            },
        )

    # Deactivate previously active OFAC_SDN labels not present in the new snapshot
    new_addrs = [e.address for e in parsed.entries]
    if new_addrs:
        conn.execute(
            text(
                """
                UPDATE core.address_labels al
                SET is_active = FALSE
                FROM core.label_sources ls
                WHERE al.source_id = ls.source_id
                  AND ls.name = 'OFAC_SDN'
                  AND al.source_id <> :source_id
                  AND al.is_active = TRUE
                  AND NOT (al.address = ANY(:new_addrs))
                """
            ),
            {"source_id": source_id, "new_addrs": new_addrs},
        )

    return {
        "changed": True,
        "source_id": int(source_id),
        "sha256": parsed.sha256,
        "record_count": len(parsed.entries),
    }
