import asyncio
import logging

from google import genai
from google.genai import types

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


class GeminiProvider(BaseLLMProvider):
    """Adapter for Google Gemini using the official google-genai SDK."""

    name = "gemini"
    display_name = "Google Gemini"

    async def chat_completion(
        self, request: ChatCompletionRequest, request_id: str
    ) -> ChatCompletionResponse:
        if not self.is_configured():
            raise ProviderNotConfiguredError(self.name)

        model = self.resolve_model(request.model)
        system_parts = [m.content for m in request.messages if m.role == "system"]
        system_instruction = "\n".join(system_parts) if system_parts else None

        contents = [
            types.Content(
                role="model" if m.role == "assistant" else "user",
                parts=[types.Part.from_text(text=m.content)],
            )
            for m in request.messages
            if m.role != "system"
        ]

        config = types.GenerateContentConfig(
            temperature=request.temperature,
            max_output_tokens=request.max_tokens,
            system_instruction=system_instruction,
        )

        client = genai.Client(api_key=self._api_key)
        try:
            response = await asyncio.wait_for(
                client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                ),
                timeout=self.timeout_seconds,
            )
        except TimeoutError as exc:
            logger.warning("Gemini request %s timed out", request_id)
            raise ProviderTimeoutError(self.name, self.timeout_seconds) from exc
        except Exception as exc:
            logger.warning("Gemini request %s failed: %s", request_id, type(exc).__name__)
            raise ProviderAPIError(self.name, str(exc)) from exc

        text = response.text or ""
        usage_meta = getattr(response, "usage_metadata", None)
        prompt_tokens = getattr(usage_meta, "prompt_token_count", 0) or 0
        completion_tokens = getattr(usage_meta, "candidates_token_count", 0) or 0
        total_tokens = getattr(usage_meta, "total_token_count", 0) or (
            prompt_tokens + completion_tokens
        )

        finish_reason = None
        candidates = getattr(response, "candidates", None)
        if candidates:
            finish_reason = str(getattr(candidates[0], "finish_reason", None) or "")

        return ChatCompletionResponse(
            request_id=request_id,
            provider=self.name,
            model=model,
            content=text,
            finish_reason=finish_reason or None,
            usage=TokenUsage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            ),
        )
