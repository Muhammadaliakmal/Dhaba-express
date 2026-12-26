"""Route limits for authentication. Use shared storage for multiple workers."""

from slowapi import Limiter
from slowapi.util import get_remote_address

from dhaba.backend.core.config import settings

limiter = Limiter(key_func=get_remote_address, storage_uri=settings.RATE_LIMIT_STORAGE_URI)
