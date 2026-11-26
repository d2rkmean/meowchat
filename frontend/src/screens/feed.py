import flet as ft
import asyncio
import httpx
from api import MeowChatAPI, APIError

BG = "#0d0d0d"
CARD = "#161616"
ACCENT = "#c8f065"
TEXT = "#f0f0f0"
MUTED = "#666666"
BORDER = "#222222"


def build_feed_content(page: ft.Page, api: MeowChatAPI) -> ft.Column:
    posts_col = ft.Column(spacing=2)
    loading = ft.Container(
        content=ft.ProgressRing(color=ACCENT, width=32, height=32),
        alignment=ft.Alignment.CENTER,
        padding=40,
    )
    new_post_field = ft.TextField(
        hint_text="Что у тебя нового?",
        border_radius=16,
        filled=True,
        fill_color=CARD,
        border_color=BORDER,
        focused_border_color=ACCENT,
        color=TEXT,
        hint_style=ft.TextStyle(color=MUTED),
        min_lines=1,
        max_lines=4,
        expand=True,
        multiline=True,
    )

    selected_file = [None]  
    preview_container = ft.Container(visible=False)

    

    profile_cache = {}

    async def fetch_profile(username: str) -> dict:
        if username not in profile_cache:
            try:
                profile_cache[username] = await api.get_user(username)
            except Exception:
                profile_cache[username] = {}
        return profile_cache[username]

    

    def avatar_text(username: str) -> str:
        return username[0].upper() if username else "?"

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

    

    def clear_file(e):
        selected_file[0] = None
        preview_container.visible = False
        preview_container.content = None
        page.update()

    async def pick_file(e):
        files = await ft.FilePicker().pick_files(
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["jpg", "jpeg", "png", "gif", "webp"],
            with_data=True,
        )
        if not files:
            return

        f = files[0]
        selected_file[0] = (f.bytes, f.name)

        import base64
        mime = "image/jpeg"
        if f.name.lower().endswith(".png"):
            mime = "image/png"
        elif f.name.lower().endswith(".gif"):
            mime = "image/gif"
        elif f.name.lower().endswith(".webp"):
            mime = "image/webp"

        src = f"data:{mime};base64,{base64.b64encode(f.bytes).decode()}"

        preview_container.visible = True
        preview_container.content = ft.Stack(
            controls=[
                ft.Container(
                    content=ft.Image(src=src, fit=ft.BoxFit.COVER, border_radius=10),
                    border_radius=10,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    height=160,
                ),
                ft.Container(
                    content=ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_color=TEXT,
                        icon_size=18,
                        on_click=clear_file,
                        style=ft.ButtonStyle(bgcolor=ft.Colors.BLACK54),
                    ),
                    right=4,
                    top=4,
                ),
            ],
        )
        page.update()

    

    def build_post_card(post: dict) -> ft.Container:
        post_id = post["post_id"]
        author = post["author_username"]
        liked = [post.get("liked_by_me", False)]
        likes_count = [post.get("likes", 0)]

        like_icon = ft.IconButton(
            icon=ft.Icons.FAVORITE if liked[0] else ft.Icons.FAVORITE_BORDER,
            icon_color=ACCENT if liked[0] else MUTED,
            icon_size=20,
            tooltip="Лайк",
        )
        likes_text = ft.Text(str(likes_count[0]), color=MUTED, size=13)

        async def toggle_like(e):
            try:
                result = await api.like_post(post_id)
                liked[0] = not liked[0]
                likes_count[0] = result["likes"]
                like_icon.icon = ft.Icons.FAVORITE if liked[0] else ft.Icons.FAVORITE_BORDER
                like_icon.icon_color = ACCENT if liked[0] else MUTED
                likes_text.value = str(likes_count[0])
                page.update()
            except APIError:
                pass

        like_icon.on_click = toggle_like

        async def open_comments(e):
            await page.push_route(f"/post/{post_id}/comments")

        async def open_profile(e):
            await page.push_route(f"/profile/{author}")

        author_avatar = ft.CircleAvatar(
            content=ft.Text(avatar_text(author), size=14, weight=ft.FontWeight.BOLD),
            bgcolor=avatar_color(author),
            color=BG,
            radius=18,
        )

        async def load_author_avatar():
            profile = await fetch_profile(author)
            if profile.get("avatar"):
                author_avatar.content = ft.Image(
                    border_radius=18,
                    src=profile["avatar"],
                    fit=ft.BoxFit.COVER,
                    width=36,
                    height=36,
                )
                author_avatar.bgcolor = None
                page.update()

        asyncio.ensure_future(load_author_avatar())

        controls = [
            ft.Row(
                controls=[
                    ft.GestureDetector(
                        on_tap=open_profile,
                        content=ft.Row(
                            spacing=10,
                            controls=[
                                author_avatar,
                                ft.Column(
                                    spacing=0,
                                    controls=[
                                        ft.Text(f"@{author}", size=14, weight=ft.FontWeight.W_600, color=TEXT),
                                        ft.Text(time_ago(post.get("created_at", "")), size=11, color=MUTED),
                                    ],
                                ),
                            ],
                        ),
                    ),
                ],
            ),
            ft.Markdown(
                post.get("content", ""),
                selectable=True,
                extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
                on_tap_link=lambda e: page.launch_url(e.data),
                code_theme=ft.MarkdownCodeTheme.ATOM_ONE_DARK,
            ),
        ]

        if post.get("media_url"):
            controls.append(
                ft.Container(
                    content=ft.Image(
                        src=post.get("media_url"),
                        fit=ft.BoxFit.COVER,
                        border_radius=10,
                    ),
                    border_radius=10,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    height=220,
                )
            )

        controls.append(
            ft.Row(
                controls=[
                    ft.Row(controls=[like_icon, likes_text], spacing=2),
                    ft.TextButton(
                        content=ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE, size=18, color=MUTED),
                                ft.Text("Комментарии", size=13, color=MUTED),
                            ],
                            spacing=4,
                        ),
                        on_click=open_comments,
                    ),
                ],
                spacing=8,
            )
        )

        return ft.Container(
            bgcolor=CARD,
            border_radius=16,
            padding=ft.Padding(left=16, right=16, top=14, bottom=12),
            margin=ft.Margin(left=12, right=12, top=0, bottom=2),
            content=ft.Column(spacing=10, controls=controls),
        )

    

    async def load_posts():
        posts_col.controls.clear()
        posts_col.controls.append(loading)
        page.update()
        try:
            posts = await api.get_feed()
            posts_col.controls.clear()
            if not posts:
                posts_col.controls.append(
                    ft.Container(
                        content=ft.Text("Пока нет постов. Будь первым! 🐱", color=MUTED, size=15),
                        alignment=ft.Alignment.CENTER,
                        padding=40,
                    )
                )
            else:
                for p in posts:
                    posts_col.controls.append(build_post_card(p))
        except APIError as ex:
            posts_col.controls.clear()
            posts_col.controls.append(
                ft.Text(f"Ошибка загрузки: {ex.detail}", color=ft.Colors.RED_400)
            )
        page.update()

    

    async def submit_post(e):
        content = new_post_field.value.strip()
        if not content and not selected_file[0]:
            return

        new_post_field.disabled = True
        page.update()

        try:
            media_url = None

            if selected_file[0]:
                try:
                    b, name = selected_file[0]
                    media_url = await api.upload_post_media(b, filename=name)
                except Exception as ex:
                    page.open(ft.SnackBar(ft.Text(f"Ошибка загрузки фото: {ex}"), bgcolor=ft.Colors.RED_900))
                    return

            await api.upload_post(content or " ", media_url=media_url)
            new_post_field.value = ""
            clear_file(None)
            await load_posts()

        except APIError as ex:
            page.open(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))
        finally:
            new_post_field.disabled = False
            page.update()

    

    my_avatar = ft.CircleAvatar(
        content=ft.Text(avatar_text(api.username or ""), size=14, weight=ft.FontWeight.BOLD),
        bgcolor=avatar_color(api.username or ""),
        color=BG,
        radius=18,
    )

    async def load_my_avatar():
        if not api.username:
            return
        profile = await fetch_profile(api.username)
        if profile.get("avatar"):
            my_avatar.content = ft.Image(
                src=profile["avatar"],
                border_radius=18,
                fit=ft.BoxFit.COVER,
                width=36,
                height=36,
            )
            my_avatar.bgcolor = None
            page.update()

    asyncio.ensure_future(load_my_avatar())

    

    def on_ws_event(event: dict):
        if event.get("type") == "new_post":
            asyncio.ensure_future(load_posts())

    api.on_event(on_ws_event)
    asyncio.ensure_future(load_posts())

    return ft.Column(
    expand=True,
    spacing=0,
    controls=[
        ft.AppBar(
            title=ft.Text("MeowChat 🐱", size=20, weight=ft.FontWeight.BOLD, color=TEXT),
            bgcolor=BG,
            center_title=True,
            automatically_imply_leading=False,
        ),
        ft.ListView(
            controls=[
                ft.Container(
                    bgcolor=CARD,
                    padding=ft.Padding(left=16, right=16, top=12, bottom=12),
                    margin=ft.Margin(left=12, right=12, top=4, bottom=4),
                    border_radius=16,
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Row(
                                controls=[my_avatar, new_post_field],
                                spacing=10,
                            ),
                            preview_container,
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.IMAGE_OUTLINED,
                                        icon_color=MUTED,
                                        tooltip="Прикрепить фото",
                                        on_click=pick_file,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.SEND_ROUNDED,
                                        icon_color=ACCENT,
                                        on_click=submit_post,
                                        tooltip="Опубликовать",
                                    ),
                                ],
                            ),
                        ],
                    ),
                ),
                ft.Divider(color=BORDER, height=15),
                posts_col,
                ft.Container(height=24),
            ],
            expand=True,
            spacing=0,
            padding=ft.Padding(top=4, bottom=16, left=0, right=0),
        ),
    ],
)