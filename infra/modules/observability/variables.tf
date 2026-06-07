variable "name_prefix" {
  description = "Project/name prefix (e.g. ecom-chatbot)."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Environment name: dev | uat | prod."
  type        = string
}

variable "log_group_names" {
  description = "Additional CloudWatch log group names to create (the ECS module creates its own /ecs/<name> group)."
  type        = list(string)
  default     = []
}

variable "log_retention_days" {
  description = "Retention for the log groups created here."
  type        = number
  default     = 30
}

variable "enable_datadog_integration_role" {
  description = "Create the AWS-side IAM role that Datadog assumes for AWS metric/log collection."
  type        = bool
  default     = true
}

variable "datadog_aws_account_id" {
  description = "Datadog's AWS account id that assumes the integration role. 464622532012 for the US1 site; confirm for your DD site."
  type        = string
  default     = "464622532012"
}

variable "datadog_external_id" {
  description = "External ID that Datadog generates when you add the AWS integration. Required to scope the trust. Set via tfvars."
  type        = string
  default     = "REPLACE_WITH_DATADOG_EXTERNAL_ID"
}

variable "tags" {
  description = "Tags applied to every resource in this module."
  type        = map(string)
  default     = {}
}
