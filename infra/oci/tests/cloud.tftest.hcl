mock_provider "oci" {}

variables {
  region              = "eu-paris-1"
  compartment_id      = "example"
  availability_domain = "AD-1"
  ubuntu_arm_image_id = "example-ubuntu-arm"
  public_key          = "example"
  admin_cidr          = "192.0.2.1/32"
}

run "single_node_budget" {
  command = plan
  assert {
    condition = (oci_core_instance.server.shape == "VM.Standard.A1.Flex" &&
      oci_core_instance.server.shape_config[0].ocpus == 2 &&
      oci_core_instance.server.shape_config[0].memory_in_gbs == 12 &&
    tonumber(oci_core_instance.server.source_details[0].boot_volume_size_in_gbs) == 50)
    error_message = "Unexpected A1 configuration."
  }
  assert {
    condition = toset([for rule in oci_core_security_list.edge.ingress_security_rules :
    rule.tcp_options[0].min if rule.protocol == "6" && rule.source == "0.0.0.0/0"]) == toset([80, 443])
    error_message = "Only HTTP and HTTPS may be public."
  }
}

run "reject_public_ssh" {
  command = plan
  variables { admin_cidr = "0.0.0.0/0" }
  expect_failures = [var.admin_cidr]
}
