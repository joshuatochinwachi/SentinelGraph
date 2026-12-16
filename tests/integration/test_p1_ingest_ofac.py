"""Integration tests for Phase 1 raw storage, normaliser, and OFAC snapshot loader."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import text

from sentinelgraph.db import assert_safe_test_db, create_db_engine
from sentinelgraph.ingest.ofac import load_ofac_snapshot, parse_ofac_xml
from sentinelgraph.ingest.raw_store import (
    finish_ingestion_run,
    insert_raw_records,
    record_api_fetch,
    record_wallet_coverage,
    start_ingestion_run,
)
from sentinelgraph.normalize.tx_normalizer import normalize_normal_txs

FIXTURE_TXLIST = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "spikes"
    / "etherscan_ofac_tornado_router_txlist.json"
)


def test_raw_and_normalize_idempotent() -> None:
    """AC-ING-04: raw write + normalise twice yields identical counts."""
    assert_safe_test_db()
    engine = create_db_engine()
    payload = json.loads(FIXTURE_TXLIST.read_text(encoding="utf-8"))
    records = [(r["hash"].lower(), r) for r in payload["result"]]
    wallet = "0x8589427373d6d84e98730d7795d8f6f8731fda16"

    with engine.begin() as conn:
        run_id = start_ingestion_run(conn, "BACKFILL", {"wallet": wallet})
        fetch_id = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint="txlist",
            chain_id=1,
            request_params={"address": wallet, "apikey": "***REDACTED***"},
            http_status=200,
            provider_status="1",
            record_count=len(records),
            response_sha256="abc123",
            duration_ms=100,
        )
        ins1 = insert_raw_records(
            conn,
            fetch_id=fetch_id,
            provider="ETHERSCAN",
            chain_id=1,
            record_type="TX",
            records=records,
        )
        ins2 = insert_raw_records(
            conn,
            fetch_id=fetch_id,
            provider="ETHERSCAN",
            chain_id=1,
            record_type="TX",
            records=records,
        )
        assert ins1 == len(records)
        assert ins2 == 0

        record_wallet_coverage(
            conn,
            chain_id=1,
            address=wallet,
            provider="ETHERSCAN",
            record_type="TX",
            from_block=0,
            to_block=99999999,
            status="COMPLETE",
            record_count=len(records),
            run_id=run_id,
        )
        res1 = normalize_normal_txs(conn, watched_address=wallet, run_id=run_id)
        res2 = normalize_normal_txs(conn, watched_address=wallet, run_id=run_id)
        assert res1["upserted"] == len(records)
        assert res2["rejected"] == 0
        finish_ingestion_run(conn, run_id, "SUCCEEDED", res1)

        tx_count = conn.execute(
            text("SELECT count(*) FROM core.transactions WHERE chain_id = 1")
        ).scalar_one()
        assert tx_count >= len(records)

        # Clean up test rows in reverse FK order
        conn.execute(text("DELETE FROM core.transactions WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.addresses WHERE chain_id = 1"))
        conn.execute(
            text("DELETE FROM ops.wallet_ingestion_coverage WHERE run_id = :r"), {"r": str(run_id)}
        )
        conn.execute(text("DELETE FROM raw.provider_records WHERE fetch_id = :f"), {"f": fetch_id})
        conn.execute(text("DELETE FROM raw.api_fetches WHERE fetch_id = :f"), {"f": fetch_id})
        conn.execute(text("DELETE FROM ops.ingestion_runs WHERE run_id = :r"), {"r": str(run_id)})


def test_ofac_snapshot_noop_and_delist(tmp_path: Path) -> None:
    """AC-ING-09: unchanged SHA-256 is no-op; changed snapshot deactivates removed addresses."""
    assert_safe_test_db()
    engine = create_db_engine()

    xml_v1 = tmp_path / "sdn_v1.xml"
    xml_v1.write_text(
        """<Sanctions>
  <DateOfIssue><Year>2026</Year><Month>12</Month><Day>10</Day></DateOfIssue>
  <ReferenceValueSets>
    <FeatureTypeValues>
      <FeatureType ID="901">Digital Currency Address - ETH</FeatureType>
    </FeatureTypeValues>
  </ReferenceValueSets>
  <DistinctParties>
    <DistinctParty FixedRef="1001">
      <Feature FeatureTypeID="901">
        <FeatureVersion><VersionDetail>0x8589427373d6d84e98730d7795d8f6f8731fda16</VersionDetail></FeatureVersion>
      </Feature>
    </DistinctParty>
    <DistinctParty FixedRef="1002">
      <Feature FeatureTypeID="901">
        <FeatureVersion><VersionDetail>0x1111111111111111111111111111111111111111</VersionDetail></FeatureVersion>
      </Feature>
    </DistinctParty>
  </DistinctParties>
</Sanctions>""",
        encoding="utf-8",
    )

    xml_v2 = tmp_path / "sdn_v2.xml"
    xml_v2.write_text(
        """<Sanctions>
  <DateOfIssue><Year>2026</Year><Month>12</Month><Day>15</Day></DateOfIssue>
  <ReferenceValueSets>
    <FeatureTypeValues>
      <FeatureType ID="901">Digital Currency Address - ETH</FeatureType>
    </FeatureTypeValues>
  </ReferenceValueSets>
  <DistinctParties>
    <DistinctParty FixedRef="1001">
      <Feature FeatureTypeID="901">
        <FeatureVersion><VersionDetail>0x8589427373d6d84e98730d7795d8f6f8731fda16</VersionDetail></FeatureVersion>
      </Feature>
    </DistinctParty>
  </DistinctParties>
</Sanctions>""",
        encoding="utf-8",
    )

    p1 = parse_ofac_xml(xml_v1)
    p2 = parse_ofac_xml(xml_v2)
    assert len(p1.entries) == 2
    assert len(p2.entries) == 1

    with engine.begin() as conn:
        r1 = load_ofac_snapshot(conn, p1, "https://example.test/sdn.xml")
        assert r1["changed"] is True
        r1_repeat = load_ofac_snapshot(conn, p1, "https://example.test/sdn.xml")
        assert r1_repeat["changed"] is False

        r2 = load_ofac_snapshot(conn, p2, "https://example.test/sdn.xml")
        assert r2["changed"] is True

        active_delisted = conn.execute(
            text(
                """
                SELECT is_active FROM core.address_labels
                WHERE address = '0x1111111111111111111111111111111111111111'
                  AND source_id = :s1
                """
            ),
            {"s1": r1["source_id"]},
        ).scalar_one()
        assert active_delisted is False

        # Clean up test label rows
        conn.execute(
            text("DELETE FROM core.address_labels WHERE source_id IN (:s1, :s2)"),
            {"s1": r1["source_id"], "s2": r2["source_id"]},
        )
        conn.execute(
            text("DELETE FROM core.label_sources WHERE source_id IN (:s1, :s2)"),
            {"s1": r1["source_id"], "s2": r2["source_id"]},
        )
