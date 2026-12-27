locals {
  name   = "smartrecruit-k3s"
  subnet = "10.41.0.0/24"
}

resource "oci_core_vcn" "app" {
  compartment_id = var.compartment_id
  cidr_blocks    = [local.subnet]
  display_name   = local.name
  dns_label      = "srkube"
}

resource "oci_core_internet_gateway" "app" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.app.id
  display_name   = local.name
  enabled        = true
}

resource "oci_core_route_table" "app" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.app.id
  display_name   = local.name
  route_rules {
    destination       = "0.0.0.0/0"
    destination_type  = "CIDR_BLOCK"
    network_entity_id = oci_core_internet_gateway.app.id
  }
}

resource "oci_core_security_list" "edge" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.app.id
  display_name   = local.name
  dynamic "ingress_security_rules" {
    for_each = { "22" = var.admin_cidr, "80" = "0.0.0.0/0", "443" = "0.0.0.0/0" }
    content {
      protocol = "6"
      source   = ingress_security_rules.value
      tcp_options {
        min = tonumber(ingress_security_rules.key)
        max = tonumber(ingress_security_rules.key)
      }
    }
  }
  ingress_security_rules {
    protocol = "1"
    source   = "0.0.0.0/0"
    icmp_options {
      type = 3
      code = 4
    }
  }
  egress_security_rules {
    destination = "0.0.0.0/0"
    protocol    = "all"
  }
}

resource "oci_core_subnet" "app" {
  compartment_id    = var.compartment_id
  vcn_id            = oci_core_vcn.app.id
  display_name      = local.name
  cidr_block        = local.subnet
  dns_label         = "app"
  security_list_ids = [oci_core_security_list.edge.id]
  route_table_id    = oci_core_route_table.app.id
}

resource "oci_core_instance" "server" {
  compartment_id      = var.compartment_id
  availability_domain = var.availability_domain
  display_name        = local.name
  shape               = "VM.Standard.A1.Flex"
  shape_config {
    ocpus         = 2
    memory_in_gbs = 12
  }
  source_details {
    source_type             = "image"
    source_id               = var.ubuntu_arm_image_id
    boot_volume_size_in_gbs = 50
    boot_volume_vpus_per_gb = 10
  }
  create_vnic_details {
    subnet_id        = oci_core_subnet.app.id
    assign_public_ip = true
  }
  metadata = { ssh_authorized_keys = trimspace(var.public_key) }
  instance_options { are_legacy_imds_endpoints_disabled = true }
  lifecycle { prevent_destroy = true }
}
output "host" { value = oci_core_instance.server.public_ip }
