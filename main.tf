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

variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name prefix for AWS resources"
  type        = string
  default     = "snow-go"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
}

# locals for common values
locals {
  common_tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# RDS Aurora Serverless Cluster
resource "aws_rds_cluster" "main_cluster" {
  engine         = "aurora-mysql"
  engine_mode    = "serverless"
  engine_version = "8.0.mysql_aurora.3.1.0"
  database_name  = "snowgo"
  
  serverlessv2_configuration {
    scaling_configuration {
      auto_pause               = true
      min_capacity               = "2"
      max_capacity               = "32"
      seconds_until_auto_pause     = "300"
    }
  }

  master_username = "snowgo_admin"
  master_password = random_password(20)
  
  skip_final_snapshot = true
  deletion_protection = false
  
  backup_retention_period = 7
  preferred_backup_window = 1
  
  storage_encrypted = true
  
  db_cluster_parameter_group_name {
    name = "custom-aurora-mysql8-0"
  }
  
  apply_immediately = true
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-RDS"
  })
}

# SNS Topic for notifications
resource "aws_sns_topic" "notifications" {
  name = "${var.project_name}-notifications"
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-SNS"
  })
}

# SNS Platform Applications for mobile push notifications
resource "aws_sns_platform_application" "ios" {
  name    = "${var.project_name}-iOS"
  platform = "APNS"
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-SNS-iOS"
  })
}

resource "aws_sns_platform_application" "android" {
  name    = "${var.project_name}-Android"
  platform = "GCM"
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-SNS-Android"
  })
}

# IAM Role for Lambda functions
resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-role"
  assume_role_policy = jsonencode([
    {
      Version = "2012-10-17",
      Statement = [
        {
          Effect = "Allow",
          Principal = {
            Service = "lambda.amazonaws.com"
          },
          Action = [
            "logs:CreateLogGroup",
            "logs:CreateLogStream",
            "rds-data:ExecuteStatement",
            "rds-data:BatchExecuteStatement",
            "rds-data:BeginTransaction",
            "rds-data:CommitTransaction",
            "rds-data:RollbackTransaction",
            "rds-data:ExecuteStatement",
            "sns:Publish"
            "kms:Decrypt"
            "secretsmanager:GetSecretValue"
            "secretsmanager:GetResourcePolicy"
            "secretsmanager:ListSecretVersionIds"
            "secretsmanager:ListSecrets"
          ],
          Resource = "*"
        }
      }
    ]
  )
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-Lambda"
  })
}

# IAM Role for RDS access
resource "aws_iam_role" "rds_role" {
  name = "${var.project_name}-rds-role"
  assume_role_policy = jsonencode([
    {
      Version = "2012-10-17",
      Statement = [
        {
          Effect = "Allow",
          Principal = {
            Service = "rds.amazonaws.com"
          },
          Action = [
            "rds:Connect",
            "rds:CreateCluster",
            "rds:CreateDBCluster",
            "rds:CreateDBInstance",
            "rds:DeleteDBCluster",
            "rds:ModifyDBCluster",
            "rds:RestoreDBClusterFromSnapshot",
            "rds:CreateDBSnapshot",
            "rds:DeleteDBSnapshot",
            "rds:ModifyDBInstance",
            "rds:RebootDBInstance",
            "rds:StopDBInstance",
            "rds:StartDBInstance"
          ],
          Resource = "*"
        }
      }
    ]
  )
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-RDS"
  })
}

# IAM Role for SNS access
resource "aws_iam_role" "sns_role" {
  name = "${var.project_name}-sns-role"
  assume_role_policy = jsonencode([
    {
      Version = "2012-10-17",
      Statement = [
        {
          Effect = "Allow",
          Principal = {
            Service = "sns.amazonaws.com"
          },
          Action = [
            "sns:CreatePlatformEndpoint",
            "sns:CreatePlatformApplication",
            "sns:DeletePlatformEndpoint",
            "sns:DeletePlatformEndpoint",
            "sns:Publish",
            "sns:GetMobilePushEndpointAttributes",
            "sns:GetEndpointAttributes",
            "sns:ListPlatformApplications",
            "sns:ListPlatformEndpoints",
            "sns:SetMobilePushEndpointAttributes",
            "sns:SetEndpointAttributes"
          ],
          Resource = "*"
        }
      }
    ]
  )
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-SNS"
  })
}

