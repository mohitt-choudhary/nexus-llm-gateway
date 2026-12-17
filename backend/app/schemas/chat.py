from typing import Literal

from pydantic import BaseModel, Field

ProviderName = Literal["gemini", "openai", "groq"]


class ChatMessage(BaseModel):
    """Normalized chat message."""

    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ChatCompletionRequest(BaseModel):
    """Standardized chat completion request."""

    provider: ProviderName | None = None
    model: str | None = Field(default=None, min_length=1)
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1, le=32768)
    required_capability: str | None = Field(default=None, min_length=1)
    bypass_cache: bool = False


class TokenUsage(BaseModel):
    """Normalized token usage metadata."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class AttemptRecord(BaseModel):
    """Execution record for a single provider attempt."""

    provider: ProviderName
    attempt_number: int
    status: Literal["success", "failed"]
    failure_category: str | None = None
    retry_delay_ms: int = 0
    error_message: str | None = None


class ChatCompletionResponse(BaseModel):
    """Standardized chat completion response."""

    request_id: str
    provider: ProviderName
    model: str
    content: str
    finish_reason: str | None = None
    usage: TokenUsage
    routing_strategy: str | None = None
    routing_reason: str | None = None
    selected_provider: ProviderName | None = None
    fallback_occurred: bool = False
    attempt_count: int = 1
    total_latency_ms: int = 0
    attempts: list[AttemptRecord] = Field(default_factory=list)
    cache_hit: bool = False


class ProviderStatusInfo(BaseModel):
    """Public status of a configured LLM provider (never exposes secrets)."""

    name: ProviderName
    display_name: str
    configured: bool
    default_model: str
