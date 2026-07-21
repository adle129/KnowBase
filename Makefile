# Makefile — KnowBase 一键操作入口

.PHONY: dev prod test clean help

# ======== 环境管理 ========

dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build

dev-down:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml down

dev-logs:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f

dev-restart:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml restart backend celery-worker

# ======== 测试 ========

test:
	cd backend && python -m pytest tests/ -v

test-frontend:
	cd frontend && npx vitest run

# ======== 生产 ========

prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

prod-down:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml down

prod-logs:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f

# ======== 运维 ========

migrate:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml exec backend alembic upgrade head

health:
	@curl -s http://localhost:8000/api/v1/health | python -m json.tool

backup:
	bash scripts/backup.sh

clean:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml down -v
	rm -rf data/

help:
	@echo "Usage:"
	@echo "  make dev          Start development environment"
	@echo "  make dev-down     Stop development environment"
	@echo "  make dev-logs     Tail development logs"
	@echo "  make test         Run backend tests"
	@echo "  make test-frontend Run frontend tests"
	@echo "  make prod         Start production environment"
	@echo "  make migrate      Run database migrations"
	@echo "  make health       Check application health"
	@echo "  make backup       Backup data directory"
	@echo "  make clean        Remove all containers and data"
