# SentinelGraph Data Model

SentinelGraph separates operational metadata, immutable raw provider responses, normalized canonical ledger tables, dbt analytical marts, and versioned risk outputs across dedicated PostgreSQL schemas.

## Schema Layers

| Schema | Purpose | Key Tables |
| --- | --- | --- |
| `ops` | Pipeline observability, async jobs, DQ history, AI traces | `ingestion_runs`, `jobs`, `dq_results`, `wallet_coverage`, `chat_traces` |
| `raw` | Immutable provider payloads for replay & audit | `api_fetches`, `provider_records` |
| `core` | Canonical normalized Ethereum mainnet entities & labels | `chains`, `addresses`, `assets`, `transactions`, `internal_transfers`, `token_transfers`, `label_sources`, `address_labels` |
| `marts` | dbt views & materialized tables for analytics & graph edges | `int_value_movements`, `int_activity_events`, `mart_wallet_daily_activity`, `mart_wallet_hourly_activity`, `mart_wallet_edges_daily`, `mart_counterparty_stats`, `mart_label_matches` |
| `risk` | Versioned deterministic scoring runs & row-level evidence | `scoring_runs`, `findings`, `finding_evidence` |

## Lineage & Replayability

1. **Extract (`raw`):** `EtherscanClient` writes every HTTP fetch to `ops.api_fetches` and stores each JSON record in `raw.provider_records` keyed by `(provider, chain_id, record_type, natural_key)`.
2. **Normalize (`core`):** `tx_normalizer` parses wei/decimal amounts, normalizes lowercase `0x` addresses, and upserts idempotently into `core.transactions`, `core.internal_transfers`, and `core.token_transfers`. `sg rebuild-core` can reconstruct `core.*` deterministically from `raw.provider_records`.
3. **Transform (`marts`):** `dbt build` builds `int_value_movements` and 5 analytical marts with 16 `not_null` / `unique` tests.
4. **Score (`risk`):** `risk_service` loads a `WalletWindow`, runs `R-01`..`R-08`, and persists `risk.scoring_runs`, `risk.findings`, and `risk.finding_evidence` in one atomic transaction.
