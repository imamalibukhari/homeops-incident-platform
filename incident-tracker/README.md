# Incident Tracker

A small IT ticket tracker API: FastAPI and PostgreSQL, run with
Docker Compose behind NGINX. It is the demo service for the HomeOps
lab.

What it does:

- `POST /tickets` creates a ticket (title, requester, priority,
  description).
- `GET /tickets` lists tickets, newest first.
- `GET /tickets/{id}` returns one ticket by ID.
- `PATCH /tickets/{id}` updates a ticket. Statuses move New, then
  In Progress, then Resolved, then Closed.
- `GET /health` returns 200 only when PostgreSQL answers.
- `GET /version` returns the running version. Today that is "dev";
  pinning it to a git SHA is planned with the release pipeline.

Endpoint tests live in `app/tests/` and run against a fake database.

## Quick start

Every command below runs on the Docker host, meaning the machine
that runs Docker. In my lab that is the srv-docker VM.

From a fresh clone of the repo:

```bash
git clone https://github.com/imamalibukhari/homeops-incident-platform.git
cd homeops-incident-platform/incident-tracker
```

Set up the environment file:

```bash
cp .env.example .env
nano .env
```

Set `POSTGRES_PASSWORD` to a long random password. Compose reads it
from `.env` and passes it to both PostgreSQL and the app, and the
stack will not start without it. `.env` is never committed. Leave
`APP_VERSION` unset for local runs.

Start the stack:

```bash
docker compose up -d --build
```

Or run `./scripts/deploy.sh`, which does the same thing and then
waits until `/health` passes. Check it:

```bash
curl -s http://localhost/health
```

NGINX publishes port 80 on the host, so `localhost` works on the
host itself. From another machine, replace `localhost` with the
host address (in my lab, 10.0.0.193).

## Try it: the restart test

This is the test I ran on the live VM on November 26, 2026.

Create a ticket:

```bash
curl -s -X POST http://localhost/tickets \
  -H 'Content-Type: application/json' \
  -d '{"title":"VPN drops on Wi-Fi","requester":"Alex Thompson","priority":"High","description":"Drops every 10 minutes on the office Wi-Fi"}'
```

The reply is the saved ticket as JSON. Note the `id` value in it.

Restart the containers:

```bash
docker compose restart
```

Retrieve the same ticket, using the ID from the create reply (1 in
this example):

```bash
curl -s http://localhost/tickets/1
```

If the same ticket comes back, the test passes. The data lives in
PostgreSQL in the `pgdata` volume, so restarting the containers
does not touch it.

## Capture the test as evidence

No transcript of the November 26 run was saved. To record one, run
the test inside `script` on the Docker host:

```bash
script restart-test.txt
```

Run the create, restart, and retrieve commands above, then type
`exit`. Everything printed in the terminal is saved to
`restart-test.txt`, ready to commit as evidence of the run.

## What is not built yet

- A backup script is included (`scripts/backup-db.sh`, a pg_dump
  with a checksum). Restoring a backup onto a fresh VM is the
  recovery test, and that is still planned. It has not been run.
- The release pipeline (GitHub Actions, image scanning, automatic
  rollback) is planned. Today the stack is deployed by running
  `scripts/deploy.sh` on the host.
