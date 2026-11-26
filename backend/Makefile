
format:
	poetry run ruff check src/ --fix
	poetry run ruff format src/

run:
	uvicorn src.__main__:app --reload --host 0.0.0.0 --port 8000 --log-level error