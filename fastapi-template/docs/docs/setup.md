# Setup

## Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL 18 (optional, Docker handles it)

## Quick Start

```bash
# 1. Clone and enter the project
cd fastapi-template

# 2. Copy environment config
cp .env.example .env

# 3. Start services
docker compose up -d

# 4. Run migrations
docker compose exec app alembic upgrade head

# 5. Open http://localhost:8000/docs
```

## Without Docker

```bash
# 1. Install dependencies
pip install -e ".[dev,docs]"

# 2. Start PostgreSQL (must be running)
# 3. Run migrations
alembic upgrade head

# 4. Start the server
make run
```

## Commands

| Command         | Description          |
|-----------------|----------------------|
| `make run`      | Start dev server     |
| `make test`     | Run tests            |
| `make migrate`  | Apply migrations     |
| `make lint`     | Run ruff             |