# IAM Role for Bedrock access
resource "aws_iam_role" "bedrock_role" {
  name = "${var.project_name}-bedrock-role"
  assume_role_policy = jsonencode([
    {
      Version = "2012-10-17",
      Statement = [
        {
          Effect = "Allow",
          Principal = {
            Service = "bedrock.amazonaws.com"
          },
          Action = [
            "bedrock:InvokeModel"
          ],
          Resource = "*"
        }
      }
    ]
  )
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-Bedrock"
  })
}

# Lambda functions
resource "aws_lambda_function" "jobs_handler" {
  filename         = "jobs.zip"
  function_name   = "jobs_handler"
  role           = aws_iam_role.lambda_role.arn
  handler         = "src/handlers/jobs.lambda_handler"
  runtime         = "python3.9"
  timeout         = 30
  
  environment {
    RDS_CLUSTER_ARN = aws_rds_cluster.main_cluster.arn
    RDS_SECRET_ARN   = aws_secrets_manager.rds_secret.arn
    SNS_TOPIC_ARN    = aws_sns_topic.notifications.arn
    SNS_IOS_PLATFORM_ARN = aws_sns_platform_application.ios.arn
    SNS_ANDROID_PLATFORM_ARN = aws_sns_platform_application.android.arn
    JWT_SECRET         = aws_secrets_manager.jwt_secret.arn
    S3_BUCKET_NAME    = aws_s3_bucket.uploads.bucket_name
    AWS_ACCESS_KEY_ID  = aws_secrets_manager.access_key_id.arn
    AWS_SECRET_ACCESS_KEY = aws_secrets_manager.secret_access_key.arn
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-Jobs"
  })
}

resource "aws_lambda_function" "users_handler" {
  filename         = "users.zip"
  function_name   = "users_handler"
  role           = aws_iam_role.lambda_role.arn
  handler         = "src/handlers/users.lambda_handler"
  runtime         = "python3.9"
  timeout         = 30
  
  environment {
    RDS_CLUSTER_ARN = aws_rds_cluster.main_cluster.arn
    RDS_SECRET_ARN   = aws_secrets_manager.rds_secret.arn
    SNS_TOPIC_ARN    = aws_sns_topic.notifications.arn
    SNS_IOS_PLATFORM_ARN = aws_sns_platform_application.ios.arn
    SNS_ANDROID_PLATFORM_ARN = aws_sns_platform_application.android.arn
    JWT_SECRET         = aws_secrets_manager.jwt_secret.arn
    S3_BUCKET_NAME    = aws_s3_bucket.uploads.bucket_name
    AWS_ACCESS_KEY_ID  = aws_secrets_manager.access_key_id.arn
    AWS_SECRET_ACCESS_KEY = aws_secrets_manager.secret_access_key.arn
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-Users"
  })
}

resource "aws_lambda_function" "notifications_handler" {
  filename         = "notifications.zip"
  function_name   = "notifications_handler"
  role           = aws_iam_role.lambda_role.arn
  handler         = "src/handlers/notifications.lambda_handler"
  runtime         = "python3.9"
  timeout         = 30
  
  environment {
    RDS_CLUSTER_ARN = aws_rds_cluster.main_cluster.arn
    RDS_SECRET_ARN   = aws_secrets_manager.rds_secret.arn
    SNS_TOPIC_ARN    = aws_sns_topic.notifications.arn
    SNS_IOS_PLATFORM_ARN = aws_sns_platform_application.ios.arn
    SNS_ANDROID_PLATFORM_ARN = aws_sns_platform_application.android.arn
    JWT_SECRET         = aws_secrets_manager.jwt_secret.arn
    S3_BUCKET_NAME    = aws_s3_bucket.uploads.bucket_name
    AWS_ACCESS_KEY_ID  = aws_secrets_manager.access_key_id.arn
    AWS_SECRET_ACCESS_KEY = aws_secrets_manager.secret_access_key.arn
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-Notifications"
  })
}

resource "aws_lambda_function" "ai_handler" {
  filename         = "ai.zip"
  function_name   = "ai_handler"
  role           = aws_iam_role.bedrock_role.arn
  handler         = "src/handlers/ai.lambda_handler"
  runtime         = "python3.9"
  timeout         = 60
  
  environment {
    RDS_CLUSTER_ARN = aws_rds_cluster.main_cluster.arn
    RDS_SECRET_ARN   = aws_secrets_manager.rds_secret.arn
    SNS_TOPIC_ARN    = aws_sns_topic.notifications.arn
    SNS_IOS_PLATFORM_ARN = aws_sns_platform_application.ios.arn
    SNS_ANDROID_PLATFORM_ARN = aws_sns_platform_application.android.arn
    JWT_SECRET         = aws_secrets_manager.jwt_secret.arn
    S3_BUCKET_NAME    = aws_s3_bucket.uploads.bucket_name
    AWS_ACCESS_KEY_ID  = aws_secrets_manager.access_key_id.arn
    AWS_SECRET_ACCESS_KEY = aws_secrets_manager.secret_access_key.arn
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-AI"
  })
}

