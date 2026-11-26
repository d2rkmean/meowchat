from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
from beanie import PydanticObjectId
from src.models.api import (
    CreateChatRequest,
    CreateChatResponse,
    SendMessageRequest,
    EditMessageRequest,
    MessageResponse,
    ChatHistoryResponse,
    EncryptionKeyResponse,
)
from src.models.database import User, Chat, Message
from src.utils.auth import get_current_user
from fastapi import Query
from loguru import logger
from .ws import broadcast
import aiofiles
import uuid
import os

router = APIRouter(prefix="/chat")

MEDIA_DIR = "media/chat"
os.makedirs(MEDIA_DIR, exist_ok=True)


def _serialize_message(msg: Message) -> MessageResponse:
    return MessageResponse(
        message_id=str(msg.id),
        chat_id=str(msg.chat_id),
        sender_username=msg.sender_username,
        content=msg.content,
        created_at=msg.created_at,
        edited=msg.edited,
    )


async def _get_chat_or_404(chat_id: str, username: str) -> Chat:
    try:
        oid = PydanticObjectId(chat_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "INVALID_CHAT_ID")
    chat = await Chat.get(oid)
    if not chat:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "CHAT_NOT_FOUND")
    if username not in chat.participants:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "NOT_A_PARTICIPANT")
    return chat


@router.get("/get_encryption_key", response_model=EncryptionKeyResponse)
async def get_encryption_key(
    username: str,
    current_user: User = Depends(get_current_user),
) -> EncryptionKeyResponse:
    user = await User.find_one(User.username == username)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND")
    return EncryptionKeyResponse(public_key=user.public_key)


@router.post(
    "/create_chat",
    response_model=CreateChatResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_chat(
    data: CreateChatRequest,
    current_user: User = Depends(get_current_user),
) -> CreateChatResponse:
    if data.recipient_username == current_user.username:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "CANNOT_CHAT_WITH_YOURSELF")

    recipient = await User.find_one(User.username == data.recipient_username)
    if not recipient:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND")

    participants = sorted([current_user.username, data.recipient_username])
    existing = await Chat.find_one(Chat.participants == participants)
    if existing:
        return CreateChatResponse(chat_id=str(existing.id))

    chat = Chat(participants=participants)
    await chat.insert()
    logger.info(f"Chat created between {participants[0]} and {participants[1]}")
    return CreateChatResponse(chat_id=str(chat.id))


@router.get("/get_history", response_model=ChatHistoryResponse)
async def get_history(
    chat_id: str,
    current_user: User = Depends(get_current_user),
) -> ChatHistoryResponse:
    chat = await _get_chat_or_404(chat_id, current_user.username)
    messages = (
        await Message.find(Message.chat_id == chat.id).sort("+created_at").to_list()
    )
    return ChatHistoryResponse(
        chat_id=chat_id,
        messages=[_serialize_message(m) for m in messages],
    )


@router.post("/send_message")
async def send_message(
    data: SendMessageRequest,
    type: str = Query(default="message", pattern="^(message|typing)$"),
    current_user: User = Depends(get_current_user),
):
    chat = await _get_chat_or_404(data.chat_id, current_user.username)
    
    if type == "typing":
        recipient = [u for u in chat.participants if u != current_user.username]
        await broadcast(
            {"type": "typing", "username": current_user.username, "chat_id": data.chat_id},
            recipients=recipient,
        )
        return {"success": True}
    
    msg = Message(
        chat_id=chat.id,
        sender_username=current_user.username,
        content=data.content,
    )
    await msg.insert()
    
    recipient = [u for u in chat.participants if u != current_user.username]
    await broadcast(
        {"type": "new_message", "message": _serialize_message(msg).model_dump(mode="json")},
        recipients=recipient,
    )
    
    return _serialize_message(msg)



@router.post("/upload_media", status_code=status.HTTP_201_CREATED)
async def upload_media(
    chat_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> dict:
    await _get_chat_or_404(chat_id, current_user.username)
    ext = os.path.splitext(file.filename or "")[-1]
    filename = f"{uuid.uuid4()}{ext}"
    filepath = os.path.join(MEDIA_DIR, filename)
    async with aiofiles.open(filepath, "wb") as f:
        await f.write(await file.read())
    url = f"/static/chat/{filename}"
    logger.info(f"User {current_user.username} uploaded media to chat {chat_id}: {url}")
    return {"url": url}


@router.get("/download_media")
async def download_media(
    filename: str,
    current_user: User = Depends(get_current_user),
):
    from fastapi.responses import FileResponse

    filepath = os.path.join(MEDIA_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "FILE_NOT_FOUND")
    return FileResponse(filepath)


@router.delete("/delete_chat", status_code=status.HTTP_200_OK)
async def delete_chat(
    chat_id: str,
    current_user: User = Depends(get_current_user),
) -> dict:
    chat = await _get_chat_or_404(chat_id, current_user.username)
    await Message.find(Message.chat_id == chat.id).delete()
    await chat.delete()
    logger.info(f"User {current_user.username} deleted chat {chat_id}")
    return {"success": True}


@router.patch("/edit_message", response_model=MessageResponse)
async def edit_message(
    data: EditMessageRequest,
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    try:
        oid = PydanticObjectId(data.message_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "INVALID_MESSAGE_ID")

    msg = await Message.get(oid)
    if not msg:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "MESSAGE_NOT_FOUND")
    if msg.sender_username != current_user.username:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "NOT_YOUR_MESSAGE")

    msg.content = data.content
    msg.edited = True
    await msg.save()
    return _serialize_message(msg)

@router.get("/list")
async def list_chats(current_user: User = Depends(get_current_user)) -> list[dict]:
    chats = await Chat.find(Chat.participants == current_user.username).to_list()
    return [{"chat_id": str(c.id), "participants": c.participants} for c in chats]