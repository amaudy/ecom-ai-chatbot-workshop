# ---------------------------------------------------------------------------
# observability
#
# Pure-AWS observability scaffolding for Datadog. Crucially this module does
# NOT require the Datadog Terraform provider to be configured: the only thing
# created is an IAM role that Datadog assumes (plus optional log groups). The
# Datadog-provider resources are shown commented out at the bottom so the
# config stays coherent without DD provider credentials.
#
# Datadog APM, Logs and LLM Observability are delivered by the Datadog agent
# sidecar in the ECS task (see ecs_service module, enable_datadog_agent) using
# the DD_API_KEY secret. This role is for the *AWS integration* (CloudWatch
# metrics, resource metadata, log forwarding permissions).
# ---------------------------------------------------------------------------

data "aws_partition" "current" {}
data "aws_caller_identity" "current" {}

# Optional extra log groups (e.g. an app-level group). The ECS module owns the
# /ecs/<name> group it logs to.
resource "aws_cloudwatch_log_group" "this" {
  for_each = toset(var.log_group_names)

  name              = each.value
  retention_in_days = var.log_retention_days

  tags = var.tags
}

# --- Datadog AWS integration IAM role ------------------------------------
data "aws_iam_policy_document" "datadog_trust" {
  count = var.enable_datadog_integration_role ? 1 : 0

  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = ["arn:${data.aws_partition.current.partition}:iam::${var.datadog_aws_account_id}:root"]
    }

    # The external ID prevents the confused-deputy problem; Datadog generates
    # it when you create the integration in the DD console.
    condition {
      test     = "StringEquals"
      variable = "sts:ExternalId"
      values   = [var.datadog_external_id]
    }
  }
}

data "aws_iam_policy_document" "datadog_read" {
  count = var.enable_datadog_integration_role ? 1 : 0

  # Standard Datadog AWS integration read permissions (trimmed to the common
  # set; extend per https://docs.datadoghq.com/integrations/amazon_web_services/).
  statement {
    sid    = "DatadogAWSIntegrationReadOnly"
    effect = "Allow"
    actions = [
      "cloudwatch:Describe*",
      "cloudwatch:Get*",
      "cloudwatch:List*",
      "ec2:Describe*",
      "ecs:Describe*",
      "ecs:List*",
      "elasticloadbalancing:Describe*",
      "logs:DescribeLogGroups",
      "logs:DescribeLogStreams",
      "logs:FilterLogEvents",
      "logs:GetLogEvents",
      "logs:TestMetricFilter",
      "secretsmanager:GetResourcePolicy",
      "ssm:GetParameter",
      "tag:GetResources",
      "tag:GetTagKeys",
      "tag:GetTagValues",
      "support:DescribeTrustedAdvisor*",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_role" "datadog_integration" {
  count = var.enable_datadog_integration_role ? 1 : 0

  name               = "${var.name_prefix}-${var.environment}-datadog-integration"
  description        = "Role assumed by Datadog for the AWS integration (metrics/metadata/logs)."
  assume_role_policy = data.aws_iam_policy_document.datadog_trust[0].json

  tags = var.tags
}

resource "aws_iam_role_policy" "datadog_integration" {
  count = var.enable_datadog_integration_role ? 1 : 0

  name   = "datadog-aws-integration"
  role   = aws_iam_role.datadog_integration[0].id
  policy = data.aws_iam_policy_document.datadog_read[0].json
}

# ---------------------------------------------------------------------------
# OPTIONAL: Datadog provider resources (kept commented so this module needs no
# DD provider creds). Once you configure the `datadog` provider in the env, you
# can register the integration declaratively instead of clicking in the UI:
#
#   resource "datadog_integration_aws_account" "this" {
#     aws_account_id = data.aws_caller_identity.current.account_id
#     aws_partition  = data.aws_partition.current.partition
#     auth_config {
#       aws_auth_config_role {
#         role_name = aws_iam_role.datadog_integration[0].name
#       }
#     }
#     aws_regions { include_only = ["ap-southeast-1"] }
#     logs_config { ... }
#     metrics_config { ... }
#   }
#
# OPTIONAL: Datadog Forwarder Lambda. As an alternative (or complement) to the
# agent sidecar for log shipping, deploy the Datadog Forwarder Lambda from the
# serverless app repo and subscribe it to the CloudWatch log groups:
#   https://docs.datadoghq.com/logs/guide/forwarder/
# It reads DD_API_KEY from this account's Secrets Manager and pushes logs to DD.
# ---------------------------------------------------------------------------
