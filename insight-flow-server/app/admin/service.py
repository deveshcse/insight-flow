from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import repository as admin_repo
from app.admin.schemas import AdminUserListResponse, AdminUserRow


async def list_users(session: AsyncSession) -> AdminUserListResponse:
    users = await admin_repo.list_users(session)
    return AdminUserListResponse(
        users=[AdminUserRow.model_validate(user) for user in users]
    )
