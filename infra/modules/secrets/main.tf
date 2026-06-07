# ---------------------------------------------------------------------------
# secrets
#
# Two stores, one per account:
#   * Secrets Manager  -> sensitive values (Datadog API key, app secrets)
#   * SSM Parameter Store -> non-sensitive runtime config (model id, DD_* tags)
#
# Secret *values* are seeded as placeholders and then ignored (lifecycle
# ignore_changes) so the real values can be rotated by a human or CI without
# Terraform fighting the change. Terraform owns the secret container, not the
# secret material.
# ---------------------------------------------------------------------------

locals {
  prefix = "${var.name_prefix}/${var.environment}"
}

# --- Datadog API key ------------------------------------------------------
resource "aws_secretsmanager_secret" "dd_api_key" {
  name                    = "${local.prefix}/datadog/api-key"
  description             = "Datadog API key for the agent sidecar and LLM Observability."
  recovery_window_in_days = var.recovery_window_in_days

  tags = var.tags
}

resource "aws_secretsmanager_secret_version" "dd_api_key" {
  secret_id     = aws_secretsmanager_secret.dd_api_key.id
  secret_string = var.dd_api_key

  lifecycle {
    ignore_changes = [secret_string]
  }
}

# --- Application secrets (JSON blob) -------------------------------------
resource "aws_secretsmanager_secret" "app" {
  name                    = "${local.prefix}/app"
  description             = "Application secrets for the e-commerce chatbot (JSON)."
  recovery_window_in_days = var.recovery_window_in_days

  tags = var.tags
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id     = aws_secretsmanager_secret.app.id
  secret_string = jsonencode(var.app_secrets)

  lifecycle {
    ignore_changes = [secret_string]
  }
}

# --- Non-sensitive runtime config in SSM Parameter Store -----------------
# These mirror the env-var contract so non-ECS consumers (Lambdas, scripts,
# the GitLab pipeline) can read the same source of truth.
locals {
  ssm_params = {
    BEDROCK_MODEL_ID  = var.bedrock_model_id
    DD_ENV            = var.dd_env
    DD_SITE           = var.dd_site
    DD_SERVICE        = var.dd_service
    DD_LLMOBS_ENABLED = var.dd_llmobs_enabled
    DD_LLMOBS_ML_APP  = var.dd_llmobs_ml_app
  }
}

resource "aws_ssm_parameter" "config" {
  for_each = local.ssm_params

  name        = "/${local.prefix}/config/${each.key}"
  description = "Runtime config: ${each.key}"
  type        = "String"
  value       = each.value
  tier        = "Standard"

  tags = var.tags
}
