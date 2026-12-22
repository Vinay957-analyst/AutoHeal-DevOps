import logging
import os
import threading
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template

from monitoring import MonitoringService


def create_app():
    app = Flask(__name__)
    app.config["STARTED_AT"] = datetime.now(timezone.utc)

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    monitor = MonitoringService(app.config["STARTED_AT"])
    app.extensions["monitor"] = monitor

    @app.get("/")
    def dashboard():
        return render_template("dashboard.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}), 200

    @app.get("/api/status")
    def status():
        return jsonify(monitor.snapshot())

    @app.get("/api/services")
    def services():
        return jsonify(monitor.get_services())

    @app.get("/api/incidents")
    def incidents():
        return jsonify(monitor.get_incidents())

    @app.get("/api/uptime")
    def uptime():
        return jsonify(monitor.get_uptime())

    @app.post("/api/monitor/run")
    def run_monitor():
        monitor.run_once()
        return jsonify(monitor.snapshot())

    monitor.run_once()
    if os.getenv("AUTOHEAL_MONITOR_THREAD", "true").lower() == "true":
        thread = threading.Thread(target=monitor.run_forever, name="autoheal-monitor", daemon=True)
        thread.start()
        app.extensions["monitor_thread"] = thread

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
