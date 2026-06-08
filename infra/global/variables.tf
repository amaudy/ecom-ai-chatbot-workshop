variable "project" {
  description = "Project / name prefix."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Which env's state backend this bootstrap creates (dev | uat | prod). Run once per account."
  type        = string
}

variable "region" {
  description = "Region for the state bucket and lock table."
  type        = string
  default     = "ap-southeast-1"
}

variable "aws_profile" {
  description = "AWS CLI profile for the target account. Leave empty if using assume_role_arn."
  type        = string
  default     = ""
}

variable "assume_role_arn" {
  description = "Role ARN to assume in the target account. Leave empty if using aws_profile."
  type        = string
  default     = ""
}

variable "state_bucket_name" {
  description = "Globally-unique S3 bucket name for Terraform state. Defaults to ecom-chatbot-tfstate-<env>."
  type        = string
  default     = ""
}

variable "lock_table_name" {
  description = "DynamoDB table name for state locking. Defaults to ecom-chatbot-tflock-<env>."
  type        = string
  default     = ""
}

variable "tags" {
  description = "Extra tags."
  type        = map(string)
  default     = {}
}
