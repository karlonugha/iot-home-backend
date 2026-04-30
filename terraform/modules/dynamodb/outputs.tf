output "device_table_name" {
  description = "Name of the Device DynamoDB table"
  value       = aws_dynamodb_table.device_table.name
}

output "device_table_arn" {
  description = "ARN of the Device DynamoDB table"
  value       = aws_dynamodb_table.device_table.arn
}

output "connection_table_name" {
  description = "Name of the Connection DynamoDB table"
  value       = aws_dynamodb_table.connection_table.name
}

output "connection_table_arn" {
  description = "ARN of the Connection DynamoDB table"
  value       = aws_dynamodb_table.connection_table.arn
}
