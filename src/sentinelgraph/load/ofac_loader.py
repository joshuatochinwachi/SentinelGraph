"""Idempotent loader for OFAC SDN label snapshots into core.label_sources & core.address_labels."""

from __future__ import annotations

from sqlalchemy import Connection, text

from sentinelgraph.extract.ofac import OfacParseResult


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
