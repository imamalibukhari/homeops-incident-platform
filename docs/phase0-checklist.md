# Phase 0 checklist — laptop work — laptop tools and accounts

Do one step, verify it, then move on. Nothing here needs the box.

## Step 1 — Create the repo (the first hands-on step)
- GitHub -> New repository -> name `homeops-incident-platform` ->
  **Public** -> leave README, .gitignore and license OFF (this pack provides them) -> Create.
- GitHub Desktop -> File -> Clone Repository -> pick it -> Clone.
- Copy this pack into the cloned folder, Commit with
  `chore: initialize incident platform repo with architecture and outline`,
  then Push.
- **Verify:** the repo page on GitHub shows this README under the file
  list, and the cloned folder on your laptop contains the same README.

## Step 2 — Tools (WSL2 + Ubuntu on Windows)
Ansible does not run natively on Windows, so it lives inside WSL2 Ubuntu
— Terraform and SSH live there too.
- Install WSL2 with Ubuntu, then inside Ubuntu run
  `bash scripts/check-tools.sh` (in this repo) — it prints the version of
  git, terraform, ansible, python3 and ssh, and says plainly if one is
  missing.
- **Verify:** every tool prints a version number, no "command not found".

## Step 3 — SSH key (one key, two jobs)
- Inside WSL: `ssh-keygen -t ed25519 -C "homeops"` (accept the defaults,
  no passphrase needed for the lab — your call).
- Add the public key (`~/.ssh/id_ed25519.pub`) to GitHub:
  Settings -> SSH and GPG keys -> New SSH key.
- This same key is later how Ansible talks to your VMs.
- **Verify:** `ssh -T git@github.com` prints a greeting with your
  username (it says "You've successfully authenticated").

## Step 4 — Proxmox USB (so install day is boot-and-go)
- Download the Proxmox VE ISO from proxmox.com.
- Flash it to a USB stick (8 GB+) with balenaEtcher.
- **Verify:** the stick shows up as a bootable drive; keep it somewhere
  you will find it on install day.

## Step 5 — Network plan (write it down now, in docs/network-plan.md)
- Pick static IPs that fit your router's range — suggested starting
  point: Proxmox host `192.168.1.10`, srv-docker `192.168.1.11`.
- Adjust to your router if it uses a different range (e.g. 192.168.0.x
  or 10.0.0.x) — the plan only works if the IPs match your home network.
- **Verify:** you can say, before touching the box, what IP Proxmox and
  srv-docker will get.

## Done test for M0
Fresh clone works, `ssh -T git@github.com` authenticates, and the tool
versions print. That is all of Phase 0 — say so, and we move to M1
(Proxmox install) when the box is home.
