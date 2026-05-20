.PHONY: install dev test lint format docker-up docker-down

install:
	pip install -r requirements.txt

dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v

lint:
	ruff check app tests
	mypy app

format:
	black app tests
	ruff check app tests --fix

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
