import flet as ft
import asyncio
from nacl.public import PrivateKey, PublicKey, Box
from api import MeowChatAPI, APIError

BG = "#0d0d0d"
CARD = "#161616"
ACCENT = "#c8f065"
TEXT = "#f0f0f0"
MUTED = "#666666"
BORDER = "#222222"
BUBBLE_ME = "#1e2e0d"
BUBBLE_THEM = "#1a1a1a"


def encrypt_message(text: str, my_private_key_hex: str, their_public_key_hex: str) -> str:
    try:
        private_key = PrivateKey(bytes.fromhex(my_private_key_hex))
        public_key = PublicKey(bytes.fromhex(their_public_key_hex))
        box = Box(private_key, public_key)
        return box.encrypt(text.encode()).hex()
    except Exception:
        return text


def decrypt_message(encrypted_hex: str, my_private_key_hex: str, their_public_key_hex: str) -> str:
    try:
        private_key = PrivateKey(bytes.fromhex(my_private_key_hex))
        public_key = PublicKey(bytes.fromhex(their_public_key_hex))
        box = Box(private_key, public_key)
        return box.decrypt(bytes.fromhex(encrypted_hex)).decode()
    except Exception:
        return "🔒 [зашифровано]"


def avatar_color(username: str) -> str:
    colors = ["#c8f065", "#65c8f0", "#f065c8", "#f0c865", "#65f0c8", "#c865f0"]
    return colors[hash(username) % len(colors)]


def time_str(dt_str: str) -> str:
    from datetime import datetime
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.astimezone().strftime("%H:%M")
    except Exception:
        return ""


