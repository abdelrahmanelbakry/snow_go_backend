# SNS Module for Push Notifications

variable "project_name" {
  description = "Name prefix for AWS resources"
  type        = string
}

variable "environment" {
  description = "Deployment environment"
  type        = string
}

# SNS Topic for notifications
resource "aws_sns_topic" "notifications" {
  name = "${var.project_name}-notifications"
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# SNS Platform Applications for mobile push notifications
resource "aws_sns_platform_application" "ios" {
  name    = "${var.project_name}-iOS"
  platform = "APNS"
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_sns_platform_application" "android" {
  name    = "${var.project_name}-Android"
  platform = "GCM"
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}
