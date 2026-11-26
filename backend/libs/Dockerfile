FROM python:3.12-slim

WORKDIR /app

RUN pip install poetry --no-cache-dir

COPY meowchat-bot-api /deps/meowchat-bot-api

COPY meowchat-ai-bot/pyproject.toml ./
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --only main

COPY meowchat-ai-bot/ .

CMD ["python", "main.py"] 