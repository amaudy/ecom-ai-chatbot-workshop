# ---------------------------------------------------------------------------
# bedrock_guardrail
#
# Amazon Bedrock Guardrail for the e-commerce chatbot. Encodes:
#   * PDPA-style PII handling (anonymise identifiers, block card numbers)
#   * Off-topic / non-commerce topic denial
#   * Standard content filters (hate, insults, sexual, violence, misconduct,
#     prompt-injection)
#
# NOTE on model access: the guardrail is fully Terraform-managed, but *model
# access itself* (e.g. Anthropic Claude on Bedrock) is request-gated in the
# AWS console under "Bedrock > Model access" and cannot be granted via
# Terraform. Request access once per account/region before the app can invoke
# the model. The IAM that allows InvokeModel/ApplyGuardrail lives in the
# ecs_service module.
# ---------------------------------------------------------------------------

resource "aws_bedrock_guardrail" "this" {
  name                      = "${var.name_prefix}-${var.environment}-guardrail"
  description               = var.description
  blocked_input_messaging   = var.blocked_input_messaging
  blocked_outputs_messaging = var.blocked_outputs_messaging

  # --- PDPA: sensitive information (PII) handling ------------------------
  sensitive_information_policy_config {
    dynamic "pii_entities_config" {
      for_each = var.pii_entities
      content {
        type   = pii_entities_config.value.type
        action = pii_entities_config.value.action
      }
    }

    # Example custom regex: a Thai national ID (13 digits). Detected values
    # are anonymised. Adjust/remove to fit your data.
    regexes_config {
      name        = "thai-national-id"
      description = "Thai national ID number (13 digits)."
      pattern     = "\\b\\d{13}\\b"
      action      = "ANONYMIZE"
    }
  }

  # --- Off-topic / non-commerce denial ----------------------------------
  topic_policy_config {
    dynamic "topics_config" {
      for_each = var.denied_topics
      content {
        name       = topics_config.value.name
        definition = topics_config.value.definition
        examples   = topics_config.value.examples
        type       = "DENY"
      }
    }
  }

  # --- Content filters ---------------------------------------------------
  content_policy_config {
    dynamic "filters_config" {
      for_each = var.content_filters
      content {
        type            = filters_config.value.type
        input_strength  = filters_config.value.input_strength
        output_strength = filters_config.value.output_strength
      }
    }
  }

  # --- Managed profanity list (optional) --------------------------------
  dynamic "word_policy_config" {
    for_each = var.enable_managed_word_lists ? [1] : []
    content {
      managed_word_lists_config {
        type = "PROFANITY"
      }
    }
  }

  tags = var.tags
}

# Publishing an immutable version. The app pins to this version via
# BEDROCK_GUARDRAIL_VERSION so behaviour does not drift mid-deploy. Bump by
# letting Terraform create a new version when the guardrail changes.
resource "aws_bedrock_guardrail_version" "this" {
  guardrail_arn = aws_bedrock_guardrail.this.guardrail_arn
  description   = "Published by Terraform for ${var.environment}."
}
