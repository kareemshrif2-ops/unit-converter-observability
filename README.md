# Unit Converter: deploy and observe

A small Flask API that converts length and mass units. It is packaged with **Docker**, built and tested by **GitHub Actions**, and monitored with **Prometheus and Grafana**.

## Run it

You need Docker with Compose, or a GitHub Codespace.

```bash
cp .env.example .env      # then edit STUDENT and GRAFANA_PASSWORD
docker compose up -d --build
./scripts/traffic.sh      # about 2 minutes of requests and errors
```

| What | Address |
|---|---|
| Application | http://localhost:8000/health |
| Prometheus | http://localhost:9090/targets |
| Grafana | http://localhost:3000/d/unit-converter (user `admin`, password from `.env`) |

In a Codespace, open these from the **Ports** tab. Stop everything with `docker compose down`.

## Endpoints

| Endpoint | Purpose |
|---|---|
| `/convert?value=5&from=km&to=mile` | Convert a value |
| `/units` | List the supported units |
| `/health` | Application status |
| `/simulate-error` | Fail on purpose, for the demonstration |
| `/metrics` | Metrics for Prometheus |

## Logs

One JSON object per line, with levels INFO, WARNING and ERROR:

```bash
docker compose logs app
docker compose logs app | grep '"level": "ERROR"'
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -v
```

## Pipeline

`.github/workflows/ci.yml` runs on every push to `main`: build, test, then package. The last job pushes the image to GitHub Container Registry.

## Files

- `app.py`, `tests/`: application and tests
- `Dockerfile`, `docker-compose.yml`: packaging
- `monitoring/`: Prometheus configuration, alert rules, Grafana data source and dashboard
- `scripts/traffic.sh`: traffic generator
