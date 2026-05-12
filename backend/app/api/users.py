import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_admin, get_current_user
from app.models import User
from app.schemas import ProfileUpdate, UserOut, UserUpdateRoles

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=list[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(User).order_by(User.created_at))
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserOut)
async def get_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return user


@router.patch("/me/profile", response_model=UserOut)
async def update_profile(
    data: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if data.nickname is not None:
        current_user.nickname = data.nickname
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.patch("/{user_id}/roles", response_model=UserOut)
async def update_user_roles(
    user_id: uuid.UUID,
    data: UserUpdateRoles,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    if user.username == "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="System admin roles cannot be modified")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    # Enforce hierarchy: higher roles imply lower roles
    if user.is_publisher:
        user.is_admin = True
    if user.is_proofreader:
        user.is_translator = True
    if user.is_timeline_proofreader:
        user.is_timeliner = True
    # Removing a lower role removes higher roles
    if not user.is_admin:
        user.is_publisher = False
    if not user.is_translator:
        user.is_proofreader = False
    if not user.is_timeliner:
        user.is_timeline_proofreader = False

    await db.commit()
    await db.refresh(user)
    return user
