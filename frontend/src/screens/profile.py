import flet as ft
import asyncio
from typing import Callable, Optional
from api import MeowChatAPI, APIError

BG = "#0d0d0d"
CARD = "#161616"
ACCENT = "#c8f065"
TEXT = "#f0f0f0"
MUTED = "#666666"
BORDER = "#222222"


def build_profile_content(
    page: ft.Page,
    api: MeowChatAPI,
    username: str,
    on_logout: Optional[Callable] = None,
) -> ft.Column:
    is_me = username == api.username
    profile = [None]
    posts_col = ft.Column(spacing=2)

    banner_container = ft.Container(height=140, bgcolor="#1a1a1a")
    avatar_container = ft.Container(
        width=72, height=72,
        border_radius=36,
        bgcolor=CARD,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )
    name_text = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=TEXT)
    username_text = ft.Text("", size=14, color=MUTED)

    def avatar_color(uname: str) -> str:
        colors = ["#c8f065", "#65c8f0", "#f065c8", "#f0c865", "#65f0c8", "#c865f0"]
        return colors[hash(uname) % len(colors)]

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

    def build_post_card(post: dict) -> ft.Container:
        post_id = post["post_id"]
        liked = [post.get("liked_by_me", False)]
        likes_count = [post.get("likes", 0)]
        is_my_post = post.get("author_username") == api.username  

        like_icon = ft.IconButton(
            icon=ft.Icons.FAVORITE if liked[0] else ft.Icons.FAVORITE_BORDER,
            icon_color=ACCENT if liked[0] else MUTED,
            icon_size=20,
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

        async def delete_post(e):
            async def confirm_delete(e):
                page.pop_dialog()
                try:
                    await api.delete_post(post_id)
                    await load_profile()
                except APIError as ex:
                    page.open(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Удалить пост?", color=TEXT),
                bgcolor=CARD,
                content=ft.Text("Это действие нельзя отменить.", color=MUTED),
                actions=[
                    ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton(
                        content="Удалить",
                        on_click=confirm_delete,
                        style=ft.ButtonStyle(bgcolor=ft.Colors.RED_900),
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.show_dialog(dlg)

        controls = [
            ft.Markdown(post.get("content", ""), selectable=True),
        ]
        if post.get("media_url"):
            controls.append(
                ft.Container(
                    content=ft.Image(src=post["media_url"], fit=ft.BoxFit.COVER, border_radius=10),
                    border_radius=10,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    height=200,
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
                    ft.Text(time_ago(post.get("created_at", "")), size=11, color=MUTED),
                    *(
                        [ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_color=ft.Colors.RED_400,
                            icon_size=18,
                            tooltip="Удалить пост",
                            on_click=delete_post,
                        )]
                        if is_my_post else []
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
        )

        return ft.Container(
            bgcolor=CARD,
            border_radius=16,
            padding=ft.Padding(left=16, right=16, top=14, bottom=12),
            margin=ft.Margin(left=12, right=12, top=0, bottom=2),
            content=ft.Column(spacing=10, controls=controls),
        )
    def show_edit_dialog():
        name_field = ft.TextField(
            label="Отображаемое имя",
            value=profile[0].get("name", "") if profile[0] else "",
            border_radius=12, filled=True, fill_color="#1a1a1a",
            border_color=BORDER, focused_border_color=ACCENT,
            color=TEXT, autofocus=True,
        )

        selected_avatar = [None]  
        selected_banner = [None]

        avatar_preview = ft.Container(
            height=72, width=72,
            border_radius=36,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            bgcolor="#1a1a1a",
            content=ft.Icon(ft.Icons.PERSON, color=MUTED),
        )
        banner_preview = ft.Container(
            height=72, width=150,
            border_radius=12,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            bgcolor="#1a1a1a",
            content=ft.Icon(ft.Icons.IMAGE, color=MUTED),
        )

        async def clear_avatar(e):
            selected_avatar[0] = ("clear", None)
            avatar_preview.content = ft.Icon(ft.Icons.PERSON, color=MUTED)
            page.update()

        async def clear_banner(e):
            selected_banner[0] = ("clear", None)
            banner_preview.content = ft.Icon(ft.Icons.IMAGE, color=MUTED)
            page.update()

        
        if profile[0] and profile[0].get("avatar"):
            avatar_preview.content = ft.Image(
                src=profile[0]["avatar"], fit=ft.BoxFit.COVER, width=72, height=72
            )
        if profile[0] and profile[0].get("banner"):
            banner_preview.content = ft.Image(
                src=profile[0]["banner"], fit=ft.BoxFit.COVER, height=72, width=150
            )

        async def pick_avatar(e):
            import base64
            files = await ft.FilePicker().pick_files(
                allow_multiple=False,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jpg", "jpeg", "png", "webp"],
                with_data=True,
            )
            if not files:
                return
            f = files[0]
            selected_avatar[0] = (f.bytes, f.name)
            src = f"data:image/jpeg;base64,{base64.b64encode(f.bytes).decode()}"
            avatar_preview.content = ft.Image(src=src, fit=ft.BoxFit.COVER, width=72, height=72)
            page.update()

        async def pick_banner(e):
            import base64
            files = await ft.FilePicker().pick_files(
                allow_multiple=False,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jpg", "jpeg", "png", "webp"],
                with_data=True,
            )
            if not files:
                return
            f = files[0]
            selected_banner[0] = (f.bytes, f.name)
            src = f"data:image/jpeg;base64,{base64.b64encode(f.bytes).decode()}"
            banner_preview.content = ft.Image(src=src, fit=ft.BoxFit.COVER, height=80)
            page.update()

        async def save_profile(e):
            try:
                avatar_url = profile[0].get("avatar") if profile[0] else None
                banner_url = profile[0].get("banner") if profile[0] else None

                if selected_avatar[0]:
                    if selected_avatar[0][0] == "clear":
                        avatar_url = None
                    else:
                        b, name = selected_avatar[0]
                        avatar_url = await api.upload_post_media(b, filename=name)

                if selected_banner[0]:
                    if selected_banner[0][0] == "clear":
                        banner_url = None
                    else:
                        b, name = selected_banner[0]
                        banner_url = await api.upload_post_media(b, filename=name)

                await api.update_profile(
                    name=name_field.value.strip() or None,
                    avatar=avatar_url,
                    banner=banner_url,
                    clear_avatar=selected_avatar[0] == ("clear", None),
                    clear_banner=selected_banner[0] == ("clear", None),
                )
                page.pop_dialog()
                await load_profile()
            except APIError as ex:
                page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Редактировать профиль", color=TEXT),
            bgcolor=CARD,
            content=ft.Column(
                tight=True,
                spacing=12,
                width=320,
                controls=[
                    name_field,
                    ft.Text("Аватарка", size=13, color=MUTED),
                    ft.Row(
                        controls=[
                            avatar_preview,
                            ft.IconButton(
                                icon=ft.Icons.UPLOAD,
                                icon_color=ACCENT,
                                tooltip="Загрузить аватарку",
                                on_click=pick_avatar,
                            ),
                            ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_400, tooltip="Удалить", on_click=clear_avatar)
                        ],
                        spacing=12,
                    ),
                    ft.Text("Баннер", size=13, color=MUTED),
                    ft.Stack(
                        controls=[
                            banner_preview,
                            ft.Container(
                                content=ft.IconButton(
                                    icon=ft.Icons.UPLOAD,
                                    icon_color=ACCENT,
                                    on_click=pick_banner,
                                    style=ft.ButtonStyle(bgcolor=ft.Colors.BLACK54),
                                ),
                                right=4, top=4,
                            ),
                            ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_400, tooltip="Удалить", on_click=clear_banner)
                        ],

                    ),
                ],
            ),
            actions=[

                ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton(content="Сохранить", on_click=save_profile),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)


    def show_logout_dialog():
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Выйти из аккаунта?", color=TEXT),
            bgcolor=CARD,
            content=ft.Text("Вы уверены что хотите выйти?", color=MUTED),
            actions=[
                ft.TextButton("Отмена", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton(
                    content="Выйти",
                    on_click=lambda e: [page.pop_dialog(), asyncio.ensure_future(on_logout())],
                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_900),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)

    async def load_profile():
        try:
            p = await api.get_user(username)
            profile[0] = p
            print(p.get("banner"), p.get("avatar"))

            if p.get("banner"):
                banner_container.content = ft.Image(
                    src=p["banner"],
                    fit=ft.BoxFit.COVER,
                    width=float("inf"),
                    height=140,
                )
                banner_container.bgcolor = None
            else:
                banner_container.bgcolor = avatar_color(username)
                banner_container.content = None

            if p.get("avatar"):
                avatar_container.content = ft.Image(
                    src=p["avatar"],
                    fit=ft.BoxFit.FILL,
                    width=80,
                    height=80,
                )
                avatar_container.bgcolor = None
            else:
                avatar_container.content = ft.Text(
                    username[0].upper(),
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=BG,
                )
                avatar_container.bgcolor = avatar_color(username)
                avatar_container.alignment = ft.Alignment.CENTER

            name_text.value = p.get("name", username)
            username_text.value = f"@{username}"

            posts_col.controls.clear()
            posts = await api.get_feed(username=username)
            if not posts:
                posts_col.controls.append(
                    ft.Container(
                        content=ft.Text(
                            "Постов пока нет 🐱",
                            color=MUTED,
                            size=14,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        alignment=ft.Alignment.CENTER,
                        padding=40,
                    )
                )
            else:
                for post in posts:
                    posts_col.controls.append(build_post_card(post))

        except APIError as ex:
            posts_col.controls.append(
                ft.Text(f"Ошибка: {ex.detail}", color=ft.Colors.RED_400)
            )
        page.update()

    async def open_chat(e):
        try:
            chat_id = await api.create_chat(username)
            await page.push_route(f"/chat/{chat_id}")
        except APIError as ex:
            page.show_snack_bar(ft.SnackBar(ft.Text(f"Ошибка: {ex.detail}"), bgcolor=ft.Colors.RED_900))

    asyncio.ensure_future(load_profile())

    
    if is_me:
        action_buttons = ft.Row(
            spacing=8,
            controls=[
                ft.OutlinedButton(
                    content="Редактировать",
                    on_click=lambda e: show_edit_dialog(),
                    style=ft.ButtonStyle(
                        side=ft.BorderSide(1, ACCENT),
                        color=ACCENT,
                        shape=ft.RoundedRectangleBorder(radius=12),
                    ),
                ),
                *(
                    [ft.OutlinedButton(
                        content="Выйти",
                        on_click=lambda e: show_logout_dialog(),
                        style=ft.ButtonStyle(
                            side=ft.BorderSide(1, ft.Colors.RED_400),
                            color=ft.Colors.RED_400,
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                    )]
                    if on_logout else []
                ),
            ],
        )
    else:
        action_buttons = ft.FilledButton(
            content="Написать",
            on_click=open_chat,
            style=ft.ButtonStyle(
                bgcolor=ACCENT,
                color=BG,
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )

    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            ft.AppBar(
                title=ft.Text("Профиль", size=18, weight=ft.FontWeight.BOLD, color=TEXT),
                bgcolor=BG,
                center_title=True,
                automatically_imply_leading=False,
            ),
            ft.ListView(
                expand=True,
                controls=[
                    ft.Container(
                        content=banner_container,
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        height=140,
                    ),
                    ft.Container(
                        padding=ft.Padding(left=16, right=16, top=0, bottom=0),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Container(
                                    content=avatar_container,
                                    margin=ft.Margin(top=-36, left=0, right=0, bottom=0),
                                ),
                                ft.Container(
                                    content=action_buttons,
                                    margin=ft.Margin(top=8, left=0, right=0, bottom=0),
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        padding=ft.Padding(left=16, right=16, top=8, bottom=4),
                        content=ft.Column(
                            spacing=2,
                            controls=[
                                name_text,
                                username_text,
                                ft.Container(height=4),
                                ft.Container(
                                    content=ft.Row(
                                        controls=[
                                            ft.Icon(ft.Icons.LOCK, size=11, color=ACCENT),
                                            ft.Text("E2EE", size=11, color=ACCENT),
                                        ],
                                        spacing=3,
                                    ),
                                    bgcolor="#0d1a00",
                                    border_radius=8,
                                    padding=ft.Padding(left=8, right=8, top=3, bottom=3),
                                ),
                            ],
                        ),
                    ),
                    ft.Divider(color=BORDER, height=1),
                    ft.Container(
                        padding=ft.Padding(left=16, top=12, right=0, bottom=8),
                        content=ft.Text("Публикации", size=15, weight=ft.FontWeight.BOLD, color=TEXT),
                    ),
                    posts_col,
                    ft.Container(height=24),
                ],
            ),
        ],
    )