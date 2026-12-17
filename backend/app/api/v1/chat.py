import uuid

from fastapi import APIRouter, HTTPException, Request, status

from app.schemas.chat import ChatCompletionRequest, ChatCompletionResponse
from app.services.api_key_service import authenticate_api_key
from app.services.cache_service import (
    build_cache_key,
    get_cached_response,
    set_cached_response,
)
from app.services.execution_service import execute_with_fallback
from app.services.rate_limit_service import check_rate_limit
from app.services.usage_service import record_usage_event

router = APIRouter(tags=["Chat"])


def _extract_raw_api_key(request: Request) -> str | None:
    auth = request.headers.get("Authorization")
    if auth and auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.headers.get("X-API-Key")


@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def create_chat_completion(
    payload: ChatCompletionRequest,
    request: Request,
) -> ChatCompletionResponse:
    """Execute a chat completion with auth, rate limiting, caching, routing, and fallback."""
    request_id = getattr(request.state, "request_id", None) or str(uuid.uuid4())

    raw_key = _extract_raw_api_key(request)
    key_id: str | None = None
    if raw_key is not None:
        key_info = await authenticate_api_key(raw_key)
        if key_info is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, revoked, or expired API key.",
            )
        key_id = str(key_info.id)
        await check_rate_limit(key_id, key_info.rate_limit_rpm, key_info.daily_quota)

    bypass = payload.bypass_cache or (
        request.headers.get("X-Cache-Bypass", "").lower() == "true"
    )
    scope_id = key_id or "anonymous"
    cache_key = build_cache_key(payload, scope_id=scope_id)

    if not bypass:
        cached = await get_cached_response(cache_key)
        if cached is not None:
            cached.request_id = request_id
            cached.cache_hit = True
            record_usage_event(
                key_id=key_id,
                provider=cached.provider,
                model=cached.model,
                success=True,
                prompt_tokens=cached.usage.prompt_tokens,
                completion_tokens=cached.usage.completion_tokens,
                total_tokens=cached.usage.total_tokens,
                cache_hit=True,
            )
            return cached

    try:
        response = await execute_with_fallback(payload, request_id=request_id)
    except Exception:
        record_usage_event(
            key_id=key_id,
            provider=payload.provider or "auto",
            model=payload.model or "default",
            success=False,
            cache_hit=False,
        )
        raise

    response.cache_hit = False
    record_usage_event(
        key_id=key_id,
        provider=response.provider,
        model=response.model,
        success=True,
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        total_tokens=response.usage.total_tokens,
        cache_hit=False,
    )
    if not bypass:
        await set_cached_response(cache_key, response)
    return response
