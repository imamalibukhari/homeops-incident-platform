# HomeOps Incident Platform — Architecture (merged design)

**Date:** 2026-11-25 (updated 2026-11-26) · **Status:** foundation built, tracker deployed — M4 complete
**Purpose:** a portfolio flagship for a DevOps / infrastructure role — one
integrated, demoable system: a routed, firewalled lab network,
infrastructure as code, a CI/CD release pipeline with a security gate,
and a rehearsed disaster-recovery demo, running on a home-lab server.

This is the merged design. It keeps the approved v2 outline's milestone
discipline (M0–M6, one proof test and one commit each) and the current
state of the build, and adopts the network design from the shared
prototype dated 2026-11-25: OPNsense segmentation, HTTPS, digest-pinned
releases, and staged failure drills. Where the prototype's facts about
the machine were wrong, this document corrects them (srv-docker has
8 GB of RAM, not 4).

---

## The system at a glance

```
   Home LAN 10.0.0.0/24
   Laptop ──────┬──────────────────────────────┐
   (SSH,        │ Proxmox mgmt 10.0.0.168      │ static routes
    browser)    │ HP Z600 host                 │ via OPNsense
                │                              ▼
                │                       OPNsense VM (firewall/router)
                │                       one uplink, three lab interfaces
                │              ┌───────────┼────────────┐
                │        Staging net   Production net   Monitoring net
                │        10.77.10.0/24 10.77.20.0/24   10.77.30.0/24
                │        srv-staging   srv-docker     srv-monitor
                │             .10           .10             .10
                │
        ┌───────┴───────────────────────────────┐
        │ Kingston 240 GB SSD: Proxmox + VMs  │
        │ Hitachi 2 TB HDD: ZFS pool "Bulk"   │
        │ (backups, snapshots, ISOs)          │
        └─────────────────────────────────────┘

   Inside each app VM (Docker Compose):
        NGINX :443 (HTTPS, lab cert) → FastAPI → PostgreSQL 16
        Only NGINX is published; the database stays inside the
        Compose network. /health answers 200 only when Postgres does.

   Release pipeline (GitHub):
        push to main → tests → build once, tag with git SHA →
        Trivy scan (gate) → publish to GHCR, record the digest →
        deploy the digest to staging → promote the same digest to
        production → /version verifies → /health poll, rollback to
        the previous digest + its configuration on failure
```

## Hardware — the host

| | |
|---|---|
| Machine | HP Z600 workstation (bought used, 2026-11-24) |
| CPU | 2 × Intel Xeon X5670 — 12 cores / 24 threads |
| RAM | 96 GB DDR3 ECC |
| Fast storage | Kingston 240 GB SSD — Proxmox + VM disks |
| Bulk storage | Hitachi 2 TB HDD — ZFS pool "Bulk", compression on |
| Network | 2.5 GbE PCIe adapter, home LAN 10.0.0.0/24 |
| Hypervisor | Proxmox VE 9.2, web UI at https://10.0.0.168:8006 |
| Supporting node | Raspberry Pi 3 Model B+ (side services only) |

Known quirk: POST reports "514-Memory fan not detected" and waits for
an F1 press at every boot. Under investigation (connector seating
first); not a running fault.

## The network (adopted from the prototype)

Proxmox management and the laptop stay on the home LAN. Everything in
the lab moves behind OPNsense:

- Three internal Proxmox bridges with **no physical ports** — staging
  (10.77.10.0/24), production (10.77.20.0/24), monitoring
  (10.77.30.0/24). Each workload VM gets one interface on its own
  bridge; only OPNsense joins all four networks, with its lab
  interfaces at .1 and workloads at .10.
- The laptop reaches the lab subnets through static routes via the
  OPNsense uplink.
- **Firewall policy:** staging ↔ production traffic is denied and
  logged, in both directions. Monitoring may reach each NGINX listener
  on TCP 443 and nothing else. Lab VMs get DNS and time sync from the
  router and outbound package/registry traffic via NAT. Lab-initiated
  access to the home LAN is blocked. No broad default-allow rules.
- **Acceptance test:** from the laptop, the production tracker opens.
  From staging, the same production endpoint is refused — and the deny
  shows in the firewall log. From monitoring, the endpoint reports
  healthy. Source and route determine access, and you can prove it.
- The 10.77.x addresses are proposed: check for overlap with home and
  VPN routes before assigning them.
- All tracker traffic is **HTTPS** with a lab certificate trusted by
  the laptop and the monitoring VM. Only NGINX is published on each
  app VM; PostgreSQL is never exposed to any network.

## The machines

| VM | Role | vCPU | RAM | SSD | Status |
|---|---|---|---|---|---|
| srv-docker (VM 100) | Production tracker host | 4 | 8 GB | 32 GB | **Built** — Debian 13, Docker verified; still on the home LAN until the network stage |
| OPNsense | Lab router / firewall | 2 | 2 GB | 16 GB | Planned — network stage |
| srv-staging | Pre-production tracker; releases and failure drills land here first | 2 | 4 GB | 32 GB | Planned — provisioned by Terraform |
| srv-monitor | Prometheus + blackbox exporter probing `/health`, Grafana, one alert after 1 minute of failure | 2 | 4 GB | 24 GB | Planned — core, not stretch |
| srv-k3s | Single-node k3s, second deployment target | 4 | 8 GB | — | Later milestone, after the core demo |

