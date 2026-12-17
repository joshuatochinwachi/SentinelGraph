import type {
  ApiEnvelope,
  ApiErrorBody,
  ChatResponse,
  CommonCounterpartiesData,
  CounterpartyItem,
  DqCheck,
  JobStatus,
  RelationshipsData,
  RiskData,
  RuleEntry,
  SystemStatus,
  TransactionItem,
  WalletProfile,
  WatchlistWallet,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") ||
  "https://sentinelgraph-api.joshuatochinwachi.online";

const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "";

export class ApiClientError extends Error {
  code: string;
  status: number;
  hint: string;

  constructor(status: number, code: string, message: string, hint = "") {
    super(message);
    this.status = status;
    this.code = code;
    this.hint = hint;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<ApiEnvelope<T>> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  if (API_KEY) {
    headers["X-API-Key"] = API_KEY;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });

  const json = await res.json().catch(() => null);
  if (!res.ok) {
    const err = (json as ApiErrorBody | null)?.error;
    throw new ApiClientError(
      res.status,
      err?.code || `HTTP_${res.status}`,
      err?.message || `Request failed with status ${res.status}`,
      err?.hint || ""
    );
  }
  return json as ApiEnvelope<T>;
}

export const api = {
  getSystemStatus: () => request<SystemStatus>("/api/v1/status"),

  listWallets: (band?: string, q?: string) => {
    const params = new URLSearchParams();
    if (band && band !== "ALL") params.set("band", band);
    if (q) params.set("q", q);
    const qs = params.toString();
    return request<{ wallets: WatchlistWallet[] }>(`/api/v1/wallets${qs ? `?${qs}` : ""}`);
  },

  getWalletSummary: (address: string, windowDays = 90) =>
    request<{ summary: RiskData; profile_meta: WalletProfile }>(
      `/api/v1/wallets/${address}?window_days=${windowDays}`
    ),

  getWalletProfile: (address: string, windowDays = 90) =>
    request<WalletProfile>(`/api/v1/wallets/${address}/profile?window_days=${windowDays}`),

  getWalletRisk: (address: string, windowDays = 90, recompute = false) =>
    request<RiskData>(
      `/api/v1/wallets/${address}/risk?window_days=${windowDays}&recompute=${recompute}`
    ),

  getWalletRelationships: (address: string, depth = 2, windowDays = 90) =>
    request<RelationshipsData>(
      `/api/v1/wallets/${address}/relationships?depth=${depth}&window_days=${windowDays}`
    ),

  getWalletCounterparties: (address: string, limit = 25) =>
    request<{ counterparties: CounterpartyItem[] }>(
      `/api/v1/wallets/${address}/counterparties?limit=${limit}`
    ),

  getCommonCounterparties: (addrA: string, addrB: string, windowDays = 90) =>
    request<CommonCounterpartiesData>(
      `/api/v1/wallets/${addrA}/common-counterparties/${addrB}?window_days=${windowDays}`
    ),

  getWalletTransactions: (
    address: string,
    opts?: { direction?: string; asset?: string; limit?: number; cursor?: string | null }
  ) => {
    const params = new URLSearchParams();
    if (opts?.direction) params.set("direction", opts.direction);
    if (opts?.asset) params.set("asset", opts.asset);
    if (opts?.limit) params.set("limit", String(opts.limit));
    if (opts?.cursor) params.set("cursor", opts.cursor);
    const qs = params.toString();
    return request<{ transactions: TransactionItem[]; next_cursor: string | null }>(
      `/api/v1/wallets/${address}/transactions${qs ? `?${qs}` : ""}`
    );
  },

  requestIngestion: (address: string, days = 180) =>
    request<JobStatus>(`/api/v1/wallets/${address}/ingestion?days=${days}`, {
      method: "POST",
    }),

  getJobStatus: (jobId: string) => request<JobStatus>(`/api/v1/jobs/${jobId}`),

  getRules: () => request<{ rules: RuleEntry[] }>("/api/v1/rules"),

  getRuleset: () =>
    request<{ ruleset_version: string; sha256: string; config: Record<string, unknown> }>(
      "/api/v1/ruleset"
    ),

  getDqLatest: () => request<{ checks: DqCheck[] }>("/api/v1/data-quality/latest"),

  chat: (message: string, sessionId?: string | null) =>
    request<ChatResponse>("/api/v1/chat", {
      method: "POST",
      body: JSON.stringify({ message, session_id: sessionId || undefined }),
    }),
};
