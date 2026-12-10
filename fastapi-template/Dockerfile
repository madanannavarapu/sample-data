FROM python:3.11-slim AS base
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir -e ".[dev,docs]"

FROM base AS dev
CMD ["uvicorn", "main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS prod
COPY . .
RUN pip install --no-cache-dir -e "."
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
