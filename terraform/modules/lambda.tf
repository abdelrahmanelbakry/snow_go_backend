# Lambda Functions Module

variable "project_name" {
  description = "Name prefix for AWS resources"
  type        = string
}

variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
}

# IAM role for Lambda functions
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
            "sns:Publish",
            "kms:Decrypt",
            "secretsmanager:GetSecretValue",
            "secretsmanager:GetResourcePolicy",
            "secretsmanager:ListSecretVersionIds",
            "secretsmanager:ListSecrets"
          ],
          Resource = "*"
        }
      }
    ]
  )
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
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
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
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
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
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
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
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
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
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
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}
