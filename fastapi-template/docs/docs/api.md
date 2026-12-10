# API

## Health Check

```http
GET /health
```

Returns the application health status.

### Response

```json
{
  "status": "ok",
  "db_ok": true,
  "checked_at": "2026-07-28T14:00:00"
}
```

| Field      | Type     | Description                  |
|------------|----------|------------------------------|
| `status`   | string   | `ok` or `degraded`           |
| `db_ok`    | boolean  | Whether the DB is reachable  |
| `checked_at` | string | ISO 8601 timestamp           |

### Error Response Format

All errors follow this shape:

```json
{
  "detail": "Error description",
  "code": "ERROR_CODE"
}
```
