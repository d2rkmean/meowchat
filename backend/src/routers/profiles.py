from fastapi import APIRouter, HTTPException, status, Depends
from src.models.api import ProfileResponse, UpdateProfileRequest
from src.models.database import User
from src.utils.auth import get_current_user
from loguru import logger

router = APIRouter(prefix="/profiles")


@router.get("/get_me", response_model=ProfileResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> ProfileResponse:
    return ProfileResponse(
        username=current_user.username,
        name=current_user.name,
        avatar=current_user.avatar,
        banner=current_user.banner,
        public_key=current_user.public_key,
    )


@router.get("/get_user", response_model=ProfileResponse)
async def get_user(
    username: str,
    current_user: User = Depends(get_current_user),
) -> ProfileResponse:
    user = await User.find_one(User.username == username)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND")
    return ProfileResponse(
        username=user.username,
        name=user.name,
        avatar=user.avatar,
        banner=user.banner,
        public_key=user.public_key,
    )


@router.patch("/update_profile", status_code=status.HTTP_200_OK)
async def update_profile(
    data: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "NO_FIELDS_TO_UPDATE")
    for field, value in update_data.items():
        setattr(current_user, field, value)
    await current_user.save()
    return {"success": True}