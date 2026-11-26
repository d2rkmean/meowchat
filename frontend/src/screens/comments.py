import flet as ft
import asyncio
from api import MeowChatAPI, APIError

BG = "#0d0d0d"
CARD = "#161616"
ACCENT = "#c8f065"
TEXT = "#f0f0f0"
MUTED = "#666666"
BORDER = "#222222"


def build_comments_view(page: ft.Page, api: MeowChatAPI, post_id: str) -> ft.View:
    profile_cache = {}
    async def go_back(e):
        await page.pop_views_until("/")
            

    async def fetch_profile(username: str) -> dict:
        if username not in profile_cache:
            try:
                profile_cache[username] = await api.get_user(username)
            except Exception:
                profile_cache[username] = {}
        return profile_cache[username]
    
    comments_col = ft.Column(spacing=4)
    comment_field = ft.TextField(
        hint_text="Написать комментарий...",
        border_radius=24,
        filled=True,
        fill_color=CARD,
        border_color=BORDER,
        focused_border_color=ACCENT,
        color=TEXT,
        hint_style=ft.TextStyle(color=MUTED),
        min_lines=1,
        max_lines=3,
        multiline=True,
        expand=True,
    )

    def avatar_color(username: str) -> str:
        colors = ["#c8f065", "#65c8f0", "#f065c8", "#f0c865", "#65f0c8", "#c865f0"]
        return colors[hash(username) % len(colors)]

    def time_ago(dt_str: str) -> str:
        from datetime import datetime, timezone
        try:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            diff = datetime.now(timezone.utc) - dt
            s = int(diff.total_seconds())
            if s < 60: return "только что"
            if s < 3600: return f"{s // 60} мин"
            if s < 86400: return f"{s // 3600} ч"
            return f"{s // 86400} д"
        except Exception:
            return ""

    def build_comment_card(comment: dict) -> ft.Container:
        author = comment["author_username"]
        is_me = author == api.username
        comment_id = comment["comment_id"]
        author_avatar = ft.CircleAvatar(
            content=ft.Text(author[0].upper(), size=13, weight=ft.FontWeight.BOLD),
            bgcolor=avatar_color(author),
            color=BG,
            radius=16
        )

        async def load_avatar():
            profile = await fetch_profile(author)
            if profile.get("avatar"):
                author_avatar.content = ft.Image(
                    src=profile["avatar"],
                    fit=ft.BoxFit.COVER,
                    width=32,
                    height=32,
                    border_radius=16,
                )
                author_avatar.bgcolor = None
                page.update()

        asyncio.ensure_future(load_avatar())

        async def edit_comment_dialog(e):
            field = ft.TextField(
                value=comment.get("content", ""),
                border_radius=12,
                filled=True,
                fill_color="#1a1a1a",
                border_color=BORDER,
                focused_border_color=ACCENT,
                color=TEXT,
                multiline=True,
                autofocus=True,
            )

            async def save(e):
                try:
                    await api.edit_comment(comment_id, field.value.strip())
                    page.pop_dialog()
                    await load_comments()
                except APIError as ex:
                    page.show_dialog(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Редактировать", color=TEXT),
                bgcolor=CARD,
                content=field,
                actions=[
                    ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton(content="Сохранить", on_click=save),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.show_dialog(dlg)

        actions = []
        if is_me:
            actions.append(
                ft.IconButton(
                    icon=ft.Icons.EDIT_OUTLINED,
                    icon_size=16,
                    icon_color=MUTED,
                    on_click=edit_comment_dialog,
                    tooltip="Редактировать",
                )
            )

        return ft.Container(
            bgcolor=CARD,
            border_radius=14,
            padding=ft.Padding(left=14, right=10, top=10, bottom=10),
            margin=ft.Margin(left=12, right=12, top=0, bottom=2),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.START,
                controls=[
                    ft.GestureDetector(
                        on_tap=lambda e: asyncio.ensure_future(page.push_route(f"/profile/{author}")),
                        content=author_avatar
                    ),
                    ft.Container(width=10),
                    ft.Column(
                        expand=True,
                        spacing=3,
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Text(f"@{author}", size=13, weight=ft.FontWeight.W_600, color=TEXT),
                                    ft.Container(expand=True),
                                    ft.Text(time_ago(comment.get("created_at", "")), size=11, color=MUTED),
                                    *actions,
                                ],
                            ),
                            ft.Markdown(comment.get("content", ""), selectable=True),
                            *(
                                [ft.Text("изменено", size=10, color=MUTED, italic=True)]
                                if comment.get("edited") else []
                            ),
                        ],
                    ),
                ],
            ),
        )

    async def load_comments():
        comments_col.controls.clear()
        try:
            comments = await api.get_comments(post_id)
            if not comments:
                comments_col.controls.append(
                    ft.Container(
                        content=ft.Text(
                            "Комментариев пока нет. Будь первым! 💬",
                            color=MUTED,
                            size=14,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        alignment=ft.Alignment.CENTER,
                        padding=40,
                    )
                )
            else:
                for c in comments:
                    comments_col.controls.append(build_comment_card(c))
        except APIError as ex:
            comments_col.controls.append(
                ft.Text(f"Ошибка: {ex.detail}", color=ft.Colors.RED_400)
            )
        page.update()

    async def send_comment(e):
        content = comment_field.value.strip()
        if not content:
            return
        comment_field.disabled = True
        page.update()
        try:
            comment = await api.send_comment(post_id, content)
            comment_field.value = ""
            
            if comments_col.controls:
                first = comments_col.controls[0]
                if isinstance(first, ft.Container) and not isinstance(first.content, ft.Row):
                    comments_col.controls.clear()
            comments_col.controls.append(build_comment_card(comment))
        except APIError as ex:
            page.show_dialog(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))
        finally:
            comment_field.disabled = False
            page.update()

    comment_field.on_submit = send_comment
    asyncio.ensure_future(load_comments())

    return ft.View(
        route=f"/post/{post_id}/comments",
        bgcolor=BG,
        appbar=ft.AppBar(
            leading=ft.IconButton(
                ft.Icons.ARROW_BACK,
                icon_color=TEXT,
                on_click=go_back,
            ),
            title=ft.Text("Комментарии", size=18, weight=ft.FontWeight.BOLD, color=TEXT),
            bgcolor=BG,
            center_title=True,
        ),
        controls=[
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    ft.ListView(
                        controls=[comments_col],
                        expand=True,
                        spacing=0,
                        padding=ft.Padding(top=8, bottom=8, left=0, right=0),
                    ),
                    ft.Divider(color=BORDER, height=1),
                    ft.Container(
                        bgcolor=BG,
                        padding=ft.Padding(left=12, right=12, top=10, bottom=12),
                        content=ft.Row(
                            controls=[
                                comment_field,
                                ft.IconButton(
                                    icon=ft.Icons.SEND_ROUNDED,
                                    icon_color=ACCENT,
                                    on_click=send_comment,
                                    tooltip="Отправить",
                                ),
                            ],
                            spacing=8,
                        ),
                    ),
                ],
            )
        ],
    )