import os
from typing import Optional
from dotenv import load_dotenv
from loguru import logger


class Config:
    MONGO_URI: str
    MONGO_DB_NAME: str
    GOOGLE_API_TOKEN: str
    JWT_SECRET: str
    JWT_ALG: str
    ENDPOINT: Optional[str]

    def __init__(self, path: str = ".env") -> None:
        load_dotenv(path)

        self.ENDPOINT = os.environ.get("ENDPOINT")
        self.MONGO_URI = os.environ.get("MONGO_URI") or "mongodb://localhost:27017"
        self.MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME") or "meowchat"
        self.GOOGLE_API_TOKEN = os.environ.get("GOOGLE_API_TOKEN") or ""
        self.JWT_SECRET = os.environ.get("JWT_SECRET") or "SECRET"
        self.JWT_ALG = os.environ.get("JWT_ALG") or "HS256"

        if not self.MONGO_URI:
            logger.error("Configuration failed: MONGO_URI is missing.")
            raise ValueError("MONGO_URI must be set in your .env file.")

        if not self.GOOGLE_API_TOKEN:
            logger.warning("GOOGLE_API_TOKEN is not set. AI features might not work.")

        if self.JWT_SECRET == "SECRET":
            logger.warning(
                "JWT_SECRET is not set. DO NOT USE DEFAULT SECRET IN PRODUCTION!!!"
            )

        logger.info("Config successfully loaded!")


config = Config()
__all__ = ["config"]
