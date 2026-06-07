# ---------------------------------------------------------------------------
# Reference copy of the shared Terraform / provider version constraints.
#
# This file documents the versions the whole project targets. Each env under
# envs/<env>/ declares the same `terraform { required_version / required_providers }`
# block in its providers.tf (Terraform does not merge a root file into child
# directories that are init'd independently — every env is its own root module
# with its own state). Keep this and the per-env providers.tf in sync.
# ---------------------------------------------------------------------------

terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }

    # Optional. Only configure this if you manage the Datadog AWS integration
    # or monitors via Terraform. The observability module does NOT require it.
    # datadog = {
    #   source  = "DataDog/datadog"
    #   version = "~> 3.0"
    # }
  }
}
