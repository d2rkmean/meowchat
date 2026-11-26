import httpx
import asyncio
import json
import websockets
from typing import Optional, Callable


class APIError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"[{status_code}] {detail}")


class MeowChatAPI:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None
        self.username: Optional[str] = None
        self.name: Optional[str] = None
        self.private_key: Optional[str] = None 
        self.public_key: Optional[str] = None 
        self._ws = None
        self._ws_task = None
        self._ws_handlers: list[Callable] = []


    

    def _headers(self) -> dict:
        if not self.token:
            raise APIError(401, "Not authenticated")
        return {"Authorization": f"Bearer {self.token}"}

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.request(
                method,
                f"{self.base_url}{path}",
                timeout=10.0,
                **kwargs,
            )
            if resp.status_code >= 400:
                try:
                    detail = resp.json().get("detail", resp.text)
                except Exception:
                    detail = resp.text
                raise APIError(resp.status_code, detail)
            return resp.json()

    

    async def register(
        self,
        username: str,
        name: str,
        password: str,
        private_key: str,
        public_key: str,
    ) -> bool:
        await self._request("POST", "/auth/register", json={
            "username": username,
            "name": name,
            "password": password,
            "private_key": private_key,
            "public_key": public_key,
        })
        return True

    async def login(self, username: str, password: str) -> dict:
        data = await self._request("POST", "/auth/login", json={
            "username": username,
            "password": password,
        })
        self.token = data["token"]
        self.username = data["username"]
        self.name = data["name"]
        self.private_key = await self.download_key()
        me = await self.get_me()
        self.public_key = me.get("public_key")
        return data

    async def download_key(self) -> str:
        data = await self._request("GET", "/auth/download_key", headers=self._headers())
        return data["private_key"]

    

    async def get_me(self) -> dict:
        return await self._request("GET", "/profiles/get_me", headers=self._headers())

    async def get_user(self, username: str) -> dict:
        return await self._request(
            "GET", "/profiles/get_user",
            params={"username": username},
            headers=self._headers(),
        )

    async def update_profile(
        self,
        name: Optional[str] = None,
        avatar: Optional[str] = None,
        banner: Optional[str] = None,
        clear_avatar: bool = False,
        clear_banner: bool = False,
    ) -> bool:
        payload = {}
        if name is not None:
            payload["name"] = name
        if avatar is not None:
            payload["avatar"] = avatar
        elif clear_avatar:
            payload["avatar"] = None
        if banner is not None:
            payload["banner"] = banner
        elif clear_banner:
            payload["banner"] = None
        await self._request("PATCH", "/profiles/update_profile", json=payload, headers=self._headers())
        return True

    

    async def get_encryption_key(self, username: str) -> str:
        data = await self._request(
            "GET", "/chat/get_encryption_key",
            params={"username": username},
            headers=self._headers(),
        )
        return data["public_key"]

    async def create_chat(self, recipient_username: str) -> str:
        data = await self._request("POST", "/chat/create_chat", json={
            "recipient_username": recipient_username,
        }, headers=self._headers())
        return data["chat_id"]

    async def get_history(self, chat_id: str) -> list[dict]:
        data = await self._request(
            "GET", "/chat/get_history",
            params={"chat_id": chat_id},
            headers=self._headers(),
        )
        return data["messages"]

    async def send_message(self, chat_id: str, content: str) -> dict:
        return await self._request("POST", "/chat/send_message", json={
            "chat_id": chat_id,
            "content": content,
        }, headers=self._headers())

    async def send_typing(self, chat_id: str) -> None:
        await self._request(
            "POST", "/chat/send_message",
            params={"type": "typing"},
            json={"chat_id": chat_id, "content": ""},
            headers=self._headers(),
        )

    async def upload_media(self, chat_id: str, file_path: str) -> str:
        async with httpx.AsyncClient() as client:
            with open(file_path, "rb") as f:
                resp = await client.post(
                    f"{self.base_url}/chat/upload_media",
                    params={"chat_id": chat_id},
                    files={"file": f},
                    headers=self._headers(),
                    timeout=30.0,
                )
            if resp.status_code >= 400:
                raise APIError(resp.status_code, resp.text)
            return resp.json()["url"]

    async def download_media(self, filename: str, save_path: str) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.base_url}/chat/download_media",
                params={"filename": filename},
                headers=self._headers(),
                timeout=30.0,
            )
            if resp.status_code >= 400:
                raise APIError(resp.status_code, resp.text)
            with open(save_path, "wb") as f:
                f.write(resp.content)

    async def delete_chat(self, chat_id: str) -> bool:
        await self._request(
            "DELETE", "/chat/delete_chat",
            params={"chat_id": chat_id},
            headers=self._headers(),
        )
        return True

    async def edit_message(self, message_id: str, content: str) -> dict:
        return await self._request("PATCH", "/chat/edit_message", json={
            "message_id": message_id,
            "content": content,
        }, headers=self._headers())

    

    async def get_feed(
        self,
        skip: int = 0,
        limit: int = 10,
        username: Optional[str] = None,
    ) -> list[dict]:
        params = {"skip": skip, "limit": limit}
        if username:
            params["username"] = username
        return await self._request(
            "GET", "/posts/get_feed",
            params=params,
            headers=self._headers(),
        )

    async def upload_post(self, content: str, media_url: Optional[str] = None) -> dict:
        payload = {"content": content}
        if media_url:
            payload["media_url"] = media_url
        return await self._request("POST", "/posts/upload_post", json=payload, headers=self._headers())
    
    async def upload_post_media(self, file_data: bytes | str, filename: str = "image.jpg") -> str:
        async with httpx.AsyncClient() as client:
            if isinstance(file_data, bytes):
                files = {"file": (filename, file_data, "image/jpeg")}
            else:
                with open(file_data, "rb") as f:
                    files = {"file": (file_data.split("/")[-1], f.read(), "image/jpeg")}
            
            resp = await client.post(
                f"{self.base_url}/posts/upload_media",
                files=files,
                headers=self._headers(),
                timeout=30.0,
            )
            if resp.status_code >= 400:
                raise APIError(resp.status_code, resp.text)
            return resp.json()["url"]
    

    async def delete_post(self, post_id: str) -> bool:
        await self._request(
            "DELETE", "/posts/delete_post",
            params={"post_id": post_id},
            headers=self._headers(),
        )
        return True

    async def like_post(self, post_id: str) -> dict:
        return await self._request(
            "POST", "/posts/like",
            params={"post_id": post_id},
            headers=self._headers(),
        )

    async def send_comment(self, post_id: str, content: str) -> dict:
        return await self._request("POST", "/posts/send_comment", json={
            "post_id": post_id,
            "content": content,
        }, headers=self._headers())

    async def edit_comment(self, comment_id: str, content: str) -> dict:
        return await self._request("PATCH", "/posts/edit_comment", json={
            "comment_id": comment_id,
            "content": content,
        }, headers=self._headers())
    
    async def get_comments(self, post_id: str) -> list[dict]:
        return await self._request(
            "GET", "/posts/get_comments",
            params={"post_id": post_id},
            headers=self._headers(),
        )

    async def get_chats(self) -> list[dict]:
        return await self._request("GET", "/chat/list", headers=self._headers())
    

    

    def on_event(self, handler: Callable) -> None:
        self._ws_handlers.append(handler)

    async def connect_ws(self) -> None:
        if not self.token:
            return 

        ws_url = self.base_url.replace("http://", "ws://").replace("https://", "wss://")
        uri = f"{ws_url}/update?token={self.token}"

        while True:
            try:
                async with websockets.connect(uri) as ws:
                    self._ws = ws
                    ping_task = asyncio.ensure_future(self._ping(ws))
                    async for raw in ws:
                        try:
                            event = json.loads(raw)
                        except json.JSONDecodeError:
                            continue
                        for handler in self._ws_handlers:
                            try:
                                if asyncio.iscoroutinefunction(handler):
                                    await handler(event)
                                else:
                                    handler(event)
                            except Exception as e:
                                print(f"WS handler error: {e}")
                    ping_task.cancel()
            except (websockets.ConnectionClosed, OSError) as e:
                print(f"WS disconnected: {e}. Reconnecting in 3s...")
                self._ws = None
                await asyncio.sleep(3)

    def start_ws(self) -> None:
        self._ws_task = asyncio.ensure_future(self.connect_ws())

    async def _ping(self, ws) -> None:
        while True:
            await asyncio.sleep(30)
            try:
                await ws.send(json.dumps({"type": "ping"}))
            except Exception:
                break