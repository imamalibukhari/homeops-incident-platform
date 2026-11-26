#!/bin/bash
# pg_dump backup of the tracker database, copied OFF the VM (M6 recovery
# demo step 2). Run on srv-docker; copy the file to the laptop after.
# Usage: ./scripts/backup-db.sh [output-file]  (default: backup-<date>.sql)
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-backup-$(date +%Y%m%d-%H%M).sql}"
docker compose exec -T db pg_dump -U tracker -d incidents > "$OUT"
sha256sum "$OUT"
echo "Backup written: $OUT — copy it to the laptop before any destroy."
