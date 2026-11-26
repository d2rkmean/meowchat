from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime





class RegisterUser(BaseModel):
    username: str = Field(min_length=5, max_length=16, pattern=r"^[a-zA-Z0-9]+$")
    name: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=6, max_length=32)
    private_key: str
    public_key: str


class LoginUser(BaseModel):
    username: str = Field(min_length=5, max_length=16, pattern=r"^[a-zA-Z0-9]+$")
    password: str = Field(min_length=6, max_length=32)


class LoginResponse(BaseModel):
    username: str
    name: str
    token: str





class ProfileResponse(BaseModel):
    username: str
    name: str
    avatar: Optional[str]
    banner: Optional[str]
    public_key: str


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=32)
    avatar: Optional[str] = None
    banner: Optional[str] = None





class CreateChatRequest(BaseModel):
    recipient_username: str
    

class CreateChatResponse(BaseModel):
    chat_id: str


class SendMessageRequest(BaseModel):
    chat_id: str
    content: str


class EditMessageRequest(BaseModel):
    message_id: str
    content: str


class MessageResponse(BaseModel):
    message_id: str
    chat_id: str
    sender_username: str
    content: str
    created_at: datetime
    edited: bool = False


class ChatHistoryResponse(BaseModel):
    chat_id: str
    messages: list[MessageResponse]


class EncryptionKeyResponse(BaseModel):
    public_key: str





class UploadPostRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4096)
    media_url: Optional[str] = None


class PostResponse(BaseModel):
    post_id: str
    author_username: str
    content: str
    media_url: Optional[str]
    likes: int
    liked_by_me: bool
    created_at: datetime


class SendCommentRequest(BaseModel):
    post_id: str
    content: str = Field(min_length=1, max_length=1024)


class EditCommentRequest(BaseModel):
    comment_id: str
    content: str = Field(min_length=1, max_length=1024)


class CommentResponse(BaseModel):
    comment_id: str
    post_id: str
    author_username: str
    content: str
    created_at: datetime
    edited: bool = False
