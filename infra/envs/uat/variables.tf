# uat env variable surface. Differs from dev mainly in: account selection,
# slightly larger sizing, longer log retention. Same module wiring.

variable "project" {
  description = "Project / name prefix."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Environment name."
  type        = string
  default     = "uat"
}

variable "region" {
  description = "AWS region."
  type        = string
  default     = "ap-southeast-1"
}

# --- Account selection (set ONE) -----------------------------------------
variable "aws_profile" {
  description = "Named AWS CLI profile for the uat account."
  type        = string
  default     = ""
}

variable "assume_role_arn" {
  description = "Role ARN to assume in the uat account."
  type        = string
  default     = ""
}

# --- Networking ----------------------------------------------------------
variable "vpc_cidr" {
  description = "VPC CIDR for this env (distinct per account to ease future peering)."
  type        = string
  default     = "10.21.0.0/16"
}

variable "container_port" {
  description = "Port the app container listens on."
  type        = number
  default     = 8080
}

# --- App / sizing (a notch larger than dev) ------------------------------
variable "container_image" {
  description = "App container image."
  type        = string
  default     = "public.ecr.aws/docker/library/nginx:latest" # placeholder; CI sets the real ECR image
}

variable "cpu" {
  description = "Task CPU units."
  type        = number
  default     = 512
}

variable "memory" {
  description = "Task memory (MiB)."
  type        = number
  default     = 1024
}

variable "desired_count" {
  description = "Initial desired task count."
  type        = number
  default     = 2
}

variable "min_capacity" {
  description = "Autoscaling minimum."
  type        = number
  default     = 2
}

variable "max_capacity" {
  description = "Autoscaling maximum."
  type        = number
  default     = 4
}

variable "certificate_arn" {
  description = "ACM cert ARN for HTTPS (recommended in uat)."
  type        = string
  default     = ""
}

variable "enable_deletion_protection" {
  description = "ALB deletion protection."
  type        = bool
  default     = false
}

variable "enable_datadog_agent" {
  description = "Run the Datadog agent sidecar."
  type        = bool
  default     = true
}

variable "log_retention_days" {
  description = "CloudWatch log retention."
  type        = number
  default     = 30
}

# --- Bedrock -------------------------------------------------------------
variable "bedrock_model_id" {
  description = "Bedrock model id. Request access in the console first."
  type        = string
  default     = "anthropic.claude-opus-4-8"
}

# --- Datadog -------------------------------------------------------------
variable "dd_site" {
  description = "Datadog site."
  type        = string
  default     = "datadoghq.com"
}

variable "dd_api_key" {
  description = "Datadog API key (seeded into Secrets Manager; rotate out-of-band)."
  type        = string
  sensitive   = true
  default     = "REPLACE_WITH_DATADOG_API_KEY"
}

variable "datadog_aws_account_id" {
  description = "Datadog's AWS account id for the integration role."
  type        = string
  default     = "464622532012"
}

variable "datadog_external_id" {
  description = "Datadog-generated external ID for the integration trust."
  type        = string
  default     = "REPLACE_WITH_DATADOG_EXTERNAL_ID"
}
