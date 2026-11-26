import flet as ft
from nacl.public import PrivateKey
from nacl.secret import SecretBox
from nacl.pwhash import argon2id
from nacl.utils import random as nacl_random
import json
import asyncio
from api import MeowChatAPI, APIError

KEY_LEN = SecretBox.KEY_SIZE
SALT_LEN = argon2id.SALTBYTES


def generate_keys() -> tuple[str, str]:
    key = PrivateKey.generate()
    return key.encode().hex(), key.public_key.encode().hex()


def encrypt_private_key(private_key_hex: str, password: str) -> str:
    salt = nacl_random(SALT_LEN)
    box_key = argon2id.kdf(KEY_LEN, password.encode(), salt)
    box = SecretBox(box_key)
    encrypted = box.encrypt(bytes.fromhex(private_key_hex))
    return json.dumps({"salt": salt.hex(), "ciphertext": encrypted.hex()})


def decrypt_private_key(encrypted_json: str, password: str) -> str:
    data = json.loads(encrypted_json)
    salt = bytes.fromhex(data["salt"])
    ciphertext = bytes.fromhex(data["ciphertext"])
    box_key = argon2id.kdf(KEY_LEN, password.encode(), salt)
    box = SecretBox(box_key)
    return box.decrypt(ciphertext).hex()


def show_key_password_dialog(page: ft.Page, on_submit, on_cancel=None, register: bool = False):
    password_field = ft.TextField(
        label="Пароль для ключа шифрования",
        password=True,
        can_reveal_password=True,
        border_radius=12,
        autofocus=True,
    )
    error_text = ft.Text(value="", color=ft.Colors.RED_400, size=12, visible=False)

    def handle_submit(e):
        pwd = password_field.value.strip()
        if not pwd:
            error_text.value = "Введите пароль"
            error_text.visible = True
            page.update()
            return
        dlg.open = False
        dlg.update()
        on_submit(pwd)

    def handle_cancel(e):
        dlg.open = False
        dlg.update()
        if on_cancel:
            on_cancel()

    password_field.on_submit = handle_submit

    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text("Ключ шифрования"),
        content=ft.Column(
            tight=True,
            spacing=16,
            controls=[
                ft.Text(
                    "Введите пароль для расшифровки вашего приватного ключа. " + "Это требуется для защиты ваших переписок в будущем." if register else "",
                    size=13,
                    color=ft.Colors.WHITE70,
                ),
                password_field,
                error_text,
            ],
        ),
        actions=[
            ft.TextButton("Отмена", on_click=handle_cancel),
            ft.FilledButton(content="Расшифровать" if not register else "Зашифровать", on_click=handle_submit),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.add(dlg)
    dlg.open = True
    dlg.update()


def build_login_view(page: ft.Page, api: MeowChatAPI) -> ft.View:
    is_register = [False]

    username_field = ft.TextField(label="Имя пользователя", border_radius=12, autofocus=True)
    name_field = ft.TextField(label="Отображаемое имя", border_radius=12, visible=False)
    password_field = ft.TextField(label="Пароль", password=True, can_reveal_password=True, border_radius=12)
    error_text = ft.Text(value="", color=ft.Colors.RED_400, size=13, visible=False)
    submit_btn = ft.FilledButton(content="Войти", width=320, height=48)
    toggle_btn = ft.TextButton(content="Нет аккаунта? Зарегистрироваться")

    def show_error(msg: str):
        error_text.value = msg
        error_text.visible = True
        page.update()

    def toggle_mode(e):
        is_register[0] = not is_register[0]
        name_field.visible = is_register[0]
        submit_btn.content = "Зарегистрироваться" if is_register[0] else "Войти"
        toggle_btn.content = (
            "Уже есть аккаунт? Войти" if is_register[0]
            else "Нет аккаунта? Зарегистрироваться"
        )
        error_text.visible = False
        page.update()

    async def ask_key_password() -> str | None:
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        show_key_password_dialog(
            page,
            on_submit=lambda pwd: loop.call_soon_threadsafe(future.set_result, pwd),
            on_cancel=lambda: loop.call_soon_threadsafe(future.set_result, None),
            register=is_register[0]
        )
        return await future

    async def handle_submit(e):
        error_text.visible = False
        username = username_field.value.strip()
        password = password_field.value.strip()
        name = name_field.value.strip()

        if not username or not password:
            show_error("Заполните все поля")
            return
        if is_register[0] and not name:
            show_error("Введите отображаемое имя")
            return

        submit_btn.disabled = True
        page.update()

        try:
            if is_register[0]:
                private_key_hex, public_key_hex = generate_keys()

                key_password = await ask_key_password()
                if not key_password:
                    return

                encrypted_private_key = encrypt_private_key(private_key_hex, key_password)
                await api.register(username, name, password, encrypted_private_key, public_key_hex)
                await api.login(username, password)

                await page.shared_preferences.set("token", api.token)
                await page.shared_preferences.set("username", api.username)
                await page.shared_preferences.set("name", api.name)
                await page.shared_preferences.set("encrypted_private_key", encrypted_private_key)
                await page.shared_preferences.set("private_key", private_key_hex)
                api.private_key = private_key_hex

            else:
                await api.login(username, password)
                encrypted_private_key = await api.download_key()

                cached_key = await page.shared_preferences.get("private_key")
                cached_username = await page.shared_preferences.get("username")

                key_password = await ask_key_password()
                if not key_password:
                    raise Exception("EE2E key not decrypted")
                try:
                    api.private_key = decrypt_private_key(encrypted_private_key, key_password)
                except Exception:
                    show_error("Неверный пароль ключа шифрования")
                    return
                
                await api.get_me()

                await page.shared_preferences.set("token", api.token)
                await page.shared_preferences.set("username", api.username)
                await page.shared_preferences.set("name", api.name)
                await page.shared_preferences.set("encrypted_private_key", encrypted_private_key)
                await page.shared_preferences.set("private_key", api.private_key)
                await page.shared_preferences.set("public_key", api.public_key)

            api.start_ws()
            await page.push_route("/feed")

        except APIError as ex:
            errors = {
                "USERNAME_EXISTS": "Пользователь уже существует",
                "INVALID_CREDENTIALS": "Неверный логин или пароль",
                "TOKEN_EXPIRED": "Сессия истекла, войдите снова",
            }
            show_error(errors.get(ex.detail, f"Ошибка: {ex.detail}"))
        except Exception as ex:
            print(f"EXCEPTION: {type(ex).__name__}: {ex}")
            show_error(f"Ошибка соединения: {ex}")
        finally:
            submit_btn.disabled = False
            page.update()

    submit_btn.on_click = handle_submit
    toggle_btn.on_click = toggle_mode
    password_field.on_submit = handle_submit

    return ft.View(
        route="/login",
        bgcolor="#111111",
        vertical_alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Container(
                width=360,
                padding=32,
                border_radius=20,
                bgcolor="#1c1c1c",
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=16,
                    controls=[
                        ft.Text("MeowChat", size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ft.Text("Войдите или создайте аккаунт", size=14, color=ft.Colors.WHITE_54),
                        ft.Divider(color=ft.Colors.WHITE_12),
                        username_field,
                        name_field,
                        password_field,
                        error_text,
                        submit_btn,
                        toggle_btn,
                    ],
                ),
            )
        ],
    )