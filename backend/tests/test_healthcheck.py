from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_hello_world():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Hello World"


def test_healthcheck_responds_even_if_services_down():
    """L'API doit répondre 200 et décrire l'état des services, pas planter."""
    response = client.get("/api/v1/healthcheck")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert set(body["services"]) == {"mongodb", "milvus", "stockfish"}
