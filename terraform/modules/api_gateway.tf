# API Gateway Module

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
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# API Gateway Methods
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
  
  triggers = {
    redeployment = true
  }
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}
