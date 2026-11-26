import os
import asyncio
from meowchat_py import Bot
from google import genai
from google.genai import types
from google.genai import errors
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """Ты — MeowChat AI, дружелюбный ИИ-ассистент встроенный в мессенджер MeowChat.
Ты общаешься как обычный пользователь в личных сообщениях.
Отвечай кратко и по делу. Используй неформальный стиль.
Если не знаешь ответа — честно скажи об этом.
Не упоминай что ты языковая модель Gemini — ты просто MeowChat AI."""

ai_client = genai.Client(api_key=os.environ.get("GOOGLE_API_TOKEN"))

bot = Bot(
    api_url=os.environ.get("API_URL", "http://localhost:8000"),
    username="aibot",
    password=os.environ.get("BOT_PASSWORD", "supersecret"),
    name="MeowChat AI",
)


@bot.on_message
async def handle(message: dict):
    content = message.get("content", "").strip()
    chat_id = message.get("chat_id")
    sender = message.get("sender_username", "")

    if not content or not chat_id:
        return

    
    if content.lower() == "/start":
        await bot.send_message(
            chat_id,
            f"Мяу, @{sender}! 🐱 Я MeowChat AI — спрашивай что угодно, помогу чем смогу!",
            sender_username=sender,
        )
        return

    if content.lower() == "/help":
        await bot.send_message(
            chat_id,
            "Просто напиши мне любой вопрос и я отвечу 🐱\n/start — приветствие\n/help — помощь",
            sender_username=sender,
        )
        return

    
    try:
        history_messages = await bot.get_history(chat_id)
        contents = []

        for msg in history_messages[-20:]:
            msg_content = msg.get("content", "").strip()
            msg_sender = msg.get("sender_username", "")

            if not msg_content:
                continue
            if msg_content.startswith("/"):
                continue

            role = "model" if msg_sender == bot.username else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg_content)],
                )
            )

        
        if not contents or contents[-1].role != "user":
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=content)],
                )
            )

        if not contents:
            return

        response = ai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=1024,
                temperature=0.8,
            ),
        )

        ai_reply = response.text or "Не могу ответить на этот вопрос 🤔"

    except errors.APIError as e:
        ai_reply = "Ой, что-то пошло не так с ИИ. Попробуй позже! 🙏"
        print(f"Gemini APIError: {e}")
    except Exception as e:
        ai_reply = "Что-то пошло не так... 😿"
        print(f"Error: {type(e).__name__}: {e}")

    await bot.send_message(chat_id, ai_reply, sender_username=sender)


if __name__ == "__main__":
    if not os.environ.get("GOOGLE_API_TOKEN"):
        print("⚠️  GOOGLE_API_TOKEN не задан!")
    print("🐱 MeowChat AI Bot запускается...")
    bot.run()