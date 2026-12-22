import pytest
from fastapi.testclient import TestClient

from flashcards_api.main import create_app
from flashcards_api.settings import Settings


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(Settings(environment="ci")))


def test_health_endpoint_reports_healthy(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("page", ["docs", "redoc", "openapi.json"])
def test_api_documentation_is_served_only_under_api_prefix(client: TestClient, page: str) -> None:
    assert client.get(f"/api/{page}").status_code == 200
    assert client.get(f"/{page}").status_code == 404
