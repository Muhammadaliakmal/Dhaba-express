"""Authentication API routes."""

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError

from dhaba.backend.api.deps import DbDep, CurrentUser
from dhaba.backend.core.config import settings
from dhaba.backend.core.rate_limit import limiter
from dhaba.backend.core.security import create_access_token, get_token_user
from dhaba.backend.services.auth import AuthService
from dhaba.backend.schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
    UserResponse,
    RefreshRequest,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.get("/me", response_model=UserResponse)
async def own_profile(user: CurrentUser):
    return user


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, user_data: UserRegister, db: DbDep):
    """Register a new user account."""
    service = AuthService(db)
    try:
        user = await service.register(user_data.username, user_data.email, user_data.password)
        return user
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Username or email already registered") from exc


@router.post("/login", response_model=TokenResponse)
@limiter.limit(settings.RATE_LIMIT_AUTH)
async def login(request: Request, user_data: UserLogin, db: DbDep):
    """Authenticate user and return JWT tokens."""
    service = AuthService(db)
    user = await service.authenticate(user_data.username, user_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wrong username or password",
        )
    if user_data.role is not None and user.role != user_data.role:
        raise HTTPException(status_code=403, detail="This account cannot sign in to this dashboard")
    tokens = await service.create_tokens(user)
    return tokens


@router.post("/refresh-token")
@limiter.limit("5/minute")
async def refresh_token(request: Request, data: RefreshRequest, db: DbDep):
    """Refresh access token using refresh token."""
    user = await get_token_user(db, data.refresh_token, token_type="refresh")
    return {
        "access_token": create_access_token({"sub": user.username, "role": user.role}),
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
