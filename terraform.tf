# Terraform configuration for SnowGo backend

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

provider "aws" {
  region = var.aws_region
}

# Backend modules
module "rds" {
  source = "./modules/rds"
  version = "1.0.0"
}

module "sns" {
  source = "./modules/sns"
  version = "1.0.0"
}

module "lambda" {
  source = "./modules/lambda"
  version = "1.0.0"
}

module "api_gateway" {
  source = "./modules/api_gateway"
  version = "1.0.0"
}

module "secrets" {
  source = "./modules/secrets"
  version = "1.0.0"
}

# Local values for development
locals {
  environment = var.environment
  
  # Common tags for all resources
  common_tags = {
    Project     = var.project_name
    Environment  = local.environment
    ManagedBy   = "Terraform"
  }
}
