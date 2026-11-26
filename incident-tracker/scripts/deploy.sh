#!/bin/bash
# Deploy the incident tracker on srv-docker (run ON the VM, in the
# folder holding docker-compose.yml). First run: copy .env.example to
# .env and set POSTGRES_PASSWORD, then run this. Later runs (M5) pass
# the approved SHA:  APP_VERSION=<sha> ./scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export APP_VERSION="${APP_VERSION:-dev}"
docker compose up -d --build
echo "Waiting for /health ..."
for _ in $(seq 1 30); do
  if curl -fsS http://localhost/health >/dev/null 2>&1; then
    echo "Healthy. Version now running:"
    curl -s http://localhost/version; echo
    exit 0
  fi
  sleep 2
done
echo "ERROR: /health did not pass in 60s — check: docker compose logs app db"
exit 1