resource "aws_lambda_function" "atomic_handler" {
  filename         = "atomic.zip"
  function_name   = "atomic_handler"
  role           = aws_iam_role.lambda_role.arn
  handler         = "src/handlers/atomic.lambda_handler"
  runtime         = "python3.9"
  timeout         = 30
  
  environment {
    RDS_CLUSTER_ARN = aws_rds_cluster.main_cluster.arn
    RDS_SECRET_ARN   = aws_secrets_manager.rds_secret.arn
    SNS_TOPIC_ARN    = aws_sns_topic.notifications.arn
    SNS_IOS_PLATFORM_ARN = aws_sns_platform_application.ios.arn
    SNS_ANDROID_PLATFORM_ARN = aws_sns_platform_application.android.arn
    JWT_SECRET         = aws_secrets_manager.jwt_secret.arn
    S3_BUCKET_NAME    = aws_s3_bucket.uploads.bucket_name
    AWS_ACCESS_KEY_ID  = aws_secrets_manager.access_key_id.arn
    AWS_SECRET_ACCESS_KEY = aws_secrets_manager.secret_access_key.arn
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-Atomic"
  })
}

# S3 bucket for uploads
resource "aws_s3_bucket" "uploads" {
  bucket = var.project_name
  force_destroy = true
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-S3"
  })
}

# API Gateway
resource "aws_api_gateway_rest_api" "api" {
  name        = "${var.project_name}-api"
  description = "SnowGo Backend API"
  
  endpoint_configuration {
    types = ["REGIONAL"]
  }
  
  resource {
    path = "/{proxy+}"
  }
  
  stage_name = var.environment
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-API"
  })
}

# API Gateway Method
resource "aws_api_gateway_method" "jobs_get" {
  rest_api_id   = aws_api_gateway_rest_api.api.id
  resource_id   = aws_api_gateway_rest_api.api.resource_id
  http_method   = "GET"
  authorization = "NONE"
}

resource "aws_api_gateway_method" "jobs_post" {
  rest_api_id   = aws_api_gateway_rest_api.api.id
  resource_id   = aws_api_gateway_rest_api.api.resource_id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_method" "jobs_put" {
  rest_api_id   = aws_api_gateway_rest_api.api.id
  resource_id   = aws_api_gateway_rest_api.api.resource_id
  http_method   = "PUT"
  authorization = "NONE"
}

resource "aws_api_gateway_method" "jobs_delete" {
  rest_api_id   = aws_api_gateway_rest_api.api.id
  resource_id   = aws_api_gateway_rest_api.api.resource_id
  http_method   = "DELETE"
  authorization = "NONE"
}

resource "aws_api_gateway_method" "jobs_status_post" {
  rest_api_id   = aws_api_gateway_rest_api.api.id
  resource_id   = aws_api_gateway_rest_api.api.resource_id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_method" "jobs_assign_post" {
  rest_api_id   = aws_api_gateway_rest_api.api.id
  resource_id   = aws_api_gateway_rest_api.api.resource_id
  http_method   = "POST"
  authorization = "NONE"
}

# API Gateway Resources
resource "aws_api_gateway_resource" "jobs" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  path_part   = "jobs"
  resource_methods = [
    aws_api_gateway_method.jobs_get.id,
    aws_api_gateway_method.jobs_post.id,
    aws_api_gateway_method.jobs_put.id,
    aws_api_gateway_method.jobs_delete.id,
    aws_api_gateway_method.jobs_status_post.id,
    aws_api_gateway_method.jobs_assign_post.id
  ]
}

resource "aws_api_gateway_resource" "job_by_id" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  path_part   = "{jobId}"
  resource_methods = [
    aws_api_gateway_method.jobs_get.id,
    aws_api_gateway_method.jobs_put.id,
    aws_api_gateway_method.jobs_delete.id
  ]
}

# API Gateway Integration
resource "aws_api_gateway_integration" "jobs_get" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  resource_id = aws_api_gateway_resource.jobs.id
  http_method = aws_api_gateway_method.jobs_get.http_method
  type        = "HTTP_PROXY"
  connection_type = "VPC_LINK"
}

