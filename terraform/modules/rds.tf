# RDS Aurora Serverless Cluster Module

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
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# RDS Subnet Group
resource "aws_db_subnet_group" "rds" {
  name       = "${var.project_name}-rds-subnet-group"
  description = "Subnet group for RDS cluster"
  
  tags = {
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# RDS Subnets
resource "aws_db_subnet" "rds_subnet_a" {
  count             = 2
  vpc_id           = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 4, "newbit")
  availability_zone = "${var.aws_region}a"
  tags = {
    Name = "${var.project_name}-RDS-Subnet-A"
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

resource "aws_db_subnet" "rds_subnet_b" {
  count             = 2
  vpc_id           = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 4, "newbit")
  availability_zone = "${var.aws_region}b"
  tags = {
    Name = "${var.project_name}-RDS-Subnet-B"
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# VPC for RDS
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  
  tags = {
    Name = "${var.project_name}-VPC"
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}

# Security Group for RDS
resource "aws_security_group" "rds" {
  name        = "${var.project_name}-rds-sg"
  description = "Security group for RDS cluster"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    from_port   = 3306
    to_port     = 3306
    protocol    = "tcp"
    description = "MySQL access"
    security_groups = [aws_db_subnet_group.rds.id]
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    description = "All outbound traffic"
    security_groups = [aws_db_subnet_group.rds.id]
  }
  
  tags = {
    Name = "${var.project_name}-RDS-SG"
    Project     = var.project_name
    Environment  = var.environment
    ManagedBy   = "Terraform"
  }
}
