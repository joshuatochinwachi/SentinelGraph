# SentinelGraph Data Sources & Spike Findings

Last verified: 2026-12-15 (Phase 0 spikes)

## 1. Etherscan API V2 (`https://api.etherscan.io/v2/api`)
- **Chain scope:** `chainid=1` (Ethereum mainnet).
- **Rate limit:** Configured at `2.5` RPS (`0.45s` delay tested cleanly in `T0.3`).
- **TLS note:** On Windows Python 3.11, use `certifi` CA bundle (`httpx` uses `certifi` by default).
- **Verified field maps (`T0.3`):**
  - `txlist` (normal txs): `blockNumber`, `blockHash`, `timeStamp`, `hash`, `nonce`, `transactionIndex`, `from`, `to`, `value`, `gas`, `gasPrice`, `input`, `methodId`, `functionName`, `contractAddress`, `cumulativeGasUsed`, `txreceipt_status`, `gasUsed`, `confirmations`, `isError`.
    - Natural key: `(chain_id, hash)`
  - `txlistinternal` (internal transfers): `blockNumber`, `transactionIndex`, `timeStamp`, `hash`, `from`, `to`, `value`, `contractAddress`, `input`, `type`, `gas`, `gasUsed`, `traceId`, `isError`, `errCode`.
    - Natural key: `(chain_id, hash, traceId)`
  - `tokentx` (ERC-20 transfers): `blockNumber`, `timeStamp`, `hash`, `nonce`, `blockHash`, `from`, `contractAddress`, `to`, `value`, `tokenName`, `tokenSymbol`, `tokenDecimal`, `transactionIndex`, `gas`, `gasPrice`, `gasUsed`, `cumulativeGasUsed`, `input`, `methodId`, `functionName`, `confirmations`, `statusRep`.
    - **Critical finding:** Etherscan V2 `tokentx` does **not** return `logIndex`.
  - `proxy` / `eth_getCode`: returns hex bytecode (`"0x"` for EOA, `len > 2` for contract).

## 2. Blockscout API (`https://eth.blockscout.com/api/v2`)
- **Verified endpoints (`T0.3`):**
  - `/addresses/{addr}/transactions`: HTTP 200, 50 items/page, cursor pagination via `next_page_params`.
  - `/addresses/{addr}/token-transfers`: HTTP 200, 50 items/page, `next_page_params`, **includes `log_index`** (`block_hash`, `block_number`, `from`, `log_index`, `method`, `timestamp`, `to`, `token`, `token_type`, `total`, `transaction_hash`, `type`).
  - `/addresses/{addr}/internal-transactions`: Timed out at 20s on high-volume/router test addresses; do not rely on it for bulk internal tx ingestion.
- **PRO API (`api.blockscout.com`):** Not tested yet (`BLOCKSCOUT_API_KEY` not set).

## 3. OFAC SDN Advanced XML
- **URL:** `https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN_ADVANCED.XML`
- **Verified (`T0.4`, 2026-12-15):**
  - Size: `129,168,826` bytes (`123.18 MB`), `publication_date`: `2026-12-10`, `sha256`: `6bd2972b60f5a2c606e533641d130f490489f2c2197e5cbf95f88132c0f1d418`.
  - Digital currency features: `1,082` total (`XBT` 534, `TRX` 273, `ETH` 124, `USDT` 94, etc.).
  - **Unique EVM addresses (`0x...`):** `127` (`9` listed under multiple tickers).
  - `Feature/DatePeriod` had `0` `date_from` entries; listing dates are nullable/optional in MVP.
- **Limitations:** Address-level list only; lagging indicator; delistings occur; snapshot hash + publication date must be tracked in `core.label_sources`.
