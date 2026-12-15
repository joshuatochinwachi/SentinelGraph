"""Initial schemas, ops, raw, core, and risk tables.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-15
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0001_initial"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    op.execute("CREATE SCHEMA IF NOT EXISTS core;")
    op.execute("CREATE SCHEMA IF NOT EXISTS marts;")
    op.execute("CREATE SCHEMA IF NOT EXISTS risk;")
    op.execute("CREATE SCHEMA IF NOT EXISTS ops;")

    # -- ops: runs and jobs ---------------------------------------------------
    op.execute(
        """
        CREATE TABLE ops.ingestion_runs (
          run_id        UUID PRIMARY KEY,
          run_type      TEXT NOT NULL,
          status        TEXT NOT NULL,
          params        JSONB NOT NULL DEFAULT '{}',
          stats         JSONB NOT NULL DEFAULT '{}',
          error         TEXT,
          git_sha       TEXT,
          started_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
          finished_at   TIMESTAMPTZ
        );
        """
    )
    op.execute(
        """
        CREATE TABLE ops.jobs (
          job_id        UUID PRIMARY KEY,
          job_type      TEXT NOT NULL,
          status        TEXT NOT NULL,
          chain_id      INT,
          address       TEXT,
          params        JSONB NOT NULL DEFAULT '{}',
          progress      JSONB NOT NULL DEFAULT '{}',
          error         TEXT,
          requested_by  TEXT,
          created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
          started_at    TIMESTAMPTZ,
          finished_at   TIMESTAMPTZ
        );
        CREATE INDEX idx_ops_jobs_status_created ON ops.jobs (status, created_at);
        """
    )

    # -- raw: provider responses ----------------------------------------------
    op.execute(
        """
        CREATE TABLE raw.api_fetches (
          fetch_id        BIGSERIAL PRIMARY KEY,
          run_id          UUID REFERENCES ops.ingestion_runs(run_id),
          provider        TEXT NOT NULL,
          endpoint        TEXT NOT NULL,
          chain_id        INT,
          request_params  JSONB NOT NULL,
          http_status     INT,
          provider_status TEXT,
          record_count    INT,
          response_sha256 TEXT,
          duration_ms     INT,
          error           TEXT,
          fetched_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )
    op.execute(
        """
        CREATE TABLE raw.provider_records (
          id            BIGSERIAL PRIMARY KEY,
          fetch_id      BIGINT NOT NULL REFERENCES raw.api_fetches(fetch_id),
          provider      TEXT NOT NULL,
          chain_id      INT NOT NULL,
          record_type   TEXT NOT NULL,
          natural_key   TEXT NOT NULL,
          payload       JSONB NOT NULL,
          ingested_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
          UNIQUE (provider, chain_id, record_type, natural_key)
        );
        CREATE INDEX idx_raw_provider_records_type_chain
          ON raw.provider_records (record_type, chain_id);
        """
    )

    # -- ops: coverage, quality, rejects, chat --------------------------------
    op.execute(
        """
        CREATE TABLE ops.wallet_ingestion_coverage (
          coverage_id   BIGSERIAL PRIMARY KEY,
          chain_id      INT NOT NULL,
          address       TEXT NOT NULL,
          provider      TEXT NOT NULL,
          record_type   TEXT NOT NULL,
          from_block    BIGINT NOT NULL,
          to_block      BIGINT NOT NULL,
          status        TEXT NOT NULL,
          record_count  INT NOT NULL DEFAULT 0,
          truncated     BOOLEAN NOT NULL DEFAULT FALSE,
          run_id        UUID REFERENCES ops.ingestion_runs(run_id),
          recorded_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
          CHECK (from_block <= to_block)
        );
        CREATE INDEX idx_ops_coverage_wallet
          ON ops.wallet_ingestion_coverage (chain_id, address, record_type);
        """
    )
    op.execute(
        """
        CREATE TABLE ops.dq_results (
          dq_id       BIGSERIAL PRIMARY KEY,
          run_id      UUID REFERENCES ops.ingestion_runs(run_id),
          check_name  TEXT NOT NULL,
          scope       TEXT NOT NULL,
          status      TEXT NOT NULL,
          observed    JSONB NOT NULL DEFAULT '{}',
          checked_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )
    op.execute(
        """
        CREATE TABLE ops.rejected_records (
          id          BIGSERIAL PRIMARY KEY,
          run_id      UUID,
          provider    TEXT,
          record_type TEXT,
          reason      TEXT NOT NULL,
          payload     JSONB NOT NULL,
          rejected_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )
    op.execute(
        """
        CREATE TABLE ops.chat_traces (
          trace_id     UUID PRIMARY KEY,
          session_id   UUID NOT NULL,
          model        TEXT,
          user_message TEXT NOT NULL,
          tool_calls   JSONB NOT NULL DEFAULT '[]',
          final_answer TEXT,
          grounding    JSONB,
          tokens_in    INT,
          tokens_out   INT,
          created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )

    # -- core -----------------------------------------------------------------
    op.execute(
        """
        CREATE TABLE core.chains (
          chain_id        INT PRIMARY KEY,
          name            TEXT NOT NULL,
          native_symbol   TEXT NOT NULL,
          native_decimals INT NOT NULL DEFAULT 18,
          explorer_tx_url TEXT NOT NULL
        );
        """
    )
    op.execute(
        """
        CREATE TABLE core.addresses (
          address_id        BIGSERIAL PRIMARY KEY,
          chain_id          INT NOT NULL REFERENCES core.chains(chain_id),
          address           TEXT NOT NULL CHECK (address ~ '^0x[0-9a-f]{40}$'),
          address_kind      TEXT NOT NULL DEFAULT 'UNKNOWN',
          kind_method       TEXT,
          entity_class      TEXT NOT NULL DEFAULT 'NONE',
          is_watched        BOOLEAN NOT NULL DEFAULT FALSE,
          first_seen_block  BIGINT,
          first_seen_at     TIMESTAMPTZ,
          created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
          UNIQUE (chain_id, address)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE core.assets (
          asset_id         BIGSERIAL PRIMARY KEY,
          chain_id         INT NOT NULL REFERENCES core.chains(chain_id),
          asset_type       TEXT NOT NULL,
          contract_address TEXT,
          symbol_untrusted TEXT,
          name_untrusted   TEXT,
          decimals         INT,
          is_stablecoin    BOOLEAN NOT NULL DEFAULT FALSE,
          UNIQUE (chain_id, contract_address)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE core.transactions (
          chain_id                INT NOT NULL REFERENCES core.chains(chain_id),
          tx_hash                 TEXT NOT NULL CHECK (tx_hash ~ '^0x[0-9a-f]{64}$'),
          block_number            BIGINT NOT NULL,
          block_time              TIMESTAMPTZ NOT NULL,
          tx_index                INT,
          from_address            TEXT NOT NULL CHECK (from_address ~ '^0x[0-9a-f]{40}$'),
          to_address              TEXT CHECK (to_address IS NULL OR to_address ~ '^0x[0-9a-f]{40}$'),
          value_wei               NUMERIC(78,0) NOT NULL CHECK (value_wei >= 0),
          fee_wei                 NUMERIC(78,0),
          status                  TEXT NOT NULL,
          is_contract_creation    BOOLEAN NOT NULL DEFAULT FALSE,
          created_contract        TEXT CHECK (created_contract IS NULL OR created_contract ~ '^0x[0-9a-f]{40}$'),
          method_id               TEXT,
          function_name_untrusted TEXT,
          has_input               BOOLEAN NOT NULL DEFAULT FALSE,
          source_provider         TEXT NOT NULL,
          raw_record_id           BIGINT REFERENCES raw.provider_records(id),
          PRIMARY KEY (chain_id, tx_hash)
        );
        CREATE INDEX idx_core_tx_from ON core.transactions (chain_id, from_address, block_time);
        CREATE INDEX idx_core_tx_to ON core.transactions (chain_id, to_address, block_time);
        """
    )
    op.execute(
        """
        CREATE TABLE core.internal_transfers (
          chain_id        INT NOT NULL REFERENCES core.chains(chain_id),
          tx_hash         TEXT NOT NULL CHECK (tx_hash ~ '^0x[0-9a-f]{64}$'),
          trace_id        TEXT NOT NULL,
          block_number    BIGINT NOT NULL,
          block_time      TIMESTAMPTZ NOT NULL,
          from_address    TEXT NOT NULL CHECK (from_address ~ '^0x[0-9a-f]{40}$'),
          to_address      TEXT CHECK (to_address IS NULL OR to_address ~ '^0x[0-9a-f]{40}$'),
          value_wei       NUMERIC(78,0) NOT NULL CHECK (value_wei >= 0),
          call_type       TEXT,
          is_error        BOOLEAN NOT NULL DEFAULT FALSE,
          source_provider TEXT NOT NULL,
          raw_record_id   BIGINT REFERENCES raw.provider_records(id),
          PRIMARY KEY (chain_id, tx_hash, trace_id)
        );
        CREATE INDEX idx_core_int_from ON core.internal_transfers (chain_id, from_address, block_time);
        CREATE INDEX idx_core_int_to ON core.internal_transfers (chain_id, to_address, block_time);
        """
    )
    op.execute(
        """
        CREATE TABLE core.token_transfers (
          chain_id        INT NOT NULL REFERENCES core.chains(chain_id),
          tx_hash         TEXT NOT NULL CHECK (tx_hash ~ '^0x[0-9a-f]{64}$'),
          transfer_key    TEXT NOT NULL,
          log_index       INT,
          block_number    BIGINT NOT NULL,
          block_time      TIMESTAMPTZ NOT NULL,
          asset_id        BIGINT NOT NULL REFERENCES core.assets(asset_id),
          from_address    TEXT NOT NULL CHECK (from_address ~ '^0x[0-9a-f]{40}$'),
          to_address      TEXT NOT NULL CHECK (to_address ~ '^0x[0-9a-f]{40}$'),
          amount_raw      NUMERIC(78,0) NOT NULL CHECK (amount_raw >= 0),
          source_provider TEXT NOT NULL,
          raw_record_id   BIGINT REFERENCES raw.provider_records(id),
          PRIMARY KEY (chain_id, tx_hash, transfer_key)
        );
        CREATE INDEX idx_core_tok_from ON core.token_transfers (chain_id, from_address, block_time);
        CREATE INDEX idx_core_tok_to ON core.token_transfers (chain_id, to_address, block_time);
        """
    )
    op.execute(
        """
        CREATE TABLE core.label_sources (
          source_id       BIGSERIAL PRIMARY KEY,
          name            TEXT NOT NULL,
          url             TEXT NOT NULL,
          license         TEXT,
          trust_tier      TEXT NOT NULL,
          published_at    DATE,
          snapshot_sha256 TEXT NOT NULL,
          record_count    INT NOT NULL,
          loaded_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
          is_current      BOOLEAN NOT NULL DEFAULT TRUE,
          UNIQUE (name, snapshot_sha256)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE core.address_labels (
          label_id    BIGSERIAL PRIMARY KEY,
          source_id   BIGINT NOT NULL REFERENCES core.label_sources(source_id),
          address     TEXT NOT NULL CHECK (address ~ '^0x[0-9a-f]{40}$'),
          chain_scope TEXT NOT NULL DEFAULT 'EVM',
          label_type  TEXT NOT NULL,
          label_value TEXT,
          source_ref  TEXT,
          listed_at   DATE,
          tickers     TEXT[],
          is_active   BOOLEAN NOT NULL DEFAULT TRUE,
          UNIQUE (source_id, address, label_type)
        );
        CREATE INDEX idx_core_labels_active_addr
          ON core.address_labels (address) WHERE is_active;
        """
    )

    # -- risk -----------------------------------------------------------------
    op.execute(
        """
        CREATE TABLE risk.rulesets (
          ruleset_version TEXT PRIMARY KEY,
          content_sha256  TEXT NOT NULL,
          config          JSONB NOT NULL,
          is_current      BOOLEAN NOT NULL DEFAULT FALSE,
          created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )
    op.execute(
        """
        CREATE TABLE risk.scoring_runs (
          scoring_run_id   UUID PRIMARY KEY,
          chain_id         INT NOT NULL,
          address          TEXT NOT NULL CHECK (address ~ '^0x[0-9a-f]{40}$'),
          window_start     TIMESTAMPTZ NOT NULL,
          window_end       TIMESTAMPTZ NOT NULL,
          as_of_block      BIGINT,
          ruleset_version  TEXT NOT NULL REFERENCES risk.rulesets(ruleset_version),
          label_source_ids BIGINT[] NOT NULL DEFAULT '{}',
          coverage_status  TEXT NOT NULL,
          movement_count   INT NOT NULL,
          score            NUMERIC(5,2),
          band             TEXT NOT NULL,
          input_hash       TEXT NOT NULL,
          output_hash      TEXT NOT NULL,
          engine_git_sha   TEXT,
          computed_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_risk_scoring_runs_wallet
          ON risk.scoring_runs (chain_id, address, computed_at DESC);
        """
    )
    op.execute(
        """
        CREATE TABLE risk.findings (
          finding_id         UUID PRIMARY KEY,
          scoring_run_id     UUID NOT NULL REFERENCES risk.scoring_runs(scoring_run_id) ON DELETE CASCADE,
          rule_id            TEXT NOT NULL,
          severity           TEXT NOT NULL,
          confidence         TEXT NOT NULL,
          evidence_kind      TEXT NOT NULL,
          occurrences        INT NOT NULL,
          score_contribution NUMERIC(5,2) NOT NULL,
          headline           TEXT NOT NULL,
          reasoning          TEXT NOT NULL,
          limitations        TEXT NOT NULL,
          detail             JSONB NOT NULL DEFAULT '{}'
        );
        """
    )
    op.execute(
        """
        CREATE TABLE risk.finding_evidence (
          evidence_id   BIGSERIAL PRIMARY KEY,
          finding_id    UUID NOT NULL REFERENCES risk.findings(finding_id) ON DELETE CASCADE,
          evidence_type TEXT NOT NULL,
          evidence_kind TEXT NOT NULL,
          chain_id      INT NOT NULL,
          tx_hash       TEXT,
          trace_ref     TEXT,
          address_from  TEXT,
          address_to    TEXT,
          amount_display TEXT,
          block_time    TIMESTAMPTZ,
          detail        JSONB NOT NULL DEFAULT '{}'
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS risk.finding_evidence;")
    op.execute("DROP TABLE IF EXISTS risk.findings;")
    op.execute("DROP TABLE IF EXISTS risk.scoring_runs;")
    op.execute("DROP TABLE IF EXISTS risk.rulesets;")

    op.execute("DROP TABLE IF EXISTS core.address_labels;")
    op.execute("DROP TABLE IF EXISTS core.label_sources;")
    op.execute("DROP TABLE IF EXISTS core.token_transfers;")
    op.execute("DROP TABLE IF EXISTS core.internal_transfers;")
    op.execute("DROP TABLE IF EXISTS core.transactions;")
    op.execute("DROP TABLE IF EXISTS core.assets;")
    op.execute("DROP TABLE IF EXISTS core.addresses;")
    op.execute("DROP TABLE IF EXISTS core.chains;")

    op.execute("DROP TABLE IF EXISTS ops.chat_traces;")
    op.execute("DROP TABLE IF EXISTS ops.rejected_records;")
    op.execute("DROP TABLE IF EXISTS ops.dq_results;")
    op.execute("DROP TABLE IF EXISTS ops.wallet_ingestion_coverage;")

    op.execute("DROP TABLE IF EXISTS raw.provider_records;")
    op.execute("DROP TABLE IF EXISTS raw.api_fetches;")

    op.execute("DROP TABLE IF EXISTS ops.jobs;")
    op.execute("DROP TABLE IF EXISTS ops.ingestion_runs;")

    op.execute("DROP SCHEMA IF EXISTS ops;")
    op.execute("DROP SCHEMA IF EXISTS risk;")
    op.execute("DROP SCHEMA IF EXISTS marts;")
    op.execute("DROP SCHEMA IF EXISTS core;")
    op.execute("DROP SCHEMA IF EXISTS raw;")
