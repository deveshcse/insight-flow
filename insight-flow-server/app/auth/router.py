from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import password_reset as password_reset_service
from app.auth import preferences as preferences_service
from app.auth import registration as registration_service
from app.auth import service as auth_service
from app.auth.models import User
from app.auth.schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    TokenPairResponse,
    UserPreferencesUpdate,
    UserPublic,
)
from app.core.cookies import (
    REFRESH_COOKIE_NAME,
    clear_refresh_cookie,
    set_refresh_cookie,
)
from app.core.dependencies import get_current_user, get_current_user_optional
from app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_response(tokens: TokenPairResponse, response: Response) -> AuthResponse:
    set_refresh_cookie(response, tokens.refresh_token)
    return AuthResponse(
        access_token=tokens.access_token,
        token_type=tokens.token_type,
        user=tokens.user,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    body: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    tokens = await registration_service.register(
        session,
        name=body.name,
        email=body.email,
        password=body.password,
        accept_terms=body.accept_terms,
    )
    return _auth_response(tokens, response)


@router.post("/login", response_model=AuthResponse)
async def login(
    body: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    tokens = await auth_service.login(
        session, email=body.email, password=body.password
    )
    return _auth_response(tokens, response)


@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not refresh_token:
        # Optional JSON body fallback (cookie is preferred).
        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001
            payload = None
        if isinstance(payload, dict):
            candidate = payload.get("refresh_token")
            if isinstance(candidate, str) and candidate.strip():
                refresh_token = candidate.strip()
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )
    tokens = await auth_service.refresh(session, refresh_token=refresh_token)
    return _auth_response(tokens, response)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> MessageResponse:
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    await auth_service.logout(
        session, user=current_user, refresh_token=refresh_token
    )
    clear_refresh_cookie(response)
    return MessageResponse(message="Logged out")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    body: ForgotPasswordRequest, session: AsyncSession = Depends(get_db)
) -> MessageResponse:
    message = await password_reset_service.forgot_password(session, email=body.email)
    return MessageResponse(message=message)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    body: ResetPasswordRequest, session: AsyncSession = Depends(get_db)
) -> MessageResponse:
    message = await password_reset_service.reset_password(
        session, token=body.token, password=body.password
    )
    return MessageResponse(message=message)


@router.get("/me", response_model=UserPublic)
async def me(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPublic:
    """Fresh profile from DB (access JWT is identity-only for other routes)."""
    return await auth_service.get_me(session, user_id=current_user.id)


@router.patch("/preferences", response_model=UserPublic)
async def update_preferences(
    body: UserPreferencesUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPublic:
    """Persist product-tour completion and terms accept/reject across devices."""
    return await preferences_service.update_preferences(
        session, user_id=current_user.id, body=body
    )
