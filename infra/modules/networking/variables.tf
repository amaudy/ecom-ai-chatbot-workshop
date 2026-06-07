variable "name_prefix" {
  description = "Project/name prefix for all resources (e.g. ecom-chatbot)."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Environment name: dev | uat | prod."
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC."
  type        = string
  default     = "10.20.0.0/16"
}

variable "az_count" {
  description = "Number of Availability Zones to span (2 is plenty for a 5-person team)."
  type        = number
  default     = 2
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for the public subnets. Must contain at least az_count entries."
  type        = list(string)
  default     = ["10.20.0.0/24", "10.20.1.0/24"]
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for the private subnets (ECS tasks live here). Must contain at least az_count entries."
  type        = list(string)
  default     = ["10.20.10.0/24", "10.20.11.0/24"]
}

variable "single_nat_gateway" {
  description = "Use a single shared NAT gateway (cheaper, fine for dev/uat) instead of one per AZ."
  type        = bool
  default     = true
}

variable "container_port" {
  description = "Port the app container listens on; used to scope the ECS security group ingress."
  type        = number
  default     = 8080
}

variable "tags" {
  description = "Tags applied to every resource in this module."
  type        = map(string)
  default     = {}
}
