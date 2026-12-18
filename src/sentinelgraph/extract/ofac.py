"""OFAC SDN Advanced XML streaming downloader and parser (T1.4)."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx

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
