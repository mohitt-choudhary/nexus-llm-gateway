import logging

import groq

from app.core.exceptions import (
    ProviderAPIError,
    ProviderNotConfiguredError,
    ProviderTimeoutError,
)
from app.providers.base import BaseLLMProvider
from app.schemas.chat import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    TokenUsage,
)

logger = logging.getLogger(__name__)


class GroqProvider(BaseLLMProvider):
    """Adapter for Groq using the official groq SDK."""

    name = "groq"
    display_name = "Groq"

    async def chat_completion(
        self, request: ChatCompletionRequest, request_id: str
    ) -> ChatCompletionResponse:
        if not self.is_configured():
            raise ProviderNotConfiguredError(self.name)

        model = self.resolve_model(request.model)
        messages = [{"role": m.role, "content": m.content} for m in request.messages]

        client = groq.AsyncGroq(
            api_key=self._api_key,
            timeout=self.timeout_seconds,
        )
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,  # type: ignore[arg-type]
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )
        except (groq.APITimeoutError, TimeoutError) as exc:
            logger.warning("Groq request %s timed out", request_id)
            raise ProviderTimeoutError(self.name, self.timeout_seconds) from exc
        except Exception as exc:
            logger.warning("Groq request %s failed: %s", request_id, type(exc).__name__)
            raise ProviderAPIError(self.name, str(exc)) from exc

        choice = response.choices[0]
        content = choice.message.content or ""
        usage = response.usage

        return ChatCompletionResponse(
            request_id=request_id,
            provider=self.name,
            model=response.model or model,
            content=content,
            finish_reason=choice.finish_reason,
            usage=TokenUsage(
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
            ),
        )
