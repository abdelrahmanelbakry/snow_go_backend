# Secrets Manager Module

variable "project_name" {
  description = "Name prefix for AWS resources"
  type        = string
}

variable "environment" {
  description = "Deployment environment"
  type        = string
}

# Secrets
resource "aws_secretsmanager_secret" "rds_secret" {
  name                    = "/${var.project_name}/${var.environment}/rds-secret"
  description             = "RDS credentials for ${var.project_name} ${var.environment}"
  secret_string          = "RDS_PASSWORD_CHANGE_ME"
  generate_secret_string = false
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_secretsmanager_secret" "jwt_secret" {
  name                    = "/${var.project_name}/${var.environment}/jwt-secret"
  description             = "JWT secret for ${var.project_name} ${var.environment}"
  secret_string          = "JWT_SECRET_CHANGE_ME"
  generate_secret_string = false
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_secretsmanager_secret" "access_key_id" {
  name                    = "/${var.project_name}/${var.environment}/aws-access-key-id"
  description             = "AWS Access Key ID for ${var.project_name} ${var.environment}"
  secret_string          = "AWS_ACCESS_KEY_ID_CHANGE_ME"
  generate_secret_string = false
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_secretsmanager_secret" "secret_access_key" {
  name                    = "/${var.project_name}/${var.environment}/aws-secret-access-key"
  description             = "AWS Secret Access Key for ${var.project_name} ${var.environment}"
  secret_string          = "AWS_SECRET_ACCESS_KEY_CHANGE_ME"
  generate_secret_string = false
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_s3_bucket" "uploads" {
  bucket = var.project_name
  force_destroy = true
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}
