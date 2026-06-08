terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    # datadog = { source = "DataDog/datadog", version = "~> 3.0" }  # optional
  }

  # Partial backend config. Real values come from backend.hcl:
  #   terraform init -backend-config=backend.hcl
  backend "s3" {}
}

# Each env targets ONE AWS account (account-per-env under Organizations).
# Select the account via an assume-role into the env account, or via a named
# CLI profile -- set exactly one in terraform.tfvars.
provider "aws" {
  region  = var.region
  profile = var.aws_profile != "" ? var.aws_profile : null

  dynamic "assume_role" {
    for_each = var.assume_role_arn != "" ? [1] : []
    content {
      role_arn     = var.assume_role_arn
      session_name = "terraform-${var.environment}"
    }
  }

  default_tags {
    tags = {
      Project     = var.project
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}
