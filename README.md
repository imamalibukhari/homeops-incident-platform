# HomeOps Incident Platform

![Proxmox](https://img.shields.io/badge/Proxmox_VE_9.2-E57000?style=flat&logo=proxmox&logoColor=white) ![Debian](https://img.shields.io/badge/Debian_13-A81D33?style=flat&logo=debian&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white) ![NGINX](https://img.shields.io/badge/NGINX-009639?style=flat&logo=nginx&logoColor=white)

My home lab. One used workstation running Proxmox, with a small IT incident tracker running on top of it. I deploy it, break it, and rebuild it on purpose. That is how I am learning the DevOps stack, by running one real service instead of doing separate tutorials for each tool.

## Start here

- [incident-tracker/](incident-tracker/README.md): the app and how to run it.
- [docs/architecture.md](docs/architecture.md): the full design, including the release process and the recovery demo.

## The hardware

An HP Z600 workstation I bought used. Dual Xeon X5670 (12 cores, 24 threads), 96 GB of ECC RAM, a 240 GB SSD, and a 2 TB hard drive that holds a ZFS pool called "Bulk" for backups and ISOs. It runs Proxmox VE 9.2.

## What the tracker does

The tracker is a small ticket API, the kind of tool a support desk lives in. It runs on a Debian 13 VM called srv-docker, as a Docker Compose stack: NGINX in front, a FastAPI app, and PostgreSQL holding the tickets. The tickets live in PostgreSQL, not in the app container, so restarting the app does not lose them.

- `POST /tickets` creates a ticket (title, requester, priority, description).
- `GET /tickets` lists tickets, newest first.
- `GET /tickets/{id}` returns one ticket by ID.
- `PATCH /tickets/{id}` updates a ticket. Statuses move New, then In Progress, then Resolved, then Closed.
- `GET /health` returns 200 only when PostgreSQL answers.
- `GET /version` returns the running version.

## Try it

On the Docker host:

```bash
cd incident-tracker
cp .env.example .env   # set POSTGRES_PASSWORD in .env first
docker compose up -d --build
curl -s http://localhost/health
```

The test that proves the setup works: create a ticket, restart the containers, then fetch the same ticket back by its ID.

```bash
curl -s -X POST http://localhost/tickets \
  -H 'Content-Type: application/json' \
  -d '{"title":"VPN drops on Wi-Fi","requester":"Alex Thompson","priority":"High","description":"Drops every 10 minutes on the office Wi-Fi"}'
docker compose restart
curl -s http://localhost/tickets/1
```

If the same ticket comes back after the restart, the data really lives in PostgreSQL and the stack is doing its job.

## The design

The lab is built in stages, and each stage has one test that proves it works. The full write-up is in [docs/architecture.md](docs/architecture.md). The short version:

**Network.** An OPNsense VM routes the lab and splits it into three subnets: staging (10.77.10.0/24), production (10.77.20.0/24), and monitoring (10.77.30.0/24). Traffic from staging to production is denied and logged. srv-docker was built by hand and still sits on the home network. From the OPNsense stage on, every VM is built with Terraform and set up with Ansible.

**Releases.** A push to main runs the tests, builds a Docker image tagged with the git SHA, and scans that exact image with Trivy. Only a passing image is published to GHCR. The VMs pull a pinned release, never `latest`, and `/version` reports the SHA that is actually running. If the health check fails after a deploy, the previous release goes back automatically.

**Recovery.** A ticket is created, the database is backed up with pg_dump and the backup is copied off the VM. Terraform builds a fresh VM, Ansible sets it up, the backup is restored, and the same ticket has to open again by its ID and status. If the ticket survives a full rebuild, the recovery works.

**Monitoring.** Prometheus and blackbox-exporter watch the VMs and the tracker's HTTP endpoints, with Grafana for dashboards.

## Layout

- `incident-tracker/`: the app, its Compose stack, and the NGINX config.
- `docs/`: the architecture and design notes.
- `terraform/`, `ansible/`, `.github/workflows/`: they fill in as the build reaches them.
