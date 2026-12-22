import logging
import os
import time
from datetime import datetime, timezone

import requests

log = logging.getLogger(__name__)


class MonitoringService:
    def __init__(self, started_at):
        self.started_at = started_at
        self.running = True
        self.services = {}
        self.incidents = []
        self.restart_attempts = {}
        self._configure_targets()

    def _configure_targets(self):
        raw = os.getenv(
            "MONITORED_SERVICES",
            "platform=http://127.0.0.1:5000/health",
        )
        for item in raw.split(","):
            if "=" not in item:
                continue
            name, url = item.strip().split("=", 1)
            self.services[name.strip()] = {
                "name": name.strip(),
                "url": url.strip(),
                "status": "unknown",
                "last_check": None,
                "response_time_ms": None,
                "message": "Not checked",
            }

    def run_forever(self):
        interval = int(os.getenv("MONITOR_INTERVAL_SECONDS", "15"))
        while self.running:
            time.sleep(interval)
            self.run_once()

    def run_once(self):
        for name, target in list(self.services.items()):
            self._check_http(name, target)
        self._check_containers()

    def _check_http(self, name, target):
        started = time.monotonic()
        try:
            response = requests.get(target["url"], timeout=3)
            elapsed = round((time.monotonic() - started) * 1000, 2)
            healthy = 200 <= response.status_code < 400
            target["status"] = "healthy" if healthy else "unhealthy"
            target["message"] = f"HTTP {response.status_code}"
            target["response_time_ms"] = elapsed
            if not healthy:
                self._record_incident(name, f"HTTP status {response.status_code}")
            else:
                self.restart_attempts[name] = 0
        except requests.RequestException as exc:
            target["status"] = "unhealthy"
            target["message"] = str(exc)
            target["response_time_ms"] = None
            self._record_incident(name, str(exc))
        target["last_check"] = datetime.now(timezone.utc).isoformat()

    def _check_containers(self):
        if os.getenv("CONTAINER_MONITORING", "true").lower() != "true":
            return
        try:
            import docker

            client = docker.from_env()
            containers = client.containers.list(all=True)
            for container in containers:
                name = container.name
                status = container.status
                record = self.services.setdefault(
                    f"docker:{name}",
                    {"name": f"docker:{name}", "url": "docker", "status": "unknown",
                     "last_check": None, "response_time_ms": None, "message": "Container"},
                )
                record["status"] = "healthy" if status == "running" else "unhealthy"
                record["message"] = f"Container status: {status}"
                record["last_check"] = datetime.now(timezone.utc).isoformat()
                if status != "running" and os.getenv("AUTOHEAL_ENABLED", "true").lower() == "true":
                    self._restart_container(container, name)
        except (ImportError, Exception) as exc:
            log.debug("Docker monitoring unavailable: %s", exc)

    def _restart_container(self, container, name):
        max_attempts = int(os.getenv("MAX_RESTART_ATTEMPTS", "3"))
        attempts = self.restart_attempts.get(f"docker:{name}", 0)
        if attempts >= max_attempts:
            self._record_incident(f"docker:{name}", "Maximum restart attempts reached")
            return
        try:
            container.restart()
            self.restart_attempts[f"docker:{name}"] = attempts + 1
            self._record_incident(f"docker:{name}", "Container restarted automatically", "recovered")
            log.warning("Restarted unhealthy container %s", name)
        except Exception as exc:
            self._record_incident(f"docker:{name}", f"Restart failed: {exc}")

    def _record_incident(self, service, message, kind="incident"):
        now = datetime.now(timezone.utc).isoformat()
        if kind == "incident":
            recent = [i for i in self.incidents if i["service"] == service and i["resolved"] is False]
            if recent:
                recent[-1]["last_seen"] = now
                recent[-1]["message"] = message
                return
        self.incidents.insert(
            0,
            {
                "id": f"{int(time.time() * 1000)}-{service}",
                "service": service,
                "status": kind,
                "message": message,
                "created_at": now,
                "last_seen": now,
                "resolved": kind == "recovered",
            },
        )

    def snapshot(self):
        unhealthy = sum(1 for service in self.services.values() if service["status"] == "unhealthy")
        now = datetime.now(timezone.utc)
        return {
            "healthy": unhealthy == 0,
            "service_count": len(self.services),
            "unhealthy_count": unhealthy,
            "uptime_seconds": int((now - self.started_at).total_seconds()),
            "timestamp": now.isoformat(),
        }

    def get_services(self):
        return list(self.services.values())

    def get_incidents(self):
        return self.incidents[:100]

    def get_uptime(self):
        now = datetime.now(timezone.utc)
        return {
            "started_at": self.started_at.isoformat(),
            "uptime_seconds": int((now - self.started_at).total_seconds()),
        }
