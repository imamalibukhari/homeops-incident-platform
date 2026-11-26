# terraform/ — lands in M2

Terraform provisions `srv-docker` on Proxmox from code. Nothing lives
here yet on purpose: M2 is the milestone that writes it, and its test is
`terraform destroy` then `terraform apply` recreating the VM identically.

Planned: provider config for Proxmox, `srv-docker` VM definition
(2 vCPU / 4 GB / 60 GB — confirm against the M1 template), variables for
the static IP from `docs/network-plan.md`, and outputs (VM IP).
