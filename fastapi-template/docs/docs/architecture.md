# Architecture

## Layers

```mermaid
graph TD
    Client --> API
    API --> Service
    Service --> Repository
    Repository --> DB[(PostgreSQL)]
    Service --> Background[background.py]
```

| Layer        | Responsibility                  |
|--------------|---------------------------------|
| `api/`       | Routing only, no logic          |
| `services/`  | Business logic                  |
| `repositories/` | Database access (all queries) |
| `models/`    | SQLAlchemy models               |
| `schemas/`   | Pydantic request/response models |
| `core/`      | Config, logging, error handling |
| `background.py` | FastAPI BackgroundTasks     |

## Rules

- **API never queries the database directly** — goes through Service → Repository.
- **Service never touches the database** — delegates all queries to Repository.
- **Repository owns all SQLAlchemy queries.**