resource "aws_api_gateway_integration" "jobs_post" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  resource_id = aws_api_gateway_resource.jobs.id
  http_method = aws_api_gateway_method.jobs_post.http_method
  type        = "HTTP_PROXY"
  connection_type = "VPC_LINK"
}

resource "aws_api_gateway_integration" "jobs_put" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  resource_id = aws_api_gateway_resource.jobs.id
  http_method = aws_api_gateway_method.jobs_put.http_method
  type        = "HTTP_PROXY"
  connection_type = "VPC_LINK"
}

resource "aws_api_gateway_integration" "jobs_delete" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  resource_id = aws_api_gateway_resource.jobs.id
  http_method = aws_api_gateway_method.jobs_delete.http_method
  type        = "HTTP_PROXY"
  connection_type = "VPC_LINK"
}

resource "aws_api_gateway_integration" "jobs_status_post" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  resource_id = aws_api_gateway_resource.jobs.id
  http_method = aws_api_gateway_method.jobs_status_post.http_method
  type        = "HTTP_PROXY"
  connection_type = "VPC_LINK"
}

resource "aws_api_gateway_integration" "jobs_assign_post" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  resource_id = aws_api_gateway_resource.jobs.id
  http_method = aws_api_gateway_method.jobs_assign_post.http_method
  type        = "HTTP_PROXY"
  connection_type = "VPC_LINK"
}

# API Gateway Deployment
resource "aws_api_gateway_deployment" "api" {
  rest_api_id = aws_api_gateway_rest_api.api.id
  stage_name  = var.environment
  stage_name  = var.environment
  
  triggers = {
    redeployment = true
  }
  
  tags = merge(local.common_tags, {
    Name = "${var.project_name}-API-${var.environment}"
  })
}

# Systems Manager Parameters for secrets
resource "aws_ssm_parameter" "rds_cluster_arn" {
  name  = "/${var.project_name}/${var.environment}/rds-cluster-arn"
  type  = "String"
  value = aws_rds_cluster.main_cluster.arn
  description = "RDS Cluster ARN for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "rds_secret_arn" {
  name  = "/${var.project_name}/${var.environment}/rds-secret-arn"
  type  = "SecureString"
  value = aws_secrets_manager.rds_secret.arn
  description = "RDS Secret ARN for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "sns_topic_arn" {
  name  = "/${var.project_name}/${var.environment}/sns-topic-arn"
  type  = "String"
  value = aws_sns_topic.notifications.arn
  description = "SNS Topic ARN for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "sns_ios_platform_arn" {
  name  = "/${var.project_name}/${var.environment}/sns-ios-platform-arn"
  type  = "String"
  value = aws_sns_platform_application.ios.arn
  description = "SNS iOS Platform ARN for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "sns_android_platform_arn" {
  name  = "/${var.project_name}/${var.environment}/sns-android-platform-arn"
  type  = "String"
  value = aws_sns_platform_application.android.arn
  description = "SNS Android Platform ARN for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "jwt_secret" {
  name  = "/${var.project_name}/${var.environment}/jwt-secret"
  type  = "SecureString"
  value = aws_secrets_manager.jwt_secret.arn
  description = "JWT Secret for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "s3_bucket_name" {
  name  = "/${var.project_name}/${var.environment}/s3-bucket-name"
  type  = "String"
  value = aws_s3_bucket.uploads.bucket_name
  description = "S3 Bucket Name for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "aws_access_key_id" {
  name  = "/${var.project_name}/${var.environment}/aws-access-key-id"
  type  = "String"
  value = aws_secrets_manager.access_key_id.arn
  description = "AWS Access Key ID for ${var.project_name} ${var.environment}"
}

resource "aws_ssm_parameter" "aws_secret_access_key" {
  name  = "/${var.project_name}/${var.environment}/aws-secret-access-key"
  type  = "SecureString"
  value = aws_secrets_manager.secret_access_key.arn
  description = "AWS Secret Access Key for ${var.project_name} ${var.environment}"
}

# Outputs
output "api_gateway_url" {
  description = "API Gateway URL for ${var.project_name} ${var.environment}"
  value       = aws_api_gateway_deployment.api.invoke_url
}

output "rds_cluster_arn" {
  description = "RDS Cluster ARN"
  value       = aws_rds_cluster.main_cluster.arn
}

output "sns_topic_arn" {
  description = "SNS Topic ARN"
  value       = aws_sns_topic.notifications.arn
}

output "s3_bucket_name" {
  description = "S3 Bucket Name"
  value       = aws_s3_bucket.uploads.bucket_name
}