def build_chat_view(page: ft.Page, api: MeowChatAPI, chat_id: str, recipient_username: str = "") -> ft.View:
    def generate_safety_emoji(my_public_key_hex: str, their_public_key_hex: str) -> str:
        EMOJI_SET = [
            "🐱", "🐶", "🦊", "🐺", "🦁", "🐯", "🐻", "🐼",
            "🐨", "🐮", "🐷", "🐸", "🐙", "🦋", "🐢", "🦄",
            "🌙", "⭐", "🌈", "🔥", "💧", "🌊", "⚡", "🍀",
            "🎵", "🎸", "🎮", "🎯", "🚀", "🛸", "🌺", "🍉",
        ]
        a = int(my_public_key_hex, 16)
        b = int(their_public_key_hex, 16)
        product = a * b
        s = str(product)
        chunk_size = max(1, len(s) // 8)
        emojis = []
        for i in range(8):
            chunk = s[i * chunk_size: (i + 1) * chunk_size]
            idx = int(chunk) % len(EMOJI_SET)
            emojis.append(EMOJI_SET[idx])
        return " ".join(emojis)
    
    def show_verification(e):
        if not their_public_key[0] or not api.public_key:
            return
        emojis = generate_safety_emoji(api.public_key, their_public_key[0])
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Проверка безопасности 🔒", color=TEXT),
            bgcolor=CARD,
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        "Попросите собеседника показать его эмодзи. Они должны совпадать.",
                        color=MUTED,
                        size=13,
                    ),
                    ft.Container(
                        content=ft.Text(
                            emojis,
                            size=24,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        bgcolor="#0d1a00",
                        border_radius=12,
                        padding=16,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Text(
                        "Если эмодзи совпадают — соединение защищено и MITM отсутствует.",
                        color=MUTED,
                        size=12,
                        italic=True,
                    ),
                ],
            ),
            actions=[
                ft.FilledButton(content="Понятно", on_click=lambda e: page.pop_dialog()),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)

        
    their_public_key = [None]
    typing_timer = [None]

    messages_col = ft.Column(spacing=4)
    messages_list = ft.ListView(
        controls=[messages_col],
        expand=True,
        auto_scroll=True,
        padding=ft.Padding(top=8, bottom=8, left=0, right=0),
    )
    typing_indicator = ft.Container(
        content=ft.Text("печатает...", color=MUTED, size=12, italic=True),
        padding=ft.Padding(left=20, top=2, right=0, bottom=4),
        visible=False,
    )
    message_field = ft.TextField(
        hint_text="Сообщение...",
        border_radius=24,
        filled=True,
        fill_color=CARD,
        border_color="transparent",
        focused_border_color=ACCENT,
        color=TEXT,
        hint_style=ft.TextStyle(color=MUTED),
        min_lines=1,
        max_lines=4,  
        multiline=True,
        expand=True,
        content_padding=ft.Padding(left=16, right=16, top=10, bottom=10),
        shift_enter=True,
    )

    
    recipient_avatar = ft.CircleAvatar(
        content=ft.Text(
            recipient_username[0].upper() if recipient_username else "?",
            size=14,
            weight=ft.FontWeight.BOLD,
        ),
        bgcolor=avatar_color(recipient_username) if recipient_username else CARD,
        color=BG,
        radius=18,
    )
    recipient_name_text = ft.Text(
        recipient_username or "Чат",
        size=15,
        weight=ft.FontWeight.BOLD,
        color=TEXT,
    )

    def build_bubble(msg: dict) -> ft.Container:
        is_me = msg["sender_username"] == api.username
        raw = msg["content"]
        text = (
            decrypt_message(raw, api.private_key, their_public_key[0])
            if their_public_key[0] and api.private_key
            else raw
        )
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(expand=True) if is_me else ft.Container(width=0),
                    ft.Container(
                        bgcolor=BUBBLE_ME if is_me else BUBBLE_THEM,
                        width=280,
                        border_radius=ft.BorderRadius(
                            top_left=18, top_right=18,
                            bottom_left=4 if is_me else 18,
                            bottom_right=18 if is_me else 4,
                        ),
                        padding=ft.Padding(left=14, right=14, top=8, bottom=8),
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Text(text, color=TEXT, size=15, selectable=True, no_wrap=False),
                                ft.Row(
                                    controls=[
                                        ft.Text(time_str(msg.get("created_at", "")), size=10, color=MUTED),
                                        *(
                                            [ft.Text("✎", size=10, color=MUTED)]
                                            if msg.get("edited") else []
                                        ),
                                    ],
                                    spacing=4,
                                    alignment=ft.MainAxisAlignment.END,
                                ),
                            ],
                        ),
                    ),
                    ft.Container(width=0) if is_me else ft.Container(expand=True),
                ],
            ),
            padding=ft.Padding(left=8, right=8, top=2, bottom=2),
        )

    async def load_history():
        messages_col.controls.clear()
        try:
            uname = recipient_username
            if uname:
                try:
                    profile = await api.get_user(uname)
                    their_public_key[0] = profile.get("public_key")
                    recipient_name_text.value = profile.get("name") or uname

                    if profile.get("avatar"):
                        recipient_avatar.content = ft.Image(
                            src=profile["avatar"],
                            fit=ft.ImageFit.COVER,
                            width=36, height=36,
                            border_radius=18,
                        )
                        recipient_avatar.bgcolor = None
                    else:
                        recipient_avatar.content = ft.Text(
                            uname[0].upper(), size=14, weight=ft.FontWeight.BOLD
                        )
                        recipient_avatar.bgcolor = avatar_color(uname)
                    page.update()
                except Exception:
                    pass

            msgs = await api.get_history(chat_id)

            if not uname:
                for m in msgs:
                    if m["sender_username"] != api.username:
                        uname = m["sender_username"]
                        try:
                            profile = await api.get_user(uname)
                            their_public_key[0] = profile.get("public_key")
                            recipient_name_text.value = profile.get("name") or uname
                            recipient_avatar.content = ft.Text(
                                uname[0].upper(), size=14, weight=ft.FontWeight.BOLD
                            )
                            recipient_avatar.bgcolor = avatar_color(uname)
                            page.update()
                        except Exception:
                            pass
                        break

            if not msgs:
                messages_col.controls.append(
                    ft.Container(
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.LOCK_OUTLINE, color=ACCENT, size=32),
                            ],
                        ),
                        alignment=ft.Alignment.CENTER,
                        padding=60,
                    )
                )
            else:
                for m in msgs:
                    messages_col.controls.append(build_bubble(m))

        except APIError as ex:
            messages_col.controls.append(
                ft.Text(f"Ошибка: {ex.detail}", color=ft.Colors.RED_400)
            )
        page.update()

    async def send_message(e):
        print(f"private_key: {api.private_key[:10] if api.private_key else None}")
        print(f"their_public_key: {their_public_key[0][:10] if their_public_key[0] else None}")
        text = message_field.value.strip()
        if not text:
            return
        message_field.value = ""
        await message_field.focus()
        page.update()
        try:
            content = (
                encrypt_message(text, api.private_key, their_public_key[0])
                if their_public_key[0] and api.private_key
                else text
            )
            msg = await api.send_message(chat_id, content)
            msg["content"] = content
            messages_col.controls.append(build_bubble(msg))
            page.update()
        except APIError as ex:
            page.show_dialog(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

    async def on_typing_change(e):
        try:
            await api.send_typing(chat_id)
        except Exception:
            pass

    message_field.on_submit = send_message
    message_field.on_change = lambda e: asyncio.ensure_future(on_typing_change(e))

    def on_ws_event(event: dict):
        if event.get("type") == "new_message":
            msg = event.get("message", {})
            if msg.get("chat_id") == chat_id and msg.get("sender_username") != api.username:
                typing_indicator.visible = False
                messages_col.controls.append(build_bubble(msg))
                page.update()
        elif event.get("type") == "typing":
            if event.get("chat_id") == chat_id and event.get("username") != api.username:
                typing_indicator.visible = True
                page.update()
                if typing_timer[0]:
                    typing_timer[0].cancel()
                async def hide_typing():
                    await asyncio.sleep(3)
                    typing_indicator.visible = False
                    page.update()
                typing_timer[0] = asyncio.ensure_future(hide_typing())

    api.on_event(on_ws_event)
    asyncio.ensure_future(load_history())

    async def go_back(e: ft.Event):
        try:
            api._ws_handlers.remove(on_ws_event)
        except ValueError:
            pass
        
        await e.page.pop_views_until("/")

    async def open_recipient_profile(e):
        uname = recipient_username or ""
        if uname:
            await page.push_route(f"/profile/{uname}")

    return ft.View(
        route=f"",
        bgcolor=BG,
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, icon_color=TEXT, on_click=go_back),
            title=ft.Row(
                spacing=10,
                controls=[
                    ft.GestureDetector(
                        on_tap=open_recipient_profile,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        content=recipient_avatar,
                    ),
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.GestureDetector(
                                on_tap=open_recipient_profile,
                                mouse_cursor=ft.MouseCursor.CLICK,
                                content=recipient_name_text,
                            ),
                            ft.GestureDetector(
                                on_tap=show_verification,
                                mouse_cursor=ft.MouseCursor.CLICK,
                                content=ft.Row(
                                    spacing=3,
                                    controls=[
                                        ft.Icon(ft.Icons.LOCK, size=10, color=ACCENT),
                                        ft.Text("E2EE", size=10, color=ACCENT),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ],
            ),
            bgcolor=CARD,
            center_title=False,
        ),
        controls=[
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    messages_list,
                    typing_indicator,
                    ft.Divider(color=BORDER, height=1),
                    ft.Container(
                        bgcolor=BG,
                        padding=ft.Padding(left=8, right=8, top=8, bottom=12),
                        content=ft.Row(
                            spacing=6,
                            controls=[
                                message_field,
                                ft.Container(
                                    content=ft.IconButton(
                                        icon=ft.Icons.SEND_ROUNDED,
                                        icon_color=BG,
                                        icon_size=20,
                                        on_click=send_message,
                                    ),
                                    bgcolor=ACCENT,
                                    border_radius=24,
                                    width=44,
                                    height=44,
                                ),
                            ],
                        ),
                    ),
                ],
            )
        ],
    )