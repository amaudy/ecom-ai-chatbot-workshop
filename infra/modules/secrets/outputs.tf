output "dd_api_key_secret_arn" {
  description = "ARN of the Datadog API key secret. Injected into containers as DD_API_KEY."
  value       = aws_secretsmanager_secret.dd_api_key.arn
}

output "app_secret_arn" {
  description = "ARN of the application secrets JSON blob."
  value       = aws_secretsmanager_secret.app.arn
}

output "ssm_parameter_arns" {
  description = "ARNs of the SSM config parameters (used to scope ssm:GetParameter* IAM)."
  value       = [for p in aws_ssm_parameter.config : p.arn]
}

output "ssm_parameter_names" {
  description = "Map of config key -> SSM parameter name."
  value       = { for k, p in aws_ssm_parameter.config : k => p.name }
}

output "ssm_path_prefix" {
  description = "SSM path prefix holding the runtime config parameters."
  value       = "/${local.prefix}/config"
}
