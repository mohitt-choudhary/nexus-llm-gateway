import type {
  APIKeyCreateRequest,
  APIKeyCreateResponse,
  APIKeyInfo,
  ChatCompletionRequest,
  ChatCompletionResponse,
  ExecutionLogEntry,
  GatewayInfo,
  GatewayRuntimeSettings,
  HealthStatus,
  ProviderHealthInfo,
  ProviderStatusInfo,
  RoutingConfig,
  RoutingDecision,
  UsageSummaryResponse,
} from "../types/gateway";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export async function fetchGatewayInfo(): Promise<GatewayInfo> {
  const res = await fetch(`${API_BASE}/api/v1/info`);
  if (!res.ok) {
    throw new Error(`Failed to fetch gateway info: ${res.status}`);
  }
  return res.json();
}

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) {
    throw new Error(`Health check failed: ${res.status}`);
  }
  return res.json();
}

export async function fetchProviders(): Promise<ProviderStatusInfo[]> {
  const res = await fetch(`${API_BASE}/api/v1/providers`);
  if (!res.ok) {
    throw new Error(`Failed to fetch providers: ${res.status}`);
  }
  return res.json();
}

export async function sendChatCompletion(
  payload: ChatCompletionRequest
): Promise<ChatCompletionResponse> {
  const res = await fetch(`${API_BASE}/api/v1/chat/completions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error ?? `Request failed with status ${res.status}`);
  }
  return data;
}

export async function fetchRoutingConfig(): Promise<RoutingConfig> {
  const res = await fetch(`${API_BASE}/api/v1/routing/config`);
  if (!res.ok) {
    throw new Error(`Failed to fetch routing config: ${res.status}`);
  }
  return res.json();
}

export async function updateRoutingConfig(
  config: RoutingConfig
): Promise<RoutingConfig> {
  const res = await fetch(`${API_BASE}/api/v1/routing/config`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(config),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error ?? `Failed to update routing config: ${res.status}`);
  }
  return data;
}

export async function fetchRoutingDecision(
  requestId: string
): Promise<RoutingDecision> {
  const res = await fetch(
    `${API_BASE}/api/v1/routing/decision/${encodeURIComponent(requestId)}`
  );
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail ?? `Decision not found (${res.status})`);
  }
  return data;
}

export async function fetchExecutionLogs(
  limit = 50
): Promise<ExecutionLogEntry[]> {
  const res = await fetch(`${API_BASE}/api/v1/logs?limit=${limit}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch execution logs: ${res.status}`);
  }
  return res.json();
}

export async function fetchApiKeys(): Promise<APIKeyInfo[]> {
  const res = await fetch(`${API_BASE}/api/v1/keys`);
  if (!res.ok) throw new Error(`Failed to fetch API keys: ${res.status}`);
  return res.json();
}

export async function createApiKey(
  payload: APIKeyCreateRequest
): Promise<APIKeyCreateResponse> {
  const res = await fetch(`${API_BASE}/api/v1/keys`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail ?? `Failed to create key (${res.status})`);
  return data;
}

export async function revokeApiKey(keyId: string): Promise<APIKeyInfo> {
  const res = await fetch(`${API_BASE}/api/v1/keys/${encodeURIComponent(keyId)}`, {
    method: "DELETE",
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail ?? `Failed to revoke key (${res.status})`);
  return data;
}

export async function fetchUsageSummary(): Promise<UsageSummaryResponse> {
  const res = await fetch(`${API_BASE}/api/v1/usage/summary`);
  if (!res.ok) throw new Error(`Failed to fetch usage summary: ${res.status}`);
  return res.json();
}

export async function fetchRuntimeSettings(): Promise<GatewayRuntimeSettings> {
  const res = await fetch(`${API_BASE}/api/v1/settings`);
  if (!res.ok) throw new Error(`Failed to fetch settings: ${res.status}`);
  return res.json();
}

export async function updateRuntimeSettings(
  payload: GatewayRuntimeSettings
): Promise<GatewayRuntimeSettings> {
  const res = await fetch(`${API_BASE}/api/v1/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Failed to save settings: ${res.status}`);
  return res.json();
}

export async function clearGatewayCache(): Promise<{ deleted_keys: number }> {
  const res = await fetch(`${API_BASE}/api/v1/cache`, { method: "DELETE" });
  if (!res.ok) throw new Error(`Failed to clear cache: ${res.status}`);
  return res.json();
}

export async function fetchProviderHealth(): Promise<ProviderHealthInfo[]> {
  const res = await fetch(`${API_BASE}/api/v1/providers/health`);
  if (!res.ok) throw new Error(`Failed to fetch provider health: ${res.status}`);
  return res.json();
}
