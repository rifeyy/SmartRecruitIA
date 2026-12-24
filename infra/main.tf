terraform {
  required_version = ">= 1.10, < 2.0"
  backend "s3" {
    encrypt      = true
    use_lockfile = true
  }
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.100" }
  }
}
variable "region" { default = "eu-west-3" }
variable "admin_cidr" {
  type = string
  validation {
    condition     = can(cidrnetmask(var.admin_cidr)) && endswith(var.admin_cidr, "/32")
    error_message = "Use one trusted IPv4 /32."
  }
}
variable "public_key" { type = string }
variable "name" { default = "smartrecruit-emsi" }
provider "aws" {
  region = var.region
  default_tags { tags = { Project = var.name } }
}
module "cluster" {
  source     = "./modules/k3s"
  name       = var.name
  admin_cidr = var.admin_cidr
  public_key = var.public_key
}
output "host" { value = module.cluster.host }
output "instance_id" { value = module.cluster.instance_id }