The four core VMs total 10 vCPU, 18 GB of RAM, and 104 GB of SSD
allocations; the three additions beyond VM 100 account for 6 vCPU,
10 GB, and 72 GB of that. Small on a 96 GB host by design; resize
from measured disk, memory, and response-time data. Check free SSD space before building staging;
snapshots eat space. The Active Directory help-desk lab stays a
separate project (the host has room for it later; it is not part of
this architecture).

## The application

- **IT incident tracker** — create a ticket (title, requester,
  priority, description), move it through New → In Progress →
  Resolved → Closed, retrieve by ID, list all.
- **Stack:** Python (FastAPI) + PostgreSQL 16, Docker Compose services
  behind NGINX. Postgres data lives in a named volume, so tickets
  survive container restarts and redeploys.
- **Endpoints:** `/health` (200 only when Postgres answers) and
  `/version` (returns the git SHA of the running release).
- **Status:** deployed on srv-docker 2026-11-26. The M4 proof test
  passed: a ticket was created, the containers were restarted, and
  the same ticket was retrieved from PostgreSQL.

## The release process

1. Push / merge to `main`.
2. GitHub Actions runs the test suite. Fail = stop.
3. Actions builds the image **once**, tagged with the git SHA.
4. Trivy scans that exact image. HIGH/CRITICAL = stop, nothing ships.
5. A passing image is published to GHCR; its **registry digest** and
   source commit are recorded as the approved release.
6. Ansible deploys that digest to **staging** first. Each VM pulls
   outbound; nothing pushes into the lab.
7. **Staging smoke test:** the pipeline creates a ticket in staging,
   marks it In Progress, and reads it back through NGINX. `/health`
   alone only proves Postgres answers; this proves the ticket
   workflow itself. Promotion happens only if the smoke test passes.
8. Promotion is explicit: the **same digest** is deployed to
   production. Tags are never trusted — digests cannot be re-pointed.
9. `/version` on the VM must return the approved commit; the deploy
   polls `/health` for 60 seconds. On failure it restores the previous
   digest **and its matching configuration**, then re-checks health.

**Failure drill (staging only):** ship a release with a deliberately
wrong database hostname. Show the failed health check, the automatic
rollback, and the reopened ticket. Production never sees the broken
release.

## Backup and recovery

- Nightly `pg_dump` plus Proxmox VM backups to a backup directory on
  the Bulk pool. The laptop pulls the database dump over SSH, verifies
  its checksum, and keeps the off-host copy — that copy is the real
  protection, because Bulk is a single disk (a second 2 TB drive
  would make it a ZFS mirror).
- **Recovery is rehearsed on staging first:** Terraform + Ansible
  rebuild, deploy the matching digest, restore the dump, reopen the
  ticket, record the elapsed minutes.
- **The finale demo runs on a fresh recovery VM:** VM 100 was built
  by hand, and Terraform only manages what it creates — so Terraform
  builds a brand-new recovery VM from code, the off-host backup is
  restored there, and the ticket is verified by ID and status. The
  working production demo is never touched.
  *Claim: I can lose the machine entirely and recover the service,
  ticket intact, on clean infrastructure built from code plus one
  backup.* Bringing VM 100 itself under Terraform later is a
  separate, explicit `terraform import` step.

## Build order (merged)

| Step | Work | Milestone |
|---|---|---|
| 1 | **Ship one working ticket** on srv-docker as it stands today: deploy the stack, create a ticket, mark it In Progress, recreate the app container, retrieve the same ticket. Commit the Compose config, tests, and evidence. | M4 |
| 2 | **Create the repo** `homeops-incident-platform`; move the pack, outline, and this architecture in. | M0 |
| 3 | **Build the routed network on staging first:** OPNsense + the three bridges; Terraform provisions srv-staging (M2), Ansible configures it (M3); prove laptop access and outbound pulls on staging. Then back up srv-docker and migrate it into the production subnet; repeat the ticket test. Only after the move, run the network acceptance test: open the tracker from the laptop, try the same URL from staging, and capture the matching firewall deny log. Use the Proxmox console during the move. | M2, M3 |
| 4 | **Ship the same tested image twice:** the pipeline above — build once, Trivy gate, GHCR digest, deploy to staging, promote to production. | M5 |
| 5 | **Rollback drill + monitoring:** the staging failure drill; Prometheus/blackbox live on srv-monitor; test the one-minute alert with a staged outage. | M5 |
| 6 | **Rebuild and recover:** staging rehearsal, then the finale — Terraform builds a fresh recovery VM, the off-host backup is restored there, and the ticket is verified by ID and status, timed. | M6 |
| 7 | **Package the interview demo:** pin a release; put three pieces of evidence at the top of the README — a permitted *and* a blocked network request, a failed release that rolled back, and a timed restore with the same ticket ID and status. | M6 |

k3s comes after the core demo works end to end.

## Where it stands against the milestones

| # | Milestone | State |
|---|---|---|
| M0 | Repo + laptop tools | Repo not yet created; tools ready |
| M1 | Proxmox installed | **Done** (on the Z600, ahead of plan) |
| M2 | Terraform provisions the VMs | Starts at build step 3, on srv-staging |
| M3 | Ansible configures + hardens | Starts at build step 3 |
| M4 | Incident tracker running | **Done** 2026-11-26 — deployed on srv-docker, proof test passed |
| M5 | Release pipeline live | Designed (above); build steps 4–5 |
| M6 | Recovery demo | Build step 6; finale on a fresh Terraform-built recovery VM |

## Deliberately out of scope

Multi-cloud / EKS, ArgoCD, Backstage, Jenkins, chaos tooling — depth
on one coherent system beats breadth across ten half-finished ones.
Side services (ad-blocking, a media server) run as separate small
containers on the host and are not part of this project.
