# AUTOHEAL — Self-Healing DevOps Monitoring & Deployment Platform

AUTOHEAL is a beginner-friendly but production-minded monitoring platform that shows service health, Docker container state, incidents, and uptime in a responsive operations dashboard.

Repository: https://github.com/Vinay957-analyst/AutoHeal-DevOps

## What it does

- Checks HTTP application targets and records response status and latency.
- Displays service health and application uptime in real time.
- Uses Docker's API to monitor containers (when Docker socket access is enabled).
- Attempts a limited automatic restart for unhealthy containers.
- Records incidents and recovery events.
- Runs automated tests and builds/publishes a container through GitHub Actions.

## Architecture

```text
Browser Dashboard
      |
      v
Flask REST API + HTML/CSS/JavaScript
      |
      v
MonitoringService
   |           |
   v           v
HTTP checks   Docker Engine API
   |
   v
In-memory incident and uptime state
```

The dashboard polls `/api/status`, `/api/services`, and `/api/incidents`. The monitoring thread checks targets periodically. Docker socket access is optional and should be restricted to trusted environments.

## Project structure

```text
app.py                 Flask application factory and routes
monitoring.py          HTTP/Docker monitoring and recovery
templates/             Dashboard HTML
static/                Dashboard CSS and JavaScript
tests/                 Pytest tests
Dockerfile             Production container image
docker-compose.yml     Local container deployment
.github/workflows/     Test and GHCR publication pipelines
```

## Requirements

- Python 3.13+
- pip
- Docker Desktop or Docker Engine (for container features)
- Git and GitHub CLI (for upload)

## Local setup

Windows PowerShell:

```powershell
cd C:\Users\DELL\Desktop\AutoHeal-Devops
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python app.py
```

Open http://localhost:5000.

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python app.py
```

Copy `.env.example` to `.env` if your process manager or shell supports loading it.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `MONITORED_SERVICES` | `platform=http://127.0.0.1:5000/health` | Comma-separated `name=url` HTTP targets |
| `MONITOR_INTERVAL_SECONDS` | `15` | Poll interval |
| `AUTOHEAL_ENABLED` | `true` | Enables container restart attempts |
| `CONTAINER_MONITORING` | `true` | Enables Docker monitoring |
| `MAX_RESTART_ATTEMPTS` | `3` | Restarts allowed per container name |
| `PORT` | `5000` | Flask listening port |

Example:

```text
MONITORED_SERVICES=platform=http://127.0.0.1:5000/health,api=https://example.com/health
MONITOR_INTERVAL_SECONDS=20
AUTOHEAL_ENABLED=true
```

## API

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Container/process liveness |
| `/` | GET | Operations dashboard |
| `/api/status` | GET | Overall state and uptime |
| `/api/services` | GET | Monitored target states |
| `/api/incidents` | GET | Recent incident/recovery log |
| `/api/uptime` | GET | Start time and uptime |
| `/api/monitor/run` | POST | Run one immediate check |

## Docker

Build and run:

```bash
docker build -t autoheal:local .
docker run --rm -p 5000:5000 autoheal:local
```

Docker Compose:

```bash
docker compose up --build
docker compose ps
docker compose logs -f autoheal
docker compose down
```

Compose mounts `/var/run/docker.sock`, giving the app Docker Engine access. In Docker Desktop this is a sensitive privilege: use only in trusted development environments and prefer a dedicated least-privileged monitoring agent in production.

## Tests

```bash
pytest
pytest --cov=. --cov-report=term-missing
```

Tests cover health and dashboard routes, API payloads, uptime, successful HTTP checks, and HTTP failure handling.

## CI/CD and GHCR

The test workflow runs on pushes and pull requests. The container workflow builds on pushes to `main`, tags, and pull requests. Images are pushed to GitHub Container Registry for non-PR events using `GITHUB_TOKEN`.

Pull an image after publication:

```bash
docker pull ghcr.io/vinay957-analyst/autoheal-devops:latest
docker run --rm -p 5000:5000 ghcr.io/vinay957-analyst/autoheal-devops:latest
```

The exact published tag may differ depending on branch/tag metadata.

## GitHub upload

This project is intended for:

```text
https://github.com/Vinay957-analyst/AutoHeal-DevOps.git
```

Before a push, authenticate:

```bash
gh auth login
gh auth status
git remote -v
```

Never commit `.env`, credentials, private keys, or Docker registry passwords. GitHub Actions uses repository-provided `GITHUB_TOKEN` for GHCR; no manually stored password is needed.

## Screenshots

Add dashboard screenshots here after running the application:

```text
docs/screenshots/dashboard.png
docs/screenshots/incidents.png
```

## Interview explanation

- **Flask:** provides the web dashboard and JSON APIs.
- **Monitoring service:** separates periodic checks from HTTP routing.
- **Docker SDK:** inspects container status and invokes restart actions through Docker Engine.
- **Self-healing:** unhealthy containers receive bounded restart attempts; a maximum prevents endless restart loops.
- **Healthcheck:** tells Docker whether the process is responsive.
- **Docker Compose:** reproducibly runs and configures the platform locally.
- **Pytest:** verifies routes and monitoring behavior quickly.
- **GitHub Actions:** provides consistent test and image build automation.
- **GHCR:** stores versioned container images using GitHub's built-in package permissions.

## Safety and limitations

Incident state is in memory and resets when the process restarts. For production, use persistent storage and a metrics system such as Prometheus. Docker socket access is powerful. Container monitoring in this sample is best-effort and Docker becomes unavailable gracefully if the Engine or socket is inaccessible.
