# Centralized Logging and Metrics Sidecar Demo

This project implements three simple application services (`user-service`, `product-service`, `order-service`) each paired with a logging sidecar and a metrics sidecar. A mock `log-aggregator` service receives enriched logs.

Quick start

1. Copy `.env.example` to `.env` and adjust if needed.
2. Build and start everything:

```bash
docker-compose up --build -d
```

3. Verify services:

- Aggregator: `http://localhost:8080/health` and `GET /logs`
- User metrics sidecar: `http://localhost:9101/metrics`
- Product metrics sidecar: `http://localhost:9102/metrics`
- Order metrics sidecar: `http://localhost:9103/metrics`

Log files are written by each app to `/var/log/app/app.log` (shared via named volumes) and tailed by the `logging-sidecar`, which enriches them with `service_name` and `environment` and forwards to `log-aggregator`.

Project structure

- `docker-compose.yml` - orchestrates all services and sidecars
- `user-service/`, `product-service/`, `order-service/` - application services
- `logging-sidecar/` - tails app logs and forwards to aggregator
- `metrics-sidecar/` - scrapes app `/metrics`, enriches labels, and exposes them
- `log-aggregator/` - receives logs at `POST /logs` and exposes last 10 at `GET /logs`

Notes

- Application logs are written as one JSON object per line to `/var/log/app/app.log`.
- Sidecars are configured via environment variables in `docker-compose.yml` and `.env`.
