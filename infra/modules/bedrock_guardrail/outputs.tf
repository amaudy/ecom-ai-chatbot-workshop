output "guardrail_id" {
  description = "Guardrail identifier. Surfaced to the app as BEDROCK_GUARDRAIL_ID."
  value       = aws_bedrock_guardrail.this.guardrail_id
}

output "guardrail_arn" {
  description = "Guardrail ARN. Used to scope the bedrock:ApplyGuardrail IAM permission."
  value       = aws_bedrock_guardrail.this.guardrail_arn
}

output "guardrail_version" {
  description = "Published guardrail version. Surfaced to the app as BEDROCK_GUARDRAIL_VERSION."
  value       = aws_bedrock_guardrail_version.this.version
}
