.PHONY: help install dev test lint format backend frontend docker-up docker-down clean

help:
	@echo "Available commands:"
	@echo "  make install     - Install all backend, ML, and frontend dependencies"
	@echo "  make dev         - Run backend and frontend development servers concurrently"
	@echo "  make backend     - Run FastAPI backend development server"
	@echo "  make frontend    - Run React frontend development server"
	@echo "  make test        - Run backend and ML test suites via pytest"
	@echo "  make lint        - Run Ruff and ESLint"
	@echo "  make format      - Run Black code formatting"
	@echo "  make docker-up   - Start full environment via Docker Compose"
	@echo "  make docker-down - Stop Docker Compose services"
	@echo "  make clean       - Remove cache, build artifacts, and temp files"

install:
	pip install -r backend/requirements.txt -r backend/requirements-dev.txt -r ml/requirements.txt
	cd frontend && npm install

dev:
	@echo "Starting development environment..."
	@echo "Run 'make backend' in one terminal and 'make frontend' in another."

backend:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && npm run dev

test:
	pytest tests backend/tests -v

lint:
	ruff check backend ml tests
	cd frontend && npm run lint

format:
	black backend ml tests
	ruff check --fix backend ml tests

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
	find . -type d -name "build" -exec rm -rf {} +
