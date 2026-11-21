from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.llm_credentials import (
    LlmCredentialPublic,
    LlmCredentialsListResponse,
    LlmCredentialUpsertRequest,
    LlmCredentialValidateRequest,
    LlmCredentialValidateResponse,
)
from app.services import llm_credential_service
from app.services.llm_credential_validate import validate_credential

router = APIRouter(
    prefix="/settings/llm-credentials",
    tags=["settings"],
)


@router.get("", response_model=LlmCredentialsListResponse)
async def list_llm_credentials(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LlmCredentialsListResponse:
    return await llm_credential_service.list_credentials(
        session, user=current_user
    )


@router.put("/{provider}", response_model=LlmCredentialPublic)
async def upsert_llm_credential(
    provider: str,
    payload: LlmCredentialUpsertRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LlmCredentialPublic:
    return await llm_credential_service.upsert_credential(
        session, user=current_user, provider=provider, payload=payload
    )


@router.delete("/{provider}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm_credential(
    provider: str,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await llm_credential_service.delete_credential(
        session, user=current_user, provider=provider
    )


@router.post(
    "/{provider}/validate",
    response_model=LlmCredentialValidateResponse,
)
async def validate_llm_credential(
    provider: str,
    payload: LlmCredentialValidateRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LlmCredentialValidateResponse:
    return await validate_credential(
        session, user=current_user, provider=provider, payload=payload
    )
