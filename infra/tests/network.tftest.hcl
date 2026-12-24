mock_provider "aws" {
  mock_data "aws_ami" {
    defaults = { id = "ami-0123456789abcdef0" }
  }
}
variables {
  admin_cidr = "192.0.2.5/32"
  public_key = "mock-key"
}
run "plan_cluster" {
  command = plan
}
run "reject_public_ssh" {
  command = plan
  variables {
    admin_cidr = "0.0.0.0/0"
  }
  expect_failures = [var.admin_cidr]
}
