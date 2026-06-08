output "alb_dns_name" {
  description = "Public ALB DNS name for the chatbot service."
  value       = module.ecs_service.alb_dns_name
}

output "ecs_cluster_name" {
  description = "ECS cluster name."
  value       = module.ecs_service.cluster_name
}

output "ecs_service_name" {
  description = "ECS service name."
  value       = module.ecs_service.service_name
}

# These two are the values the app consumes as BEDROCK_GUARDRAIL_ID /
# BEDROCK_GUARDRAIL_VERSION (already injected into the task env, also exported
# here for CI / cross-stack reference).
output "bedrock_guardrail_id" {
  description = "Guardrail id -> app BEDROCK_GUARDRAIL_ID."
  value       = module.bedrock_guardrail.guardrail_id
}

output "bedrock_guardrail_version" {
  description = "Guardrail version -> app BEDROCK_GUARDRAIL_VERSION."
  value       = module.bedrock_guardrail.guardrail_version
}

output "bedrock_guardrail_arn" {
  description = "Guardrail ARN."
  value       = module.bedrock_guardrail.guardrail_arn
}

output "dd_api_key_secret_arn" {
  description = "Secrets Manager ARN of the Datadog API key."
  value       = module.secrets.dd_api_key_secret_arn
}

output "datadog_integration_role_arn" {
  description = "IAM role ARN for the Datadog AWS integration."
  value       = module.observability.datadog_integration_role_arn
}

output "task_role_arn" {
  description = "ECS task role ARN (Bedrock + secrets access)."
  value       = module.ecs_service.task_role_arn
}
