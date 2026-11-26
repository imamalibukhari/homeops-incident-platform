# HomeOps Incident Platform

One integrated home-lab platform on an HP Z600 workstation (2 × Xeon
X5670, 96 GB RAM) running Proxmox VE — a routed, firewalled lab network,
infrastructure as code, and a CI/CD release pipeline with a security
gate, built around one small service I can recover from scratch: an IT
incident tracker (FastAPI + PostgreSQL).

Full design: [docs/architecture.md](docs/architecture.md) ·
Original approved outline: [docs/outline-v2.md](docs/outline-v2.md)

## Architecture (one line each)

- **Proxmox** on the bare metal splits the host into VMs.
- **OPNsense** routes three isolated lab subnets — staging
  (10.77.10.0/24), production (10.77.20.0/24), monitoring
  (10.77.30.0/24). Staging ↔ production traffic is denied and logged;
  only the firewall joins every network.
- **Terraform** creates the VMs from code — never by clicking.
- **Ansible** configures and hardens them (Docker, NGINX, fail2ban,
  CIS baseline).
- **GitHub Actions** tests, builds the Docker image once, scans that
  exact image with Trivy (HIGH/CRITICAL blocks the release), and
  publishes it to GHCR. Releases are pinned by **registry digest**,
  deployed to staging first, smoke-tested with a real ticket, then
  promoted to production — the same digest, never a re-built image.
- The **incident tracker** runs as a Docker Compose stack (NGINX →
  FastAPI → PostgreSQL) over HTTPS. `/health` answers 200 only when
  Postgres does; `/version` returns the running release's git SHA. A
  failed 60-second health check rolls back automatically to the
  previous digest and its configuration.
- **Monitoring:** Prometheus + blackbox exporter probing `/health`,
  Grafana for history, one alert after a minute of failure.
- **Recovery demo (M6):** Terraform builds a *fresh* recovery VM from
  code, the off-host `pg_dump` backup is restored there, and the same
  ticket is reopened — verified by ID and status. Infrastructure is
  disposable; data and process are not.

## Status

- **Running today:** Proxmox VE 9.2 on the Z600; `srv-docker`
  (Debian 13, Docker) on the home LAN; the incident tracker deployed
  there — on 2026-11-26 a ticket was created, the containers were
  restarted, and the same ticket was retrieved from PostgreSQL (the
  M4 proof test).
- **Next:** the OPNsense network stage, built on staging first
  (Terraform + Ansible start there), then the release pipeline.

## Milestones — one test, one piece of evidence, one commit each

| # | Milestone | The one test that proves it | State |
|---|---|---|---|
| M0 | Repo + laptop tools ready | Fresh clone works; tool versions print | This repo |
| M1 | Proxmox installed | Web UI loads from the laptop; VMs boot | Done |
| M2 | Terraform provisions the VMs | `terraform destroy` then `apply` recreates srv-staging identically; it answers ping/SSH | Not started |
| M3 | Ansible configures + hardens | Re-run Terraform + playbook on a fresh VM; Docker, NGINX, fail2ban up with zero manual steps | Not started |
| M4 | Incident tracker running on srv-docker | Create a ticket, restart the containers, retrieve the same ticket by ID | **Done 2026-11-26** |
| M5 | Release pipeline live | Push → tests → Trivy scans the built image → GHCR digest deploys to staging → ticket smoke test → promote to production; a broken release in staging rolls back on its own | Not started |
| M6 | Recovery demo | Fresh Terraform-built recovery VM + restored backup → same ticket, same status, timed | Not started |

After the core demo: k3s as a second deployment target.
Deliberately skipped: multi-cloud/EKS, ArgoCD, Backstage, Jenkins,
chaos tooling — depth on one coherent system over breadth.

## Layout

- `incident-tracker/` — the deployable app: Compose stack, NGINX
  config, deploy and backup scripts, endpoint tests.
- `docs/` — the merged architecture, the original v2 outline, and the
  Phase 0 laptop checklist.
- `terraform/`, `ansible/`, `.github/workflows/` — placeholders that
  fill in at M2, M3, and M5.
