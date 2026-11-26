# Incident Tracker — flagship M4

The demo app from the approved v2 outline (`flagship-outline-v2-incident-tracker.md`):
FastAPI + PostgreSQL, run as Docker Compose services behind NGINX on
**srv-docker (VM 100, Debian 13, 10.0.0.193)** — the VM built overnight
on 2026-11-25 with Docker already verified (`docker run hello-world`).

## What is in this pack

- `app/main.py` — the API: create / list / retrieve / update tickets,
  `GET /health` (200 only when Postgres answers) and `GET /version`
  (returns `APP_VERSION`, the git SHA of the running release).
- `app/Dockerfile`, `app/requirements.txt` — app image (M5 will build
  this same Dockerfile in GitHub Actions and tag it with the git SHA).
- `docker-compose.yml` — `db` (Postgres 16, data in the `pgdata`
  volume, **not** published to the host), `app`, `nginx` on port 80.
- `nginx.conf` — laptop → `http://10.0.0.193/` → app.
- `app/tests/test_main.py` — endpoint tests with a faked DB (7 tests).
- `scripts/deploy.sh` — builds, starts, polls `/health` for 60s.
- `scripts/backup-db.sh` — `pg_dump` + checksum; the M6 recovery demo
  uses this before any `terraform destroy`.

## Run it on srv-docker (one step, when ready)

From the laptop, copy this folder to the VM (repo `homeops-incident-platform`
does not exist yet — once it does, this pack belongs in it instead):

```bash
scp -r incident-tracker-m4 iab34@10.0.0.193:~/
```

Then SSH in as `iab34` and:

```bash
cd ~/incident-tracker-m4
cp .env.example .env        # then edit .env: set a real POSTGRES_PASSWORD
chmod +x scripts/*.sh
./scripts/deploy.sh
```

## M4 proof test (the milestone test from the v2 outline)

Create a ticket, restart the containers, retrieve the same ticket:

```bash
curl -s -X POST http://10.0.0.193/tickets \
  -H 'Content-Type: application/json' \
  -d '{"title":"VPN drops on Wi-Fi","requester":"Alex Thompson","priority":"High","description":"VPN drops every 10 minutes"}'
# note the "id" in the reply, e.g. 1

docker compose restart
curl -s http://10.0.0.193/tickets/1
# same ticket must come back — it lived in Postgres, not the container

curl -s http://10.0.0.193/health
curl -s http://10.0.0.193/version   # {"version":"dev"} until M5 pins a SHA
```

Pass = the ticket survives the restart. That is the M4 commit:
`feat(app): incident tracker with postgres-backed tickets`.

## What this does NOT do yet

- No GitHub repo / Actions pipeline yet (M0 repo creation and M5).
  Until then `APP_VERSION` is `dev`; M5 is what makes `/version`
  return a real SHA and adds Trivy + automatic rollback.
- No Terraform/Ansible rebuild yet (M2/M3) — srv-docker was created
  by hand in the Proxmox UI overnight, so the M6 recovery demo still
  needs those before it can be rehearsed for real.
- The Z600 still needs an **F1 press at every boot** (POST warning
  `514-Memory fan not detected`). See the note in the delivery message:
  check the memory-fan connector first; the fan may be unseated or
  dead. Do not just silence the prompt if the fan is really gone —
  96GB of DDR3 wants that airflow.
