# SentinelGraph Risk Scoring Methodology

## Design Principles

- **Deterministic & Reproducible:** Identical `WalletWindow` inputs and `config/ruleset.yaml` (`2026.12.0`) always yield the exact same score, band, and `output_hash`.
- **Evidence-Linked:** Every finding stores concrete `risk.finding_evidence` rows (`tx_hash`, `from_address`, `to_address`, `amount_display`, `role`).
- **Observed vs. Inferred:** Direct on-chain transactions and active OFAC SDN matches are tagged `OBSERVED`. Multi-hop paths and connected-component clusters are tagged `INFERRED`.
- **Neutral Vocabulary:** SentinelGraph never labels a wallet as criminal or malicious. Bands represent **review priority** (`LOW`, `MODERATE`, `ELEVATED`, `HIGH`, `INSUFFICIENT_DATA`).

## Rules (`R-01` – `R-08`)

| Rule | Name | Category | Evidence Kind | Max Points |
| --- | --- | --- | --- | --- |
| `R-01` | Newly Active / Low-Age High-Value | Behavioral | `OBSERVED` | 12 |
| `R-02` | High-Frequency Burst Activity | Behavioral | `OBSERVED` | 15 |
| `R-03` | Large Value Transfer Outlier | Value | `OBSERVED` | 15 |
| `R-04` | Direct Sanctioned Counterparty Touch | Sanctions | `OBSERVED` | 45 |
| `R-05` | Indirect (2-Hop) Sanctioned Exposure | Graph | `INFERRED` | 25 |
| `R-06` | Rapid Pass-Through / Forwarding | Behavioral | `OBSERVED` | 20 |
| `R-07` | High Fan-Out / Fan-In Concentration | Graph | `OBSERVED` | 15 |
| `R-08` | Novel Counterparty Spike | Behavioral | `OBSERVED` | 12 |

## Review Priority Bands

- `INSUFFICIENT_DATA`: Fewer than minimum required movements or incomplete coverage (`coverage_status` != `COMPLETE`/`PARTIAL` with sufficient activity).
- `LOW`: `0 – 19`
- `MODERATE`: `20 – 44`
- `ELEVATED`: `45 – 69`
- `HIGH`: `70 – 100`

## Known Limitations

1. **Windowed Coverage:** Watchlist ingestion covers a recent block window (`--block-lookback`); historical OFAC-listed wallets inactive in recent blocks show `INSUFFICIENT_DATA` until backfilled.
2. **Infrastructure & Hub Dampening:** High-volume routers/exchanges (`entity_class = HIGH_VOLUME_ENTITY` / `KNOWN_INFRASTRUCTURE`) are excluded as bridge hubs in multi-hop graph traversal to prevent false-positive transitive guilt.
3. **Token Decimals:** Unknown ERC-20 symbols/decimals fall back to raw units with `DECIMALS_UNKNOWN` warnings and `_untrusted` symbol suffixes.
