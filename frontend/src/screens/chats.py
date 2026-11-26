import flet as ft
import asyncio
from api import MeowChatAPI, APIError

BG = "#0d0d0d"
CARD = "#161616"
ACCENT = "#c8f065"
TEXT = "#f0f0f0"
MUTED = "#666666"
BORDER = "#222222"


def build_chats_content(page: ft.Page, api: MeowChatAPI) -> ft.Column:
    chats_col = ft.Column(spacing=0, expand=True)
    search_field = ft.TextField(
        hint_text="Найти пользователя...",
        border_radius=14,
        filled=True,
        fill_color=CARD,
        border_color=BORDER,
        focused_border_color=ACCENT,
        color=TEXT,
        hint_style=ft.TextStyle(color=MUTED),
        prefix_icon=ft.Icons.SEARCH,
        expand=True,
    )

    def avatar_color(username: str) -> str:
        colors = ["#c8f065", "#65c8f0", "#f065c8", "#f0c865", "#65f0c8", "#c865f0"]
        return colors[hash(username) % len(colors)]

    async def open_chat(chat_id: str, recipient: str):
        await page.push_route(f"/chat/{chat_id}?with={recipient}")

    async def open_or_create_chat(username: str):
        try:
            chat_id = await api.create_chat(username)
            await page.push_route(f"/chat/{chat_id}?with={username}")
        except APIError as ex:
            page.show_dialog(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

    async def search_user(e):
        username = search_field.value.strip()
        if not username:
            return
        if username == api.username:
            page.show_dialog(ft.SnackBar(ft.Text("Нельзя писать самому себе")))
            return
        try:
            await api.get_user(username)
            await open_or_create_chat(username)
            search_field.value = ""
            page.update()
        except APIError:
            page.show_dialog(ft.SnackBar(ft.Text(f"@{username} не найден"), bgcolor=ft.Colors.RED_900))

    search_field.on_submit = search_user

    profile_cache = {}

    async def fetch_profile(username: str) -> dict:
        if username not in profile_cache:
            try:
                profile_cache[username] = await api.get_user(username)
            except Exception:
                profile_cache[username] = {}
        return profile_cache[username]

    
    def build_chat_tile(chat: dict, profile: dict = {}) -> ft.Container:
        participants = chat.get("participants", [])
        recipient = next((u for u in participants if u != api.username), participants[0] if participants else "?")
        chat_id = chat["chat_id"]

        if profile.get("avatar"):
            avatar = ft.CircleAvatar(
                content=ft.Image(src=profile["avatar"], fit=ft.BoxFit.COVER, width=44, height=44, border_radius=22),
                radius=22,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
            )
        else:
            avatar = ft.CircleAvatar(
                content=ft.Text(recipient[0].upper(), size=16, weight=ft.FontWeight.BOLD),
                bgcolor=avatar_color(recipient),
                color=BG,
                radius=22,
            )

        display_name = profile.get("name") or f"@{recipient}"

        async def delete_chat(e):
            async def confirm(e):
                page.pop_dialog()
                try:
                    await api.delete_chat(chat_id)
                    await load_chats()
                except APIError as ex:
                    page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Удалить чат?", color=TEXT),
                bgcolor=CARD,
                content=ft.Text(f"Чат с @{recipient} будет удалён.", color=MUTED),
                actions=[
                    ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton(
                        content="Удалить",
                        on_click=confirm,
                        style=ft.ButtonStyle(bgcolor=ft.Colors.RED_900),
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.show_dialog(dlg)

        return ft.Container(
            bgcolor=CARD,
            border_radius=14,
            margin=ft.Margin(left=12, right=12, top=0, bottom=2),
            padding=ft.Padding(left=14, right=14, top=12, bottom=12),
            content=ft.GestureDetector(
                on_tap=lambda e: asyncio.ensure_future(open_chat(chat_id, recipient)),
                mouse_cursor=ft.MouseCursor.CLICK,
                content=ft.Row(
                    spacing=12,
                    controls=[
                        avatar,
                        ft.Column(
                            expand=True,
                            spacing=2,
                            controls=[
                                ft.Text(display_name, size=15, weight=ft.FontWeight.W_600, color=TEXT),
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.Icon(ft.Icons.LOCK, size=10, color=ACCENT),
                                        ft.Text("E2EE", size=11, color=ACCENT),
                                    ],
                                ),
                            ],
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_color=ft.Colors.RED_400,
                            icon_size=18,
                            tooltip="Удалить чат",
                            on_click=delete_chat,
                        ),
                    ],
                ),
            ),
        )


    async def load_chats():
        chats_col.controls.clear()
        try:
            chats = await api.get_chats()
            if not chats:
                chats_col.controls.append(
                    ft.Container(
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE, size=48, color=MUTED),
                                ft.Text("Нет чатов. Найди пользователя!", color=MUTED, size=14, text_align=ft.TextAlign.CENTER),
                            ],
                        ),
                        alignment=ft.Alignment.CENTER,
                        padding=60,
                    )
                )
            else:
                for chat in chats:
                    participants = chat.get("participants", [])
                    recipient = next((u for u in participants if u != api.username), participants[0] if participants else "?")
                    profile = await fetch_profile(recipient)
                    chats_col.controls.append(build_chat_tile(chat, profile))
        except APIError as ex:
            chats_col.controls.append(
                ft.Text(f"Ошибка: {ex.detail}", color=ft.Colors.RED_400)
            )
        page.update()

    asyncio.ensure_future(load_chats())

    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            ft.AppBar(
                title=ft.Text("Сообщения", size=20, weight=ft.FontWeight.BOLD, color=TEXT),
                bgcolor=BG,
                center_title=True,
                automatically_imply_leading=False,
                actions=[
                    ft.IconButton(
                        ft.Icons.REFRESH,
                        icon_color=TEXT,
                        on_click=lambda e: asyncio.ensure_future(load_chats()),
                        tooltip="Обновить",
                    ),
                ],
            ),
            ft.Container(
                padding=ft.Padding(left=16, right=16, top=4, bottom=12),
                content=ft.Row(
                    controls=[
                        search_field,
                        ft.IconButton(
                            icon=ft.Icons.PERSON_ADD,
                            icon_color=ACCENT,
                            on_click=search_user,
                            tooltip="Открыть чат",
                        ),
                    ],
                    spacing=8,
                ),
            ),
            ft.Divider(color=BORDER, height=1),
            ft.ListView(
                controls=[chats_col],
                expand=True,
                padding=ft.Padding(top=8, bottom=16, left=0, right=0),
            ),
        ],
    )