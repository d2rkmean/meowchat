import flet as ft
import asyncio
from api import MeowChatAPI, APIError
from screens.login import build_login_view
from screens.feed import build_feed_content
from screens.chats import build_chats_content
from screens.chat import build_chat_view
from screens.profile import build_profile_content
from screens.comments import build_comments_view

API_URL = "http://77.221.138.185:8000"

BG = "#0d0d0d"
CARD = "#161616"
ACCENT = "#c8f065"
TEXT = "#f0f0f0"
BORDER = "#222222"


async def main(page: ft.Page):
    page.title = "MeowChat"
    page.fonts = {
        "Google Sans": "assets/font.ttf"
    }
    page.bgcolor = BG
    page.theme = ft.Theme(font_family="Google Sans")
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    api = MeowChatAPI(API_URL)

    
    token = await page.shared_preferences.get("token")
    if token:
        api.token = token
        api.username = await page.shared_preferences.get("username")
        api.name = await page.shared_preferences.get("name")
        api.private_key = await page.shared_preferences.get("private_key")
        api.public_key = await page.shared_preferences.get("public_key")
        try:
            me = await api.get_me()
        except APIError as ex:
            if ex.status_code == 401:
                api.token = None 
        api.start_ws()

    
    async def logout():
        await page.shared_preferences.remove("token")
        await page.shared_preferences.remove("username")
        await page.shared_preferences.remove("name")
        await page.shared_preferences.remove("private_key")
        await page.shared_preferences.remove("encrypted_private_key")
        api.token = None
        api.username = None
        api.name = None
        api.private_key = None
        if api._ws_task:
            api._ws_task.cancel()
            api._ws_task = None
        await page.push_route("/login")

    
    content_area = ft.Container(expand=True)
    current_tab = [0]

    def switch_tab(index: int):
        current_tab[0] = index
        if index == 0:
            content_area.content = build_feed_content(page, api)
        elif index == 1:
            content_area.content = build_chats_content(page, api)
        elif index == 2:
            content_area.content = build_profile_content(page, api, api.username, on_logout=logout)
        page.update()

    nav_bar = ft.NavigationBar(
        selected_index=0,
        bgcolor=CARD,
        indicator_color="#1e2e0d",
        shadow_color=BORDER,
        destinations=[
            ft.NavigationBarDestination(
                icon=ft.Icons.HOME_OUTLINED,
                selected_icon=ft.Icons.HOME,
                label="Лента",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.CHAT_BUBBLE_OUTLINE,
                selected_icon=ft.Icons.CHAT_BUBBLE,
                label="Чаты",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.PERSON_OUTLINE,
                selected_icon=ft.Icons.PERSON,
                label="Профиль",
            ),
        ],
        on_change=lambda e: switch_tab(e.control.selected_index),
    )

    def build_shell() -> ft.View:
        switch_tab(current_tab[0])
        return ft.View(
            route="/",
            bgcolor=BG,
            padding=0,
            navigation_bar=nav_bar,
            controls=[
                ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[content_area],
                )
            ],
        )

    
    async def check_token():
        try:
            await api.get_me()
        except APIError as ex:
            if ex.status_code == 401:
                await logout()

    def route_change(e):
        page.views.clear()

        if not api.token or page.route == "/login":
            page.views.append(build_login_view(page, api))
            page.update()
            return

        page.views.append(build_shell())

        tr = ft.TemplateRoute(page.route)

        
        if tr.match("/post/:post_id/comments"):
            page.views.append(build_comments_view(page, api, tr.post_id))

        elif tr.match("/chat/:chat_id"):
            with_user = ""
            if "?with=" in page.route:
                with_user = page.route.split("?with=")[-1]
            chat_id = tr.chat_id.split("?")[0]  
            page.views.append(build_chat_view(page, api, chat_id, recipient_username=with_user))

        elif tr.match("/profile/:username"):
            if tr.username != api.username:
                page.views.append(
                    ft.View(
                        route=f"/profile/{tr.username}",
                        bgcolor=BG,
                        padding=0,
                        appbar=ft.AppBar(
                            leading=ft.IconButton(
                                ft.Icons.ARROW_BACK,
                                icon_color=TEXT,
                                on_click=lambda e: page.views.pop() or page.update(),
                            ),
                            title=ft.Text(f"@{tr.username}", color=TEXT, size=18, weight=ft.FontWeight.BOLD),
                            bgcolor=BG,
                            center_title=True,
                        ),
                        controls=[
                            ft.Column(
                                expand=True,
                                controls=[build_profile_content(page, api, tr.username)],
                            )
                        ],
                    )
                )

        page.update()

    async def view_pop(e):
        if e.view:
            page.views.remove(e.view)
            top = page.views[-1]
            await page.push_route(top.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop
    route_change(None)


ft.run(main)