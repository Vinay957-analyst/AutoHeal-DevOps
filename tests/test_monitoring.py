import os
from datetime import datetime, timezone

from monitoring import MonitoringService


def test_monitor_initial_state(monkeypatch):
    monkeypatch.setenv("MONITORED_SERVICES", "api=http://example.test/health")
    monkeypatch.setenv("CONTAINER_MONITORING", "false")
    monitor = MonitoringService(datetime.now(timezone.utc))
    assert "api" in monitor.services
    assert monitor.snapshot()["service_count"] == 1


def test_http_check_success(monkeypatch):
    class Response:
        status_code = 200

    monkeypatch.setenv("CONTAINER_MONITORING", "false")
    monkeypatch.setattr("monitoring.requests.get", lambda *args, **kwargs: Response())
    monitor = MonitoringService(datetime.now(timezone.utc))
    monitor.run_once()
    assert all(service["status"] == "healthy" for service in monitor.services.values())


def test_http_check_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise __import__("requests").RequestException("offline")

    monkeypatch.setenv("CONTAINER_MONITORING", "false")
    monkeypatch.setattr("monitoring.requests.get", fail)
    monitor = MonitoringService(datetime.now(timezone.utc))
    monitor.run_once()
    assert all(service["status"] == "unhealthy" for service in monitor.services.values())
    assert monitor.get_incidents()
