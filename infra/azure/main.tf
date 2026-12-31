terraform {
  required_version = ">= 1.10, < 2.0"
  backend "azurerm" {}
}
variable "subscription" {
  type = string
  validation {
    condition     = can(regex("^[a-f0-9]{8}-[a-f0-9-]{27}$", var.subscription))
    error_message = "Expected an Azure subscription ID."
  }
}
variable "ssh_key" {
  type = string
  validation {
    condition     = startswith(var.ssh_key, "ssh-rsa ")
    error_message = "A public SSH key is required."
  }
}
variable "admin_cidr" {
  type = string
  validation {
    condition     = can(cidrnetmask(var.admin_cidr)) && endswith(var.admin_cidr, "/32")
    error_message = "Only one IPv4 address may administer this VM."
  }
}
variable "expiry" { type = string }
variable "python" { type = string }

locals {
  location = "spaincentral"
  suffix   = substr(var.subscription, 0, 7)
  tags     = { purpose = "SmartRecruitIA-student-demo", expiresUTC = var.expiry, managedBy = "Terraform" }
  net      = { apiVersion = "2024-05-01", location = local.location, tags = local.tags }
  nsg      = "[resourceId('Microsoft.Network/networkSecurityGroups','sr-security')]"
  ip       = "[resourceId('Microsoft.Network/publicIPAddresses','sr-ip')]"
  network  = "[resourceId('Microsoft.Network/virtualNetworks','sr-network')]"
  nic      = "[resourceId('Microsoft.Network/networkInterfaces','sr-nic')]"
  template = {
    "$schema"      = "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#"
    contentVersion = "1.0.0.0"
    resources = [
      merge(local.net, {
        type = "Microsoft.Network/networkSecurityGroups", name = "sr-security"
        properties = { securityRules = [for i, port in ["443", "80", "22"] : {
          name = "port-${port}"
          properties = {
            priority                 = 100 + i, access = "Allow", direction = "Inbound", protocol = "Tcp"
            sourcePortRange          = "*", destinationPortRange = port
            sourceAddressPrefix      = port == "22" ? var.admin_cidr : "Internet"
            destinationAddressPrefix = "*"
          }
        }] }
      }),
      merge(local.net, {
        type = "Microsoft.Network/virtualNetworks", name = "sr-network"
        properties = {
          addressSpace = { addressPrefixes = ["10.45.0.0/16"] }
          subnets      = [{ name = "sr", properties = { addressPrefix = "10.45.0.0/24" } }]
        }
      }),
      merge(local.net, {
        type       = "Microsoft.Network/publicIPAddresses", name = "sr-ip", sku = { name = "Standard", tier = "Regional" }
        properties = { publicIPAllocationMethod = "Static", ddosSettings = { protectionMode = "VirtualNetworkInherited" }, dnsSettings = { domainNameLabel = "smartrecruitia-${local.suffix}" } }
      }),
      merge(local.net, {
        type      = "Microsoft.Network/networkInterfaces", name = "sr-nic", kind = "Regular"
        dependsOn = [local.nsg, local.network, local.ip]
        properties = {
          auxiliaryMode        = "None", auxiliarySku = "None", disableTcpStateTracking = false
          networkSecurityGroup = { id = local.nsg }
          ipConfigurations = [{ name = "main", properties = {
            privateIPAllocationMethod = "Dynamic", privateIPAddressVersion = "IPv4"
            subnet                    = { id = "[resourceId('Microsoft.Network/virtualNetworks/subnets','sr-network','sr')]" }
            publicIPAddress           = { id = local.ip }
          } }]
        }
      }),
      {
        type = "Microsoft.Compute/virtualMachines", name = "sr-k3s", location = local.location
        tags = local.tags, apiVersion = "2024-07-01", dependsOn = [local.nic]
        properties = {
          hardwareProfile = { vmSize = "Standard_B2as_v2" }
          storageProfile = {
            imageReference = { publisher = "Canonical", offer = "ubuntu-24_04-lts", sku = "server", version = "latest" }
            osDisk         = { name = "sr-disk", deleteOption = "Delete", createOption = "FromImage", managedDisk = { storageAccountType = "StandardSSD_LRS" } }
          }
          osProfile = {
            computerName = "sr-k3s", adminUsername = "sruser"
            linuxConfiguration = {
              disablePasswordAuthentication = true
              ssh                           = { publicKeys = [{ path = "/home/sruser/.ssh/authorized_keys", keyData = var.ssh_key }] }
            }
          }
          networkProfile = { networkInterfaces = [{ id = local.nic }] }
        }
      }
    ]
  }
}

# The built-in Terraform provider owns an incremental ARM deployment.
# Destruction is deliberately delegated to the existing time-limited resource group.
resource "terraform_data" "azure" {
  input            = local.template
  triggers_replace = sha256(jsonencode(local.template))
  provisioner "local-exec" {
    interpreter = [var.python, "deploy.py"]
    command     = "submit"
    environment = { SR_TEMPLATE = jsonencode(self.input) }
  }
}
output "site" { value = "https://smartrecruitia-${local.suffix}.${local.location}.cloudapp.azure.com/login" }
