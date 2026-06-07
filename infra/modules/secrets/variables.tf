variable "name_prefix" {
  description = "Project/name prefix (e.g. ecom-chatbot)."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Environment name: dev | uat | prod."
  type        = string
}

variable "dd_api_key" {
  description = "Datadog API key. Seeded as a placeholder; rotate the real value out-of-band (console / CI secret), it is ignored on subsequent applies."
  type        = string
  sensitive   = true
  default     = "REPLACE_WITH_DATADOG_API_KEY"
}

variable "app_secrets" {
  description = "Non-Datadog application secrets, stored as a single JSON secret. Keys/values seeded as placeholders and ignored after creation."
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "bedrock_model_id" {
  description = "Bedrock model id; mirrored to SSM as BEDROCK_MODEL_ID for any non-ECS consumer."
  type        = string
  default     = "anthropic.claude-opus-4-8"
}

variable "dd_env" {
  description = "Datadog environment tag (usually equals environment)."
  type        = string
}

variable "dd_site" {
  description = "Datadog site (e.g. datadoghq.com, ap1.datadoghq.com)."
  type        = string
  default     = "datadoghq.com"
}

variable "dd_service" {
  description = "Datadog service name."
  type        = string
  default     = "ecom-chatbot"
}

variable "dd_llmobs_enabled" {
  description = "Whether Datadog LLM Observability is enabled (string 'true'/'false')."
  type        = string
  default     = "true"
}

variable "dd_llmobs_ml_app" {
  description = "Datadog LLM Observability ML app name."
  type        = string
  default     = "ecom-chatbot"
}

variable "recovery_window_in_days" {
  description = "Secrets Manager recovery window. Set to 0 in dev for immediate deletes."
  type        = number
  default     = 7
}

variable "tags" {
  description = "Tags applied to every resource in this module."
  type        = map(string)
  default     = {}
}
