# srv-staging: pre-production incident tracker host.
# Releases and failure drills land here first, before production.
# Built by Terraform (M2) from the Debian 13 cloud template (VM 9000)
# and placed on the staging bridge (vmbr1, 10.77.10.0/24) behind OPNsense.
# It takes its address by DHCP from OPNsense (pool 10.77.10.100-199).

resource "proxmox_virtual_environment_vm" "srv_staging" {
  name      = "srv-staging"
  vm_id     = 110
  node_name = "pve"

  started = true
  on_boot = true

  clone {
    vm_id = 9000
    full  = true
  }

  cpu {
    cores = 2
    type  = "host"
  }

  memory {
    dedicated = 4096
  }

  disk {
    datastore_id = "local-lvm"
    interface    = "scsi0"
    size         = 32
    iothread     = true
  }

  network_device {
    bridge = "vmbr1"
    model  = "virtio"
  }

  initialization {
    ip_config {
      ipv4 {
        address = "dhcp"
      }
    }

    user_account {
      username = "iab34"
      keys     = [trimspace(file(pathexpand(var.ssh_public_key_file)))]
    }
  }
}
