variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "device_table_arn" {
  description = "ARN of the Device DynamoDB table"
  type        = string
}

variable "connection_table_arn" {
  description = "ARN of the Connection DynamoDB table"
  type        = string
}
