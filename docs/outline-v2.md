# Flagship Project — Revised Outline v2 (2026-11-18, user-approved)

**Core (unchanged):** Proxmox + Terraform + Ansible + Docker + GitHub Actions
on the Dell OptiPlex 5040 ($29.99, i7-6700, 16 GB, 256 GB) as it is — no
upgrades required for the core demo. Goal: a working demo on the résumé
before December graduation. Kubernetes (k3s) and Grafana/Prometheus are
STRETCH, only after the core demo works end to end.

**Repo starts in Phase 0** (not Phase 5 as in v1).

## Change 1 — The demo app has a purpose: IT Incident Tracker
A small web app that ties the platform to the user's support experience:
- Create a ticket (title, requester, priority, description)
- Update its status (New → In Progress → Resolved → Closed)
- Retrieve a ticket by ID; list tickets
- Data lives in PostgreSQL (not in the app container), so tickets survive
  container restarts, redeploys, and — in the recovery demo — a full VM
  rebuild.
- Stack: Python (FastAPI) + PostgreSQL, run as Docker Compose services
  behind NGINX on srv-docker. Endpoints include `/health` and `/version`
  (returns the git SHA of the running release — used by the release
  process below).

## Change 2 — The release process, spelled out
1. Developer pushes / merges to `main`.
2. GitHub Actions runs the test suite. Fail = stop, nothing is built.
3. Actions builds the Docker image, tagged with the immutable git SHA
   (e.g. `ghcr.io/<user>/incident-tracker:abc1234`).
4. Trivy scans **that exact image**. HIGH/CRITICAL findings = stop,
   nothing is published.
5. Only a passing image is published to GHCR, and the SHA tag is recorded
   as the approved release (release note / workflow summary).
6. The home VM picks up the approved version: an update script (run by
   hand at first, Ansible later) pulls the approved SHA tag on srv-docker
   and runs `docker compose up -d` with that tag pinned — never `latest`.
7. **Verify what's running:** `curl localhost/version` on the VM must
   return the same git SHA as the approved release in GitHub.
8. **Health check + rollback:** after deploy, the script polls `/health`
   for 60 seconds. If it never passes, the script automatically redeploys
   the previous approved SHA (kept in `PREVIOUS_RELEASE` on the VM) and
   re-checks health. Manual rollback = run the same script with the old
   SHA. A rollback is a normal, demonstrated event, not an emergency.

## Change 3 — The recovery demo (the centrepiece proof)
A scripted, start-to-finish demonstration, rehearsed until it is boring:
1. Create a ticket in the tracker (note its ID).
2. Back up PostgreSQL with `pg_dump`; copy the backup **off the VM** to
   the laptop; record its checksum.
3. `terraform destroy` srv-docker. The VM and its database are gone.
4. `terraform apply` + the Ansible playbook rebuild the VM from code,
   zero manual configuration.
5. Restore the backup into the new PostgreSQL.
6. Reopen the **same ticket by ID** — same title, status, and history.
**Claim it proves:** "My infrastructure is disposable; my data and my
process are not. I can lose the whole VM and be back, ticket intact,
from code plus one backup."

## Milestones — one test, one piece of README evidence, one commit each

| # | Milestone | The one test that proves it | README evidence | Commit message |
|---|---|---|---|---|
| M0 | Phase 0: repo + laptop tools ready | Clone the repo fresh, `ssh -T git@github.com` authenticates, tool versions print | README with architecture diagram, project outline, tools list | `chore: initialize incident platform repo with architecture and outline` |
| M1 | Proxmox installed, Ubuntu template ready | Proxmox web UI loads from the laptop; a throwaway VM boots from the template, then is deleted | Screenshot of Proxmox dashboard + template list; network plan (IPs) in docs | `docs: record proxmox install and network plan` |
| M2 | Terraform provisions srv-docker | `terraform destroy` then `terraform apply` recreates the VM identically; it answers ping/SSH | Terraform code + a redacted `terraform plan` excerpt; VM spec table | `feat(terraform): provision srv-docker on proxmox` |
| M3 | Ansible configures + hardens srv-docker | Wipe the VM, re-run Terraform + playbook; Docker, NGINX, fail2ban all up with zero manual steps | Ansible recap output + hardening checklist results | `feat(ansible): harden and configure srv-docker` |
| M4 | Incident tracker running on srv-docker | Create a ticket, restart the containers, retrieve the same ticket by ID from PostgreSQL | API transcript (create → restart → retrieve) + Compose file | `feat(app): incident tracker with postgres-backed tickets` |
| M5 | Release pipeline live (Change 2) | Push a change → tests run, Trivy scans the built image, GHCR publishes; VM `/version` shows that SHA; then force a bad deploy and watch it roll back | Link to a green Actions run + a rollback run; `/version` output before/after | `ci: add test-build-scan-publish pipeline with rollback` |
| M6 | Recovery demo (Change 3) | The M6 script above: ticket created, VM destroyed and rebuilt, same ticket reopened | Before/after ticket output + backup checksum + rebuild timing | `docs: add recovery demo runbook and evidence` |

**After M6 (stretch, only when the core demo works):** k3s on srv-k3s,
then Prometheus/Grafana on srv-monitor, per the v1 spec.

## What changed vs. v1
- Demo app is now a defined product (incident tracker), not a generic
  demo API.
- CI/CD is now a specified release process with an approval gate (Trivy
  on the exact image), version verification (`/version` = git SHA), and
  automatic rollback on a failed health check.
- Backup/restore is now a rehearsed demo (M6), not a bullet inside
  Ansible.
- The GitHub repo now starts in Phase 0; every milestone lands with a
  test, README evidence, and a commit.
