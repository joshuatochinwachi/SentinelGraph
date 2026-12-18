export interface ApiMeta {
  request_id?: string;
  data_as_of: string | null;
  chain_id?: number;
  window?: { start: string; end: string; days: number } | string | null;
  coverage?: { status: string; truncated: boolean } | string | null;
  ruleset_version?: string | null;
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
  source: string;
  published_at?: string | null;
  loaded_at?: string | null;
  record_count?: number | null;
  sha256?: string | null;
}

export interface WatchlistWallet {
  address: string;
  address_kind: string;
  entity_class: string;
  score: number | null;
  band: string;
  coverage_status: string;
  movement_count: number;
  computed_at: string | null;
}

export interface EvidenceRow {
  evidence_id?: number;
  evidence_type?: string;
  evidence_kind: "OBSERVED" | "INFERRED" | string;
  tx_hash: string | null;
  from_address: string | null;
  to_address: string | null;
  amount_display: string | null;
  block_time: string | null;
  explorer_url?: string | null;
  role?: string | null;
}

export interface Finding {
  finding_id: string;
  rule_id: string;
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
  scoring_run_id: string;
  address: string;
  coverage_status: string;
  movement_count: number;
  score: number | null;
  band: string;
  ruleset_version: string;
  as_of_block: number | null;
  computed_at: string;
  output_hash: string;
  disclaimer?: string;
  findings: Finding[];
}

export interface WalletProfile {
  chain_id: number;
  address: string;
  address_kind: string;
  entity_class: string;
  self_labels: { label_type: string; label_value: string; source: string }[];
  warnings: string[];
  metrics: {
    "M-01_tx_count_total": number;
    "M-02_tx_count_initiated"?: number;
    "M-03_tx_count_failed"?: number;
    "M-04_movement_count_in": number;
    "M-04_movement_count_out": number;
    "M-05_volume_native_in_eth": string;
    "M-05_volume_native_out_eth": string;
    "M-14_unique_counterparties": number;
    "M-13_burstiness": number | null;
    "M-16_daily_series": { date: string; tx_count: number }[];
    "M-16_hour_of_day_utc": number[];
    "M-16_day_of_week": number[];
    "M-17_protocol_interactions": {
      protocol: string;
      count: number;
      first_seen: string;
      last_seen: string;
    }[];
    "M-18_coverage": {
      status: string;
      truncated?: boolean;
      covered_block_range?: number[] | null;
      data_as_of?: string | null;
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
  movement_count?: number;
  distinct_tx_count?: number;
  tx_count?: number;
  value_native?: string;
  value_stable_usd_eq?: string;
  sample_tx_hashes?: string[];
  evidence_kind?: string;
}

export interface ConnectedGroup {
  group_id: string | number;
  evidence_kind?: string;
  element_kind?: string;
  addresses?: string[];
  members?: string[];
  description?: string;
  reason?: string;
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
  kind?: string;
  total_movements?: number;
  distinct_tx_count: number;
  inbound_count: number;
  outbound_count: number;
  total_value_native?: string;
  total_value_usd_eq?: string;
  first_seen?: string;
  last_seen?: string;
}

export interface CommonCounterpartiesData {
  address_a: string;
  address_b: string;
  shared_count: number;
  jaccard_similarity: number;
  shared_counterparties: string[];
}

export interface SystemStatus {
  watched_or_covered_wallets: number;
  core_transactions: number;
  latest_coverage_at: string | null;
  label_snapshots: LabelSnapshot[];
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

export interface JobProgress {
  percent?: number;
  stage?: string;
  label?: string;
  records_fetched?: number;
  [key: string]: unknown;
}

export interface JobStatus {
  job_id: string;
  job_type: string;
  status: string;
  address: string | null;
  progress: JobProgress | null;
  error: string | null;
  created_at: string | null;
  finished_at: string | null;
}

export interface ToolTraceItem {
  name: string;
  args: Record<string, unknown>;
  latency_ms: number;
  is_error: boolean;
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
