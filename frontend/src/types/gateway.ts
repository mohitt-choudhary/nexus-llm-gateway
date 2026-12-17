export type NavSection =
  | "overview"
  | "providers"
  | "routing"
  | "api-keys"
  | "request-logs"
  | "usage-analytics"
  | "settings";

export interface GatewayInfo {
  name: string;
  version: string;
  environment: string;
}

export interface HealthStatus {
  status: string;
}

export type ProviderName = "gemini" | "openai" | "groq";

export interface ProviderStatusInfo {
  name: ProviderName;
  display_name: string;
  configured: boolean;
  default_model: string;
}

export interface ChatMessage {
  role: "system" | "user" | "assistant";
  content: string;
}

export interface ChatCompletionRequest {
  provider: ProviderName;
  model?: string;
  messages: ChatMessage[];
  temperature: number;
  max_tokens?: number;
}

export interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface AttemptRecord {
  provider: ProviderName;
  attempt_number: number;
  status: "success" | "failed";
  failure_category?: string | null;
  retry_delay_ms: number;
  error_message?: string | null;
}

export interface ChatCompletionResponse {
  request_id: string;
  provider: ProviderName;
  model: string;
  content: string;
  finish_reason: string | null;
  usage: TokenUsage;
  routing_strategy?: string | null;
  routing_reason?: string | null;
  selected_provider?: ProviderName | null;
  fallback_occurred?: boolean;
  attempt_count?: number;
  total_latency_ms?: number;
  attempts?: AttemptRecord[];
}

export interface ExecutionLogEntry {
  request_id: string;
  original_provider: ProviderName;
  final_provider: ProviderName | null;
  attempted_providers: ProviderName[];
  attempt_count: number;
  fallback_occurred: boolean;
  fallback_reason: string | null;
  final_status: string;
  failure_category: string | null;
  total_duration_ms: number;
  attempts: AttemptRecord[];
  created_at: string;
}

export interface APIKeyCreateRequest {
  name: string;
  description?: string;
  rate_limit_rpm: number;
  daily_quota: number;
  expires_at?: string;
}

export interface APIKeyInfo {
  id: string;
  name: string;
  description: string | null;
  key_prefix: string;
  is_active: boolean;
  rate_limit_rpm: number;
  daily_quota: number;
  expires_at: string | null;
  revoked_at: string | null;
  last_used_at: string | null;
  created_at: string;
}

export interface APIKeyCreateResponse extends APIKeyInfo {
  raw_key: string;
}

export interface ProviderModelBreakdown {
  provider: string;
  model: string;
  requests: number;
  total_tokens: number;
}

export interface DailyUsagePoint {
  date: string;
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  total_tokens: number;
}

export interface UsageSummaryResponse {
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number | null;
  cache_hits: number;
  cache_misses: number;
  cache_hit_ratio: number;
  breakdown: ProviderModelBreakdown[];
  daily: DailyUsagePoint[];
}

export interface GatewayRuntimeSettings {
  cache_enabled: boolean;
  default_cache_ttl_seconds: number;
  default_rate_limit_rpm: number;
  default_daily_quota: number;
}

export interface ProviderHealthInfo {
  name: string;
  display_name: string;
  configured: boolean;
  state: "unconfigured" | "configured" | "available" | "degraded" | "unavailable";
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  failure_rate: number;
  avg_latency_ms: number | null;
}

export type RoutingStrategy =
  | "priority"
  | "lowest_cost"
  | "lowest_latency"
  | "explicit"
  | "capability";

export interface ProviderRoutingRule {
  enabled: boolean;
  priority: number;
  supported_models: string[];
  cost_per_1k_tokens: number;
  avg_latency_ms: number;
  capabilities: string[];
}

export interface RoutingConfig {
  strategy: RoutingStrategy;
  default_provider: ProviderName;
  providers: Record<ProviderName, ProviderRoutingRule>;
}

export interface RoutingDecision {
  request_id: string;
  selected_provider: ProviderName;
  selected_model: string;
  strategy: RoutingStrategy;
  reason: string;
  routed_at: string;
}
