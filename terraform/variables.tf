variable "proxmox_endpoint" {
  description = "Proxmox API endpoint (the web UI address)."
  type        = string
  default     = "https://10.0.0.168:8006"
}

variable "proxmox_api_token" {
  description = "Proxmox API token in the form root@pam!terraform=<secret>. Supplied by terraform.tfvars, which is never committed."
  type        = string
  sensitive   = true
}

variable "ssh_public_key_file" {
  description = "Path to the SSH public key cloud-init installs for the VM user."
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}
