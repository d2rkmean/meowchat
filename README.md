# MeowChat 🐱

Мессенджер и социальная сеть с лентой постов, комментариями, реальным временем через WebSocket, встроенным SDK для ботов и AI-ассистентом на базе Gemini.

## Архитектура проекта

```text
meowchat/
├── backend/
│   ├── src/                    # FastAPI / REST + WebSocket API + MongoDB
│   ├── libs/
│   │   ├── meowchat-bot-api/   # Python SDK для создания ботов (meowchat_py)
│   │   └── meowchat-ai-bot/    # Встроенный AI-бот (Gemini 2.5 Flash)
│   ├── docs/return_codes.md    # Документация кодов ответов API
│   └── compose.yml             # Docker Compose (API + MongoDB + AI Bot)
└── frontend/
    └── src/                    # Кроссплатформенный клиент на Flet (Flutter + Python)
        ├── screens/            # Лента, чаты, профиль, комментарии, логин
        └── api.py              # HTTP + WebSocket клиент
```

## Быстрый старт (Backend)

1. Скопируйте `.env.example` и при необходимости заполните `GOOGLE_API_TOKEN` и `JWT_SECRET`:
   ```bash
   cd backend
   cp .env.example .env
   ```
2. Запустите через Docker Compose:
   ```bash
   docker compose up -d --build
   ```
   API будет доступен на `http://localhost:8000`.

## Запуск клиента (Frontend / Flet)

```bash
cd frontend
poetry install
poetry run flet run src/main.py
```

## Стек

* **Backend:** Python 3.11+, FastAPI, Motor / MongoDB, WebSockets, JWT, Docker
* **AI & Bots:** `meowchat_py` (собственный асинхронный Bot SDK), `google-genai` (`gemini-2.5-flash`)
* **Frontend:** Flet (Flutter), `httpx`, `websockets`
