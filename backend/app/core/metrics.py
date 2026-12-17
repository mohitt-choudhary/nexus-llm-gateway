from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "nexus_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_LATENCY_SECONDS = Histogram(
    "nexus_http_request_latency_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
)

LLM_REQUESTS_TOTAL = Counter(
    "nexus_llm_requests_total",
    "Total LLM requests by provider, model, and status",
    ["provider", "model", "status"],
)

LLM_RETRIES_TOTAL = Counter(
    "nexus_llm_retries_total",
    "Total LLM retry attempts by provider and failure category",
    ["provider", "category"],
)

LLM_FALLBACKS_TOTAL = Counter(
    "nexus_llm_fallbacks_total",
    "Total LLM fallbacks between providers",
    ["from_provider", "to_provider"],
)

CACHE_EVENTS_TOTAL = Counter(
    "nexus_cache_events_total",
    "Total cache hits and misses",
    ["event"],
)

RATE_LIMIT_REJECTIONS_TOTAL = Counter(
    "nexus_rate_limit_rejections_total",
    "Total rate limit rejections",
)

LLM_TOKENS_TOTAL = Counter(
    "nexus_llm_tokens_total",
    "Total LLM tokens processed",
    ["provider", "type"],
)

ACTIVE_PROVIDER_EXECUTIONS = Gauge(
    "nexus_active_provider_executions",
    "Currently active provider executions",
    ["provider"],
)
