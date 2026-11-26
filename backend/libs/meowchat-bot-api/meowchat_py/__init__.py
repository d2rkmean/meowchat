"""
MeowChat Bot API
----------------
Minimal bot framework for MeowChat with persistent NaCl keys.

Usage:
    from bot_api import Bot

    bot = Bot(
        api_url="http://localhost:8000",
        username="aibot",
        password="supersecret",
    )

    @bot.on_message
    async def handle(message: dict):
        await bot.send_message(message["chat_id"], "Hello!")

    bot.run()
"""

import asyncio
import httpx
import websockets
import json
import os
from loguru import logger
from typing import Callable, Awaitable
from nacl.public import PrivateKey, PublicKey, Box


KEYS_FILE = "bot_keys.json"


def load_or_generate_keys() -> tuple[str, str]:
    """Загружаем ключи из файла или генерируем новые."""
    if os.path.exists(KEYS_FILE):
        with open(KEYS_FILE, "r") as f:
            data = json.load(f)
            logger.info("Loaded existing NaCl keys")
            return data["private_key"], data["public_key"]
    
    key = PrivateKey.generate()
    private_key = key.encode().hex()
    public_key = key.public_key.encode().hex()
    
    with open(KEYS_FILE, "w") as f:
        json.dump({"private_key": private_key, "public_key": public_key}, f)
    
    logger.info("Generated new NaCl keys")
    return private_key, public_key


def decrypt_message(encrypted_hex: str, my_private_key_hex: str, their_public_key_hex: str) -> str:
    """Расшифровываем сообщение. Если не получается — возвращаем как есть."""
    try:
        private_key = PrivateKey(bytes.fromhex(my_private_key_hex))
        public_key = PublicKey(bytes.fromhex(their_public_key_hex))
        box = Box(private_key, public_key)
        return box.decrypt(bytes.fromhex(encrypted_hex)).decode("utf-8")
    except Exception:
        
        try:
            return bytes.fromhex(encrypted_hex).decode("utf-8")
        except Exception:
            return encrypted_hex


def encrypt_message(text: str, my_private_key_hex: str, their_public_key_hex: str) -> str:
    """Шифруем сообщение."""
    try:
        private_key = PrivateKey(bytes.fromhex(my_private_key_hex))
        public_key = PublicKey(bytes.fromhex(their_public_key_hex))
        box = Box(private_key, public_key)
        return box.encrypt(text.encode()).hex()
    except Exception:
        return text


class Bot:
    def __init__(self, api_url: str, username: str, password: str, name: str = "AI Bot") -> None:
        self.api_url = api_url.rstrip("/")
        self.username = username
        self.password = password
        self.name = name
        self._token: str | None = None
        self._message_handler: Callable[[dict], Awaitable[None]] | None = None
        
        self._private_key, self._public_key = load_or_generate_keys()
        
        self._pubkey_cache: dict[str, str] = {}

    

    def on_message(self, func: Callable[[dict], Awaitable[None]]):
        """Декоратор. Вызывается при каждом входящем сообщении с расшифрованным текстом."""
        self._message_handler = func
        return func

    

    async def _register(self) -> None:
        """Регистрируем бота если не существует."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.api_url}/auth/register",
                json={
                    "username": self.username,
                    "name": self.name,
                    "password": self.password,
                    "private_key": self._private_key,
                    "public_key": self._public_key,
                },
            )
            if resp.status_code == 201:
                logger.info(f"Bot @{self.username} registered")
            elif resp.status_code == 400:
                logger.info(f"Bot @{self.username} already exists")
            else:
                resp.raise_for_status()

    async def _login(self) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.api_url}/auth/login",
                json={"username": self.username, "password": self.password},
            )
            resp.raise_for_status()
            self._token = resp.json()["token"]
            logger.info(f"Bot logged in as @{self.username}")

    

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._token}"}

    async def _get_public_key(self, username: str) -> str | None:
        """Получаем публичный ключ пользователя (с кэшем)."""
        if username in self._pubkey_cache:
            return self._pubkey_cache[username]
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"{self.api_url}/chat/get_encryption_key",
                    params={"username": username},
                    headers=self._headers(),
                )
                if resp.status_code == 200:
                    pub_key = resp.json()["public_key"]
                    self._pubkey_cache[username] = pub_key
                    return pub_key
        except Exception as e:
            logger.warning(f"Failed to get public key for {username}: {e}")
        return None

    

    async def send_message(self, chat_id: str, content: str, sender_username: str = "") -> dict:
        """Отправить сообщение. Шифрует если известен публичный ключ получателя."""
        encrypted_content = content

        if sender_username:
            pub_key = await self._get_public_key(sender_username)
            if pub_key:
                try:
                    encrypted_content = encrypt_message(content, self._private_key, pub_key)
                except Exception:
                    encrypted_content = content

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.api_url}/chat/send_message",
                json={"chat_id": chat_id, "content": encrypted_content},
                headers=self._headers(),
                timeout=10.0,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_profile(self, username: str) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.api_url}/profiles/get_user",
                params={"username": username},
                headers=self._headers(),
            )
            resp.raise_for_status()
            return resp.json()

    async def get_history(self, chat_id: str) -> list[dict]:
        """Получить историю чата с расшифрованными сообщениями."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.api_url}/chat/get_history",
                params={"chat_id": chat_id},
                headers=self._headers(),
            )
            resp.raise_for_status()
            messages = resp.json()["messages"]

        
        result = []
        for msg in messages:
            sender = msg.get("sender_username", "")
            if sender != self.username:
                pub_key = await self._get_public_key(sender)
                if pub_key:
                    msg["content"] = decrypt_message(msg["content"], self._private_key, pub_key)
            result.append(msg)

        return result

    

    async def _listen(self) -> None:
        ws_url = self.api_url.replace("http://", "ws://").replace("https://", "wss://")
        uri = f"{ws_url}/update?token={self._token}"

        while True:
            try:
                async with websockets.connect(uri) as ws:
                    logger.info("WebSocket connected, listening...")
                    asyncio.ensure_future(self._ping(ws))

                    async for raw in ws:
                        print(f"WS RAW: {raw}") 
                        try:
                            event = json.loads(raw)
                        except json.JSONDecodeError:
                            continue

                        if event.get("type") == "new_message":
                            message = event.get("message", {})
                            sender = message.get("sender_username", "")

                            if sender == self.username:
                                continue

                            
                            pub_key = await self._get_public_key(sender)
                            if pub_key:
                                message["content"] = decrypt_message(
                                    message["content"],
                                    self._private_key,
                                    pub_key,
                                )

                            if self._message_handler:
                                asyncio.ensure_future(self._message_handler(message))

            except (websockets.ConnectionClosed, OSError) as e:
                logger.warning(f"WS disconnected: {e}. Reconnecting in 3s...")
                await asyncio.sleep(3)

    async def _ping(self, ws) -> None:
        while True:
            await asyncio.sleep(30)
            try:
                await ws.send(json.dumps({"type": "ping"}))
            except Exception:
                break

    

    async def _start(self) -> None:
        await self._register()
        await self._login()
        await self._listen()

    def run(self) -> None:
        asyncio.run(self._start())