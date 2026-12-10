.PHONY: run test migrate lint install

run:
	uvicorn main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest -v

migrate:
	alembic upgrade head

lint:
	ruff check .

install:
	py -m pip install -e ".[dev,docs]"
