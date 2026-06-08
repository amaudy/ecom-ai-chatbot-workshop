output "state_bucket" {
  description = "S3 bucket holding Terraform state. Put this in the env backend.hcl `bucket`."
  value       = aws_s3_bucket.state.id
}

output "lock_table" {
  description = "DynamoDB lock table. Put this in the env backend.hcl `dynamodb_table`."
  value       = aws_dynamodb_table.lock.name
}

output "region" {
  description = "Region of the state backend."
  value       = var.region
}
