import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pymongo import AsyncMongoClient
from beanie import init_beanie
from src.limiter import limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from loguru import logger
from src.config import config
from src.models.database import User, Chat, Message, Post, Comment
from src.routers import auth, profiles, chat, posts, ws


logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level:7}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    enqueue=True,
)
logger.add(
    "data/logs/meowchat.log", rotation="10 MB", retention="5 days", level="DEBUG"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("MeowChat API startup...")
    try:
        client = AsyncMongoClient(config.MONGO_URI)
        db = client.get_database(config.MONGO_DB_NAME)
        await init_beanie(
            database=db,
            document_models=[User, Chat, Message, Post, Comment],
        )
        logger.info("MongoDB connect success!")
        logger.info("Project MeowChat started successfully!")
    except Exception as e:
        logger.critical(f"DB connection error: {e}")
        sys.exit(1)
    yield
    logger.info("Exiting MeowChat API...")


app = FastAPI(
    title="MeowChat Core API",
    version="1.0.0",
    lifespan=lifespan,
)
from fastapi.staticfiles import StaticFiles

app.mount("/static", StaticFiles(directory="uploads"), name="static")

app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def custom_rate_limit_handler(request: Request, exc: RateLimitExceeded):
    logger.warning(f"Too many requests: {get_remote_address(request)}")
    return JSONResponse(
        status_code=429,
        content={"detail": "TOO_MANY_REQUESTS", "retry_after": exc.detail},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="media"), name="static")

app.include_router(auth.router)
app.include_router(profiles.router)
app.include_router(chat.router)
app.include_router(posts.router)
app.include_router(ws.router)
