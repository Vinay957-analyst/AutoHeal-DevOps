import os

os.environ["AUTOHEAL_MONITOR_THREAD"] = "false"
os.environ["CONTAINER_MONITORING"] = "false"

from app import create_app


def test_health_endpoint():
    app = create_app()
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_dashboard():
    app = create_app()
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert b"AUTOHEAL" in response.data


def test_status_and_services():
    app = create_app()
    client = app.test_client()
    assert client.get("/api/status").status_code == 200
    assert isinstance(client.get("/api/services").get_json(), list)
    assert isinstance(client.get("/api/incidents").get_json(), list)


def test_uptime():
    app = create_app()
    payload = app.test_client().get("/api/uptime").get_json()
    assert payload["uptime_seconds"] >= 0
    assert "started_at" in payload
