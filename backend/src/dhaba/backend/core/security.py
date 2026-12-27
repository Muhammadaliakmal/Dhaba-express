"""Security: JWT authentication, Argon2 password hashing, RBAC."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Annotated

from jose import JWTError, jwt
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from dhaba.backend.core.config import settings
from dhaba.backend.core.database import DbSession
from dhaba.backend.core.rate_limit import limit_authenticated_request
from dhaba.backend.models.user import User

logger = logging.getLogger(__name__)

hasher = PasswordHasher()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    """Hash a plain password using Argon2 (preserves learning objective)."""
    return hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against an Argon2 hash."""
    try:
        hasher.verify(hashed_password, plain_password)
        return True
    except Exception:
        return False


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta if expires_delta is not None else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access", "iss": settings.JWT_ISSUER, "aud": settings.JWT_AUDIENCE})
    return jwt.encode(to_encode, settings.SECRET_KEY.get_secret_value(), algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict[str, Any]) -> str:
    """Create a JWT refresh token with longer expiry."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh", "iss": settings.JWT_ISSUER, "aud": settings.JWT_AUDIENCE})
    return jwt.encode(to_encode, settings.SECRET_KEY.get_secret_value(), algorithm=settings.ALGORITHM)


def decode_token(token: str, token_type: str = "access") -> dict[str, Any]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY.get_secret_value(), algorithms=[settings.ALGORITHM],
            issuer=settings.JWT_ISSUER, audience=settings.JWT_AUDIENCE,
            options={"require_exp": True, "require_sub": True, "require_iss": True, "require_aud": True},
        )
        if payload.get("type") != token_type or not payload["sub"]:
            raise JWTError("Invalid token purpose or subject")
        return payload
    except (JWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def get_current_user(
    request: Request,
    db: DbSession,
    token: str = Depends(oauth2_scheme),
) -> User:
    """Get the current authenticated user from JWT token."""
    user = await get_token_user(db, token)
    limit_authenticated_request(request, str(user.id))
    return user


async def get_token_user(db: DbSession, token: str, token_type: str = "access") -> User:
    """Resolve a valid token to its current account and role."""
    username = decode_token(token, token_type)["sub"]

    from dhaba.backend.repositories.user import UserRepository

    repo = UserRepository(db)
    user = await repo.get_by_username(username)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )
    return user


def require_role(*roles: str):
    """Dependency factory that enforces role-based access control."""

    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return role_checker


# Pre-built role dependencies
require_customer = require_role("customer")
require_admin = require_role("admin")
require_kitchen_staff = require_role("kitchen_staff")
require_staff = require_role("staff")

# User type for type hints
CurrentUser = Annotated[User, Depends(get_current_user)]
