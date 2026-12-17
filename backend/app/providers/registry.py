from app.core.config import Settings, get_settings
from app.core.exceptions import ProviderNotFoundError
from app.providers.base import BaseLLMProvider
from app.providers.gemini import GeminiProvider
from app.providers.groq_provider import GroqProvider
from app.providers.openai_provider import OpenAIProvider
from app.schemas.chat import ProviderName, ProviderStatusInfo


def build_providers(settings: Settings | None = None) -> dict[ProviderName, BaseLLMProvider]:
    """Instantiate all supported provider adapters from current settings."""
    cfg = settings or get_settings()
    return {
        "gemini": GeminiProvider(
            api_key=cfg.gemini_api_key,
            default_model=cfg.gemini_default_model,
            timeout_seconds=cfg.provider_timeout_seconds,
        ),
        "openai": OpenAIProvider(
            api_key=cfg.openai_api_key,
            default_model=cfg.openai_default_model,
            timeout_seconds=cfg.provider_timeout_seconds,
        ),
        "groq": GroqProvider(
            api_key=cfg.groq_api_key,
            default_model=cfg.groq_default_model,
            timeout_seconds=cfg.provider_timeout_seconds,
        ),
    }


def get_provider(name: str, settings: Settings | None = None) -> BaseLLMProvider:
    """Return the requested provider adapter or raise ProviderNotFoundError."""
    providers = build_providers(settings)
    provider = providers.get(name)  # type: ignore[arg-type]
    if provider is None:
        raise ProviderNotFoundError(name)
    return provider


def list_provider_statuses(settings: Settings | None = None) -> list[ProviderStatusInfo]:
    """Return configuration status for all supported providers."""
    providers = build_providers(settings)
    return [
        ProviderStatusInfo(
            name=p.name,
            display_name=p.display_name,
            configured=p.is_configured(),
            default_model=p.default_model,
        )
        for p in providers.values()
    ]
