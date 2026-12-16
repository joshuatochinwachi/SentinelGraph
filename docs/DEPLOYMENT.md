# SentinelGraph Deployment Guide (Railway + Vercel)

## 1. Railway Project (3-Service Free Plan Layout)

Create one Railway project connected to `joshuatochinwachi/SentinelGraph` (`main` branch):

### Service 1: `Postgres` (Managed PostgreSQL 16)
- Add Railway's PostgreSQL template.

### Service 2: `sentinelgraph-api` (FastAPI REST API + AI Chat)
- **Builder:** Railway default (Nixpacks / Railpack from `pyproject.toml`, no Dockerfile needed).
- **Start Command:**
  ```sh
  sh -c "alembic upgrade head && uvicorn sentinelgraph.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"
  ```
- **Healthcheck Path:** `/health`
- **Variables:**
  - `SG_ENV=prod`
  - `DATABASE_URL=${{Postgres.DATABASE_URL}}`
  - `ETHERSCAN_API_KEY=...`
  - `BLOCKSCOUT_API_KEY=...`
  - `GROQ_API_KEY=...`
  - `GEMINI_API_KEY=...`
  - `OPENROUTER_API_KEY=...`
  - `CORS_ORIGINS=http://localhost:3000,https://<your-vercel-app>.vercel.app`
  - `API_KEYS_HASHED=` *(optional SHA-256 hex hashes, comma-separated; leave empty for open demo or set a demo key hash)*

### Service 3: `sentinelgraph-mcp` (MCP Streamable HTTP Server)
- **Builder:** Railway default (`pyproject.toml`).
- **Start Command:**
  ```sh
  python -m sentinelgraph.mcp_server.server
  ```
- **Variables:**
  - `MCP_TRANSPORT=streamable-http`
  - `MCP_HOST=0.0.0.0`
  - `SG_API_BASE_URL=https://<your-api-service>.up.railway.app`
  - `SG_API_KEY=` *(set if `API_KEYS_HASHED` is set on the API service)*

## 2. Seed Production Railway DB (One-Time from Local Terminal)

Temporarily run the CLI against Railway's **Public** `DATABASE_URL` (never put it in `.env`) to load OFAC + watchlist + dbt + scores:

```powershell
$env:DATABASE_URL = "<RAILWAY_PUBLIC_DATABASE_URL>"
sg ingest-ofac
sg ingest-watchlist --block-lookback 200000 --page-size 100
sg calibrate
Remove-Item Env:DATABASE_URL
```

*(Note: `dbt build` can also be run against Railway Postgres by setting `DBT_PGHOST`, `DBT_PGPORT`, `DBT_PGUSER`, `DBT_PGPASSWORD`, `DBT_PGDATABASE`.)*
