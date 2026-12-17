import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import request_id_ctx
from app.core.tracing import get_current_trace_id, start_span


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID and OpenTelemetry span/trace context to every request."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        token = request_id_ctx.set(request_id)
        try:
            with start_span(
                f"{request.method} {request.url.path}",
                attributes={
                    "http.method": request.method,
                    "http.target": request.url.path,
                    "nexus.request_id": request_id,
                },
            ):
                trace_id = get_current_trace_id()
                if trace_id:
                    request.state.trace_id = trace_id
                response = await call_next(request)
                response.headers["X-Request-ID"] = request_id
                if trace_id:
                    response.headers["X-Trace-ID"] = trace_id
                return response
        finally:
            request_id_ctx.reset(token)
