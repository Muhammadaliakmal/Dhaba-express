"""Authentication service - registration, login, token management."""

from anyio import to_thread
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.core.config import settings
from dhaba.backend.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
)
from dhaba.backend.repositories.user import UserRepository
from dhaba.backend.models.user import User

_DUMMY_PASSWORD_HASH = hash_password("unused-comparison-password")


class AuthService:
    """Authentication business logic service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def register(self, username: str, email: str, password: str) -> User:
        """Register a new user with Argon2 password hashing."""
        existing = await self.user_repo.get_by_username(username)
        if existing:
            raise ValueError("Username already taken")

        existing_email = await self.user_repo.get_by_email(email)
        if existing_email:
            raise ValueError("Email already registered")

        hashed = await to_thread.run_sync(hash_password, password)
        user = User(
            username=username,
            email=email,
            password_hash=hashed,
            role="customer",
            is_active=True,
        )
        return await self.user_repo.create(user)

    async def authenticate(self, username: str, password: str) -> User | None:
        """Authenticate user credentials. Never reveals which part is wrong."""
        user = await self.user_repo.get_by_username(username)
        hashed = user.password_hash if user else _DUMMY_PASSWORD_HASH
        valid = await to_thread.run_sync(verify_password, password, hashed)
        if not valid or user is None or not user.is_active:
            return None
        return user

    async def create_tokens(self, user: User) -> dict:
        """Create access and refresh tokens for authenticated user."""
        claims = {"sub": user.username, "role": user.role}
        access_token = create_access_token(claims)
        refresh_token = create_refresh_token(claims)
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "refresh_token": refresh_token,
            "user": user,
        }
