from fastapi import APIRouter, HTTPException, status, Request, Depends
from src.models.api import RegisterUser, LoginUser, LoginResponse
from src.models.database import User
from src.utils.auth import get_current_user
from pymongo.errors import DuplicateKeyError
from datetime import datetime, timezone, timedelta
from src.limiter import limiter
from src.config import config
from loguru import logger
import jwt

router = APIRouter(prefix="/auth")


def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=1)
    to_encode = {"sub": username, "exp": expire}
    return jwt.encode(to_encode, config.JWT_SECRET, algorithm=config.JWT_ALG)


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/hour")
async def register(request: Request, user: RegisterUser) -> dict:
    hash_pass: str = User.hash_password(user.password)
    new_user = User(
        username=user.username,
        name=user.name,
        password=hash_pass,
        private_key=user.private_key,
        public_key=user.public_key,
    )
    try:
        await new_user.insert()
        logger.info(f"Registered new user {new_user.username}")
    except DuplicateKeyError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "USERNAME_EXISTS")
    except Exception as e:
        logger.error(f"Registration failed with error: {e}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR)
    return {"success": True}


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def login(request: Request, user_data: LoginUser) -> dict:
    db_user = await User.find_one(User.username == user_data.username)
    if not db_user:
        logger.warning(f"Login failed: user {user_data.username} not found")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS")
    if not db_user.verify_password(user_data.password):
        logger.warning(f"Login failed: wrong password for user {user_data.username}")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS")
    token = create_access_token(db_user.username)
    logger.info(f"User {db_user.username} logged in successfully!")
    return {"username": db_user.username, "name": db_user.name, "token": token}


@router.get("/download_key", status_code=status.HTTP_200_OK)
async def download_key(current_user: User = Depends(get_current_user)) -> dict:
    return {"private_key": current_user.private_key}