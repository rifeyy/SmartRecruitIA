terraform {
  required_version = ">= 1.10, < 2.0"
  required_providers {
    oci = { source = "oracle/oci", version = "~> 10.1.0" }
  }
}
provider "oci" {
  auth                = "SecurityToken"
  config_file_profile = "SMARTRECRUIT"
  region              = var.region
}
variable "region" { type = string }
variable "compartment_id" { type = string }
variable "availability_domain" { type = string }
variable "ubuntu_arm_image_id" { type = string }
variable "public_key" { type = string }
variable "admin_cidr" {
  type = string
  validation {
    condition     = can(cidrnetmask(var.admin_cidr)) && endswith(var.admin_cidr, "/32")
    error_message = "Use a single trusted SSH client IPv4 /32."
  }
}
