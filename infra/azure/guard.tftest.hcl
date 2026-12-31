variables {
  subscription = "00000000-0000-0000-0000-000000000000"
  admin_cidr   = "192.0.2.2/32"
  ssh_key      = "ssh-rsa fixture"
  python       = "python"
  expiry       = "2027-01-01T08:14:04Z"
}

run "single_node" {
  command = plan
  assert {
    condition = length(local.template.resources) == 5 && length([
      for r in local.template.resources : r.name if r.type == "Microsoft.Compute/virtualMachines"
    ]) == 1 && local.template.resources[4].properties.hardwareProfile.vmSize == "Standard_B2as_v2"
    error_message = "One student VM required."
  }
  assert {
    condition     = alltrue([for r in local.template.resources : r.tags.expiresUTC == var.expiry && r.location == "spaincentral"]) && local.template.resources[0].properties.securityRules[2].properties.sourceAddressPrefix == var.admin_cidr && local.template.resources[4].properties.osProfile.linuxConfiguration.disablePasswordAuthentication
    error_message = "Invalid expiry, region or SSH policy."
  }
}

run "reject_public_ssh" {
  command = plan
  variables { admin_cidr = "0.0.0.0/0" }
  expect_failures = [var.admin_cidr]
}
