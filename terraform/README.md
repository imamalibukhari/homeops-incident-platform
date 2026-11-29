# terraform/ — lands in M2

Terraform provisions `srv-docker` on Proxmox from code. Nothing lives
here yet on purpose: M2 is the milestone that writes it, and its test is
`terraform destroy` then `terraform apply` recreating the VM identically.

Planned: provider config for Proxmox, `srv-docker` VM definition
(4 vCPU / 8 GB / 32 GB), variables for
the static IP from `docs/network-plan.md`, and outputs (VM IP).
