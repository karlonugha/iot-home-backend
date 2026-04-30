output "event_processor_role_arn" {
  description = "ARN of the Event Processor Lambda IAM role"
  value       = aws_iam_role.event_processor.arn
}

output "command_handler_role_arn" {
  description = "ARN of the Command Handler Lambda IAM role"
  value       = aws_iam_role.command_handler.arn
}

output "ws_connect_role_arn" {
  description = "ARN of the WebSocket Connect Lambda IAM role"
  value       = aws_iam_role.ws_connect.arn
}

output "ws_disconnect_role_arn" {
  description = "ARN of the WebSocket Disconnect Lambda IAM role"
  value       = aws_iam_role.ws_disconnect.arn
}

output "ws_default_role_arn" {
  description = "ARN of the WebSocket Default Lambda IAM role"
  value       = aws_iam_role.ws_default.arn
}
