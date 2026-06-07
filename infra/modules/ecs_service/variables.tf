variable "name_prefix" {
  description = "Project/name prefix (e.g. ecom-chatbot)."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Environment name: dev | uat | prod."
  type        = string
}

variable "region" {
  description = "AWS region (used for AWS_REGION env var and awslogs config)."
  type        = string
  default     = "ap-southeast-1"
}

variable "tags" {
  description = "Tags applied to every resource in this module."
  type        = map(string)
  default     = {}
}

# --- Networking inputs (from the networking module) ----------------------
variable "vpc_id" {
  description = "VPC id."
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnet ids for the ALB."
  type        = list(string)
}

variable "private_subnet_ids" {
  description = "Private subnet ids for the ECS tasks."
  type        = list(string)
}

variable "alb_security_group_id" {
  description = "Security group id for the ALB."
  type        = string
}

variable "ecs_security_group_id" {
  description = "Security group id for the ECS tasks."
  type        = string
}

# --- Container / sizing --------------------------------------------------
variable "container_image" {
  description = "Fully qualified app container image (built by GitLab CI and pushed to ECR)."
  type        = string
}

variable "container_port" {
  description = "Port the app listens on."
  type        = number
  default     = 8080
}

variable "cpu" {
  description = "Task CPU units (Fargate). 512 = 0.5 vCPU."
  type        = number
  default     = 512
}

variable "memory" {
  description = "Task memory in MiB (Fargate)."
  type        = number
  default     = 1024
}

variable "desired_count" {
  description = "Initial desired task count (autoscaling takes over afterwards)."
  type        = number
  default     = 2
}

variable "min_capacity" {
  description = "Autoscaling minimum task count."
  type        = number
  default     = 2
}

variable "max_capacity" {
  description = "Autoscaling maximum task count."
  type        = number
  default     = 6
}

variable "cpu_target_utilization" {
  description = "Target average CPU utilization (%) for target-tracking autoscaling."
  type        = number
  default     = 60
}

variable "health_check_path" {
  description = "ALB target group health check path."
  type        = string
  default     = "/health"
}

variable "log_retention_days" {
  description = "Retention for the ECS CloudWatch log group."
  type        = number
  default     = 30
}

variable "certificate_arn" {
  description = "ACM certificate ARN. If set, an HTTPS:443 listener is created and HTTP:80 redirects to it; if empty, HTTP:80 forwards directly (fine for dev)."
  type        = string
  default     = ""
}

variable "enable_deletion_protection" {
  description = "Enable ALB deletion protection (recommend true in prod)."
  type        = bool
  default     = false
}

# --- Datadog agent sidecar ----------------------------------------------
variable "enable_datadog_agent" {
  description = "Run the Datadog agent as a sidecar (APM + DogStatsD). LLM Observability ships from the app library either way."
  type        = bool
  default     = false
}

variable "datadog_agent_image" {
  description = "Datadog agent image for the sidecar."
  type        = string
  default     = "public.ecr.aws/datadog/agent:latest"
}

# --- App env-var contract (Bedrock + Datadog) ----------------------------
variable "bedrock_model_id" {
  description = "Bedrock model id -> BEDROCK_MODEL_ID."
  type        = string
  default     = "anthropic.claude-opus-4-8"
}

variable "bedrock_model_arns" {
  description = "Override the model ARNs the task may invoke. Empty = derive foundation-model + inference-profile ARNs for this region/account."
  type        = list(string)
  default     = []
}

variable "guardrail_id" {
  description = "Bedrock guardrail id -> BEDROCK_GUARDRAIL_ID."
  type        = string
}

variable "guardrail_version" {
  description = "Bedrock guardrail version -> BEDROCK_GUARDRAIL_VERSION."
  type        = string
}

variable "guardrail_arn" {
  description = "Bedrock guardrail ARN (scopes bedrock:ApplyGuardrail)."
  type        = string
}

variable "dd_env" {
  description = "Datadog environment tag -> DD_ENV."
  type        = string
}

variable "dd_site" {
  description = "Datadog site -> DD_SITE."
  type        = string
  default     = "datadoghq.com"
}

variable "dd_service" {
  description = "Datadog service name -> DD_SERVICE."
  type        = string
  default     = "ecom-chatbot"
}

variable "dd_llmobs_enabled" {
  description = "Datadog LLM Observability toggle -> DD_LLMOBS_ENABLED."
  type        = string
  default     = "true"
}

variable "dd_llmobs_ml_app" {
  description = "Datadog LLM Observability ML app -> DD_LLMOBS_ML_APP."
  type        = string
  default     = "ecom-chatbot"
}

variable "dd_api_key_secret_arn" {
  description = "Secrets Manager ARN holding the Datadog API key -> injected as DD_API_KEY."
  type        = string
}

variable "ssm_parameter_arns" {
  description = "SSM parameter ARNs the task may read (ssm:GetParameter*)."
  type        = list(string)
  default     = []
}

variable "additional_secret_arns" {
  description = "Extra Secrets Manager ARNs the task may read at runtime (e.g. app secrets)."
  type        = list(string)
  default     = []
}

variable "extra_environment" {
  description = "Additional plain (non-secret) environment variables for the app container."
  type        = map(string)
  default     = {}
}
