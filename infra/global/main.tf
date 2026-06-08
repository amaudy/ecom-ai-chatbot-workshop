# ---------------------------------------------------------------------------
# global / state bootstrap
#
# Creates the remote-state backend (S3 bucket + DynamoDB lock table) for ONE
# account. This is a chicken-and-egg step: it runs with a LOCAL backend, then
# the envs/<env> roots point their S3 backend at what this creates.
#
# Run once per account (dev / uat / prod):
#   cd infra/global
#   terraform init
#   terraform apply -var environment=dev -var assume_role_arn=arn:aws:iam::111111111111:role/terraform-deployer
#
# NOTE: AWS Organizations / Control Tower account vending (creating the dev,
# uat, prod accounts and the OU structure, SCPs, SSO) is managed separately
# from this repo by the platform/landing-zone team. This file only bootstraps
# Terraform state inside an already-existing account. See README.md.
# ---------------------------------------------------------------------------

terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Local backend on purpose: this is what creates the remote backend.
}

provider "aws" {
  region  = var.region
  profile = var.aws_profile != "" ? var.aws_profile : null

  dynamic "assume_role" {
    for_each = var.assume_role_arn != "" ? [1] : []
    content {
      role_arn     = var.assume_role_arn
      session_name = "terraform-bootstrap-${var.environment}"
    }
  }

  default_tags {
    tags = {
      Project     = var.project
      Environment = var.environment
      ManagedBy   = "terraform"
      Component   = "tf-state-bootstrap"
    }
  }
}

locals {
  bucket = var.state_bucket_name != "" ? var.state_bucket_name : "${var.project}-tfstate-${var.environment}"
  table  = var.lock_table_name != "" ? var.lock_table_name : "${var.project}-tflock-${var.environment}"
}

resource "aws_s3_bucket" "state" {
  bucket = local.bucket

  # Guardrail against accidental deletion of the state bucket.
  lifecycle {
    prevent_destroy = true
  }

  tags = var.tags
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_dynamodb_table" "lock" {
  name         = local.table
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "LockID"

  attribute {
    name = "LockID"
    type = "S"
  }

  tags = var.tags
}
