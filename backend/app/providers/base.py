from abc import ABC, abstractmethod

from app.schemas.chat import ChatCompletionRequest, ChatCompletionResponse, ProviderName


class BaseLLMProvider(ABC):
    """Abstract interface for all LLM provider adapters."""

    name: ProviderName
    display_name: str

    def __init__(self, api_key: str | None, default_model: str, timeout_seconds: float):
        self._api_key = api_key
        self.default_model = default_model
        self.timeout_seconds = timeout_seconds

    def is_configured(self) -> bool:
        """Return True if an API key is configured for this provider."""
        return bool(self._api_key and self._api_key.strip())

    def resolve_model(self, requested_model: str | None) -> str:
        """Return the requested model or fall back to the configured default."""
        return requested_model or self.default_model

    @abstractmethod
    async def chat_completion(
        self, request: ChatCompletionRequest, request_id: str
    ) -> ChatCompletionResponse:
        """Execute a chat completion and return a normalized response."""
