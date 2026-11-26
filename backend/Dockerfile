FROM python:3.11-slim

WORKDIR /app

RUN pip install poetry --no-cache-dir

COPY pyproject.toml poetry.lock* ./
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --only main

COPY . .

RUN mkdir -p data/logs media/chat

CMD ["uvicorn", "src.__main__:app", "--host", "0.0.0.0", "--port", "8000"]