export interface ApiMeta {
  data_as_of: string | null;
  chain_id?: number;
  window?: string | null;
  coverage?: string | null;
  ruleset_version?: string | null;
  ruleset_hash?: string | null;
  disclaimer_id?: string | null;
  total_count?: number;
  truncated?: boolean;
  label_snapshots?: LabelSnapshot[];
}

export interface ApiEnvelope<T> {
  data: T;
  meta: ApiMeta;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    hint?: string;
    details?: Record<string, unknown>;
    request_id?: string;
  };
}

export interface LabelSnapshot {
  name: string;
  snapshot_date?: string | null;
  record_count?: number | null;
  sha256?: string | null;
}

export interface WatchlistWallet {
  address: string;
  chain_id: number;
  address_kind: string | null;
  entity_class: string | null;
  risk_band: string | null;
  risk_score: number | null;
  window_days: number | null;
  scored_at: string | null;
  coverage_status: string | null;
  last_ingested_at: string | null;
  last_activity_at?: string | null;
  tx_count_window?: number | null;
  labels?: string[];
}

export interface EvidenceRow {
  evidence_id?: number;
  evidence_type: string;
  evidence_kind: "OBSERVED" | "INFERRED" | string;
  tx_hash: string | null;
  from_address: string | null;
  to_address: string | null;
  amount_display: string | null;
  block_time: string | null;
  role?: string | null;
}

export interface Finding {
  finding_id: string;
  rule_id: string;
  rule_name: string;
  severity: string;
  confidence: string;
  evidence_kind: "OBSERVED" | "INFERRED" | string;
  headline: string;
  reasoning: string;
  limitations: string;
  occurrences: number;
  score_contribution: number;
  evidence: EvidenceRow[];
}

export interface RiskData {
  address: string;
  chain_id: number;
  window_days: number;
  risk_band: string;
  risk_score: number | null;
  entity_class: string;
  warnings: string[];
  ruleset_version: string;
  ruleset_hash: string;
  scored_at: string;
  findings: Finding[];
  explanation?: {
    summary?: string;
    formula?: string;
    limitations?: string[];
  };
  limitations?: string[];
  disclaimer?: string;
}

export interface WalletProfile {
  address: string;
  chain_id: number;
  window_days: number;
  metrics: {
    "M-01_tx_count_total"?: number;
    "M-02_movements_in"?: number;
    "M-02_movements_out"?: number;
    "M-05_total_in_eth"?: string | number;
    "M-06_total_out_eth"?: string | number;
    "M-14_unique_counterparties"?: number;
    "M-15_burstiness_cv"?: number | null;
    "M-16_daily_series": { date: string; tx_count: number; volume_eth?: string }[];
    "M-16_hour_of_day_utc": { hour: number; tx_count: number }[];
    "M-16_day_of_week": { day: string; tx_count: number }[];
    "M-17_protocol_interactions"?: { address: string; label: string; tx_count: number }[];
    "M-18_coverage": {
      status: string;
      from_block?: number | null;
      to_block?: number | null;
      last_ingested_at?: string | null;
      truncated?: boolean;
    };
    [key: string]: unknown;
  };
}

export interface GraphNode {
  id: string;
  label?: string | null;
  risk_band?: string | null;
  is_hub?: boolean;
  is_center?: boolean;
  address_kind?: string | null;
}

export interface GraphEdge {
  source: string;
  target: string;
  tx_count: number;
  total_eth?: string | number;
  element_kind?: string;
}

export interface ConnectedGroup {
  group_id: string;
  element_kind: string;
  members: string[];
  reason: string;
}

export interface RelationshipsData {
  center: string;
  depth: number;
  truncated: boolean;
  nodes: GraphNode[];
  edges: GraphEdge[];
  connected_groups?: ConnectedGroup[];
}

export interface TransactionItem {
  tx_hash: string;
  block_number: number;
  block_time: string;
  from_address: string;
  to_address: string;
  direction: string;
  asset_symbol_untrusted?: string | null;
  asset_class: string;
  amount_display: string;
  movement_kind: string;
}

export interface CounterpartyItem {
  counterparty: string;
  tx_count: number;
  in_count: number;
  out_count: number;
  total_value_eth?: string | number;
  labels?: string[];
  is_hub?: boolean;
}

export interface CommonCounterpartiesData {
  address_a: string;
  address_b: string;
  shared_count: number;
  jaccard_similarity: number;
  shared_counterparties: string[];
}

export interface SystemStatus {
  data_as_of: string | null;
  watched_or_covered_wallets: number;
  last_pipeline_runs: {
    run_id: string;
    run_type: string;
    status: string;
    started_at: string;
    finished_at: string | null;
  }[];
  label_snapshots: LabelSnapshot[];
  ruleset_version?: string;
}

export interface DqCheck {
  check_name: string;
  scope: string;
  status: "PASS" | "WARN" | "FAIL" | string;
  observed: unknown;
  checked_at: string;
}

export interface RuleEntry {
  rule_id: string;
  name: string;
  category: string;
  severity: string;
  max_points: number;
  description: string;
  limitations?: string;
  enabled?: boolean;
}

export interface JobStatus {
  job_id: string;
  job_type: string;
  status: string;
  address: string | null;
  progress: Record<string, unknown> | null;
  error: string | null;
  created_at: string | null;
  finished_at: string | null;
}

export interface ToolTraceItem {
  tool: string;
  args: Record<string, unknown>;
  latency_ms: number;
  status: string;
  result_digest?: string;
}

export interface GroundingSummary {
  grounded: boolean;
  ungrounded_tx_hashes: string[];
  ungrounded_addresses: string[];
  checked_tx_count: number;
  checked_address_count: number;
}

export interface ChatResponse {
  trace_id: string;
  session_id: string;
  provider: string;
  model: string;
  answer: string;
  tool_trace: ToolTraceItem[];
  grounding: GroundingSummary;
}
