"""Security middleware: rate limiting (CORS and headers are set up in main.py)."""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.limiter import SlidingWindowLimiter

# The platform health check must never be blocked by the limiter.
EXEMPT_SUFFIXES = ("/health",)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit=60, window=60.0, clock=None):
        super().__init__(app)
        kwargs = {"clock": clock} if clock else {}
        self.limiter = SlidingWindowLimiter(limit=limit, window=window, **kwargs)
        self.limit = limit
        self.window = window

    async def dispatch(self, request, call_next):
        if request.url.path.endswith(EXEMPT_SUFFIXES):
            return await call_next(request)
        client = request.client.host if request.client else "unknown"
        allowed, retry_after = self.limiter.check(client)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate limit exceeded",
                    "limit": self.limit,
                    "window_seconds": int(self.window),
                },
                headers={"Retry-After": str(retry_after)},
            )
        return await call_next(request)
