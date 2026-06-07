output "datadog_integration_role_arn" {
  description = "ARN of the IAM role Datadog assumes for the AWS integration (null if disabled)."
  value       = var.enable_datadog_integration_role ? aws_iam_role.datadog_integration[0].arn : null
}

output "log_group_names" {
  description = "Map of created log group name -> ARN."
  value       = { for k, lg in aws_cloudwatch_log_group.this : k => lg.arn }
}
