# ---------------------------------------------------------------------------
# dev environment root
#
# Wires every module for the DEV account. This directory is its own Terraform
# root with its own remote state (see backend.hcl). uat and prod are siblings
# with the same shape but different account selection and sizing.
# ---------------------------------------------------------------------------

locals {
  name_prefix   = var.project
  app_log_group = "/${var.project}/${var.environment}/app"

  tags = {
    Project     = var.project
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

module "networking" {
  source = "../../modules/networking"

  name_prefix    = local.name_prefix
  environment    = var.environment
  vpc_cidr       = var.vpc_cidr
  container_port = var.container_port
  tags           = local.tags
}

module "bedrock_guardrail" {
  source = "../../modules/bedrock_guardrail"

  name_prefix = local.name_prefix
  environment = var.environment
  tags        = local.tags
}

module "secrets" {
  source = "../../modules/secrets"

  name_prefix      = local.name_prefix
  environment      = var.environment
  dd_api_key       = var.dd_api_key
  bedrock_model_id = var.bedrock_model_id
  dd_env           = var.environment
  dd_site          = var.dd_site
  tags             = local.tags
}

module "observability" {
  source = "../../modules/observability"

  name_prefix            = local.name_prefix
  environment            = var.environment
  log_group_names        = [local.app_log_group]
  log_retention_days     = var.log_retention_days
  datadog_aws_account_id = var.datadog_aws_account_id
  datadog_external_id    = var.datadog_external_id
  tags                   = local.tags
}

module "ecs_service" {
  source = "../../modules/ecs_service"

  name_prefix = local.name_prefix
  environment = var.environment
  region      = var.region
  tags        = local.tags

  # Networking
  vpc_id                = module.networking.vpc_id
  public_subnet_ids     = module.networking.public_subnet_ids
  private_subnet_ids    = module.networking.private_subnet_ids
  alb_security_group_id = module.networking.alb_security_group_id
  ecs_security_group_id = module.networking.ecs_security_group_id

  # App / sizing
  container_image            = var.container_image
  container_port             = var.container_port
  cpu                        = var.cpu
  memory                     = var.memory
  desired_count              = var.desired_count
  min_capacity               = var.min_capacity
  max_capacity               = var.max_capacity
  certificate_arn            = var.certificate_arn
  enable_deletion_protection = var.enable_deletion_protection
  enable_datadog_agent       = var.enable_datadog_agent
  log_retention_days         = var.log_retention_days

  # Bedrock (guardrail id/version flow into the app env contract)
  bedrock_model_id  = var.bedrock_model_id
  guardrail_id      = module.bedrock_guardrail.guardrail_id
  guardrail_version = module.bedrock_guardrail.guardrail_version
  guardrail_arn     = module.bedrock_guardrail.guardrail_arn

  # Datadog
  dd_env                = var.environment
  dd_site               = var.dd_site
  dd_api_key_secret_arn = module.secrets.dd_api_key_secret_arn

  # Config / secrets the task may read
  ssm_parameter_arns     = module.secrets.ssm_parameter_arns
  additional_secret_arns = [module.secrets.app_secret_arn]
}
