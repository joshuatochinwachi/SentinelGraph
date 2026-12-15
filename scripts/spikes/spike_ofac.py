"""Phase 0 T0.4 OFAC Spike: Download & inspect SDN_ADVANCED.XML.

Uses Python stdlib only. Streams SDN_ADVANCED.XML to a temporary file,
computes SHA-256, parses Digital Currency Address features, counts EVM
addresses, checks listing dates & multi-ticker duplicates, and writes
tests/fixtures/spikes/ofac_spike_report.json. Deletes the temporary XML
afterward so the repo stays small.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "tests" / "fixtures" / "spikes"
OFAC_URL = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN_ADVANCED.XML"
EVM_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_xml = OUT_DIR / "_tmp_sdn_advanced.xml"

    print(f"Downloading {OFAC_URL} ...")
    sha256 = hashlib.sha256()
    total_bytes = 0
    req = urllib.request.Request(OFAC_URL, headers={"User-Agent": "SentinelGraph-Spike/0.1"})
    with urllib.request.urlopen(req, timeout=120) as resp, tmp_xml.open("wb") as f:
        while chunk := resp.read(1024 * 256):
            f.write(chunk)
            sha256.update(chunk)
            total_bytes += len(chunk)

    file_hash = sha256.hexdigest()
    print(f"Downloaded {total_bytes / (1024 * 1024):.2f} MB (sha256={file_hash[:16]}...)")

    # Parse feature types + distinct parties + digital currency addresses
    feature_type_names: dict[str, str] = {}
    ticker_counts: Counter[str] = Counter()
    evm_records: dict[str, dict] = {}
    multi_ticker_evm = 0
    publication_date = None

    # First pass for ReferenceValueSets (FeatureType) & DateOfIssue
    for event, elem in ET.iterparse(tmp_xml, events=("end",)):
        tag = strip_ns(elem.tag)
        if tag == "DateOfIssue" and publication_date is None:
            # Capture top-level publication date (Year/Month/Day children)
            parts = {strip_ns(c.tag): (c.text or "").strip() for c in elem}
            if "Year" in parts and "Month" in parts and "Day" in parts:
                publication_date = f"{parts['Year']}-{parts['Month'].zfill(2)}-{parts['Day'].zfill(2)}"
        elif tag == "FeatureType":
            fid = elem.attrib.get("ID")
            fname = (elem.text or "").strip()
            if fid and fname:
                feature_type_names[fid] = fname
        elif tag == "DistinctParty":
            party_id = elem.attrib.get("FixedRef") or elem.attrib.get("ID")
            # Inspect Feature children
            for feat in elem.iter():
                if strip_ns(feat.tag) != "Feature":
                    continue
                ft_id = feat.attrib.get("FeatureTypeID", "")
                ft_name = feature_type_names.get(ft_id, "")
                if not ft_name.startswith("Digital Currency Address"):
                    continue
                ticker = ft_name.replace("Digital Currency Address - ", "").strip()
                # Extract VersionDetail value and DatePeriod if present
                addr_val = None
                date_from = None
                for child in feat.iter():
                    ctag = strip_ns(child.tag)
                    if ctag == "VersionDetail" and child.text:
                        addr_val = child.text.strip()
                    elif ctag == "DatePeriod":
                        # Check Start/From
                        for dchild in child.iter():
                            if strip_ns(dchild.tag) in ("From", "Start"):
                                dp = {strip_ns(x.tag): (x.text or "").strip() for x in dchild}
                                if "Year" in dp:
                                    date_from = f"{dp.get('Year','')}-{dp.get('Month','').zfill(2)}-{dp.get('Day','').zfill(2)}"
                if addr_val:
                    ticker_counts[ticker] += 1
                    if EVM_RE.match(addr_val):
                        norm = addr_val.lower()
                        if norm in evm_records:
                            if ticker not in evm_records[norm]["tickers"]:
                                evm_records[norm]["tickers"].append(ticker)
                                multi_ticker_evm += 1
                        else:
                            evm_records[norm] = {
                                "address": norm,
                                "party_ref": party_id,
                                "tickers": [ticker],
                                "date_from": date_from,
                            }
            elem.clear()

    tmp_xml.unlink(missing_ok=True)

    with_date = sum(1 for v in evm_records.values() if v["date_from"])
    report = {
        "url": OFAC_URL,
        "bytes": total_bytes,
        "sha256": file_hash,
        "publication_date": publication_date,
        "total_digital_currency_features": sum(ticker_counts.values()),
        "top_tickers": ticker_counts.most_common(15),
        "unique_evm_addresses": len(evm_records),
        "evm_addresses_with_multiple_tickers": multi_ticker_evm,
        "evm_addresses_with_date_from": with_date,
        "sample_evm_records": list(evm_records.values())[:5],
    }

    report_path = OUT_DIR / "ofac_spike_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved OFAC report to {report_path}")


if __name__ == "__main__":
    main()
