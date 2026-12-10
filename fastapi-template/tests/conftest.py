from collections.abc import Generator
from unittest.mock import MagicMock, create_autospec

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def mock_db() -> MagicMock:
    return create_autospec(Session, instance=True)
