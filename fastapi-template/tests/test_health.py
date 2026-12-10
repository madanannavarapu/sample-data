from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from repositories.status_check import StatusCheckRepository
from services.health import HealthService


class TestHealthEndpoint:
    def test_health_returns_200(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "db_ok" in data


class TestHealthService:
    def test_check_returns_ok_when_db_reachable(self, mock_db: MagicMock) -> None:
        with patch.object(StatusCheckRepository, "create_check") as mock_create:
            mock_create.return_value.checked_at = None
            service = HealthService(mock_db)
            result = service.check()
            assert result.status == "ok"
            assert result.db_ok is True

    def test_check_returns_degraded_when_db_fails(self, mock_db: MagicMock) -> None:
        mock_db.execute.side_effect = Exception("DB down")
        with patch.object(StatusCheckRepository, "create_check") as mock_create:
            mock_create.return_value.checked_at = None
            service = HealthService(mock_db)
            result = service.check()
            assert result.status == "degraded"
            assert result.db_ok is False
