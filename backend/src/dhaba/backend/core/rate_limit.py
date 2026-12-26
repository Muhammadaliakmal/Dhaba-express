"""Route limits for authentication. Use shared storage for multiple workers."""

from fastapi import HTTPException, Request
from limits import parse
from slowapi import Limiter
from slowapi.util import get_remote_address

from dhaba.backend.core.config import settings

limiter = Limiter(key_func=get_remote_address, storage_uri=settings.RATE_LIMIT_STORAGE_URI)


def limit_authenticated_request(request: Request, account_id: str) -> None:
    path = request.url.path.removeprefix("/api/v1")
    if path == "/admin/notifications/send":
        scope, rate = "notifications", "10/minute"
    elif request.method in {"POST", "PUT"} and (
        (path.startswith("/admin/orders/") and path.endswith("/status"))
        or path.startswith(("/payments/verify/", "/admin/backups"))
        or path == "/payments/reconcile"
    ):
        scope, rate = "protected-write", settings.RATE_LIMIT_SENSITIVE
    elif path.startswith("/orders/") and path.endswith("/track"):
        scope, rate = "tracking", "60/minute"
    else:
        scope, rate = "authenticated", settings.RATE_LIMIT_DEFAULT
    if not limiter.limiter.hit(parse(rate), scope, account_id):
        raise HTTPException(status_code=429, detail="Too many requests. Try again later.")
