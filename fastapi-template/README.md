# FastAPI Template

Production-grade FastAPI template using clean architecture and open-source tools.

**Stack:** FastAPI · PostgreSQL · SQLAlchemy · Alembic · loguru · pytest · MkDocs · Docker

**Principle:** Simple first, scale when necessary.

## Quick Start

```bash
cp .env.example .env
docker compose up -d
docker compose exec app alembic upgrade head
# Open http://localhost:8000/docs
```

## Commands

| Command       | Description          |
|---------------|----------------------|
| `make run`    | Start dev server     |
| `make test`   | Run tests            |
| `make migrate`| Apply migrations     |
| `make lint`   | Run ruff             |

## Project Structure

```
api/           → routing only
core/          → config, logging, errors
models/        → SQLAlchemy models
schemas/       → Pydantic schemas
repositories/  → database access
services/      → business logic
tests/         → pytest tests
```

## License

MIT
