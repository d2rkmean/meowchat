from typing import Annotated, Optional
from beanie import Document, Indexed, PydanticObjectId
from datetime import datetime, timezone
import bcrypt


class User(Document):
    username: Annotated[str, Indexed(unique=True)]
    name: str
    password: str
    avatar: Optional[str] = None
    banner: Optional[str] = None
    private_key: str  
    public_key: str  

    class Settings:
        name = "users"

    @staticmethod
    def hash_password(password: str) -> str:
        pwd_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(pwd_bytes, salt)
        return hashed.decode("utf-8")

    def verify_password(self, password: str) -> bool:
        pwd_bytes = password.encode("utf-8")
        hashed_bytes = self.password.encode("utf-8")
        return bcrypt.checkpw(pwd_bytes, hashed_bytes)


class Chat(Document):
    participants: list[str]  
    created_at: datetime = datetime.now(timezone.utc)

    class Settings:
        name = "chats"


class Message(Document):
    chat_id: PydanticObjectId
    sender_username: str
    content: str
    created_at: datetime = datetime.now(timezone.utc)
    edited: bool = False

    class Settings:
        name = "messages"


class Post(Document):
    author_username: str
    content: str
    media_url: Optional[str] = None
    likes: list[str] = []  
    created_at: datetime = datetime.now(timezone.utc)

    class Settings:
        name = "posts"


class Comment(Document):
    post_id: PydanticObjectId
    author_username: str
    content: str
    created_at: datetime = datetime.now(timezone.utc)
    edited: bool = False

    class Settings:
        name = "comments"
