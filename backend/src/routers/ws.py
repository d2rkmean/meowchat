from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from src.models.database import User
from src.config import config
from loguru import logger
from typing import Optional
import jwt

router = APIRouter()


active_connections: dict[str, WebSocket] = {}


async def _authenticate_ws(token: str) -> Optional[User]:
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALG])
        username = payload.get("sub")
        if not username:
            return None
        return await User.find_one(User.username == username)
    except jwt.PyJWTError:
        return None


async def broadcast(event: dict, recipients: list[str]) -> None:
    for username in recipients:
        ws = active_connections.get(username)
        if ws:
            try:
                await ws.send_json(event)
            except Exception:
                active_connections.pop(username, None)


@router.websocket("/update")
async def ws_update(websocket: WebSocket, token: str = Query(...)):
    user = await _authenticate_ws(token)
    if not user:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    active_connections[user.username] = websocket
    logger.info(f"WS connected: {user.username}")

    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        active_connections.pop(user.username, None)
        logger.info(f"WS disconnected: {user.username}")