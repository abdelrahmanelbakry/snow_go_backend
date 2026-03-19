# Terraform outputs for SnowGo backend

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

output "api_gateway_url" {
  description = "API Gateway URL"
  value       = aws_api_gateway_deployment.api.invoke_url
}
