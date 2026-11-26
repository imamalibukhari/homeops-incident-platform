# ansible/ — lands in M3

Ansible configures and hardens `srv-docker`: CIS baseline, SSH
hardening, fail2ban, Docker, NGINX, PostgreSQL, backups. Nothing lives
here yet on purpose: M3 is the milestone that writes it, and its test is
wiping the VM and re-running Terraform + this playbook with zero manual
steps — Docker, NGINX and fail2ban all up afterwards.

Planned: inventory (srv-docker IP from `docs/network-plan.md`),
playbook, roles for hardening / docker / postgres / nginx / backup.
The SSH key from Phase 0 (Step 3) is how Ansible connects.
