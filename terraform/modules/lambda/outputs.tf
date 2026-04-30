output "event_processor_function_name" {
  description = "Name of the Event Processor Lambda function"
  value       = aws_lambda_function.event_processor.function_name
}

output "event_processor_arn" {
  description = "ARN of the Event Processor Lambda function"
  value       = aws_lambda_function.event_processor.arn
}

output "event_processor_invoke_arn" {
  description = "Invoke ARN of the Event Processor Lambda function"
  value       = aws_lambda_function.event_processor.invoke_arn
}

output "command_handler_function_name" {
  description = "Name of the Command Handler Lambda function"
  value       = aws_lambda_function.command_handler.function_name
}

output "command_handler_arn" {
  description = "ARN of the Command Handler Lambda function"
  value       = aws_lambda_function.command_handler.arn
}

output "command_handler_invoke_arn" {
  description = "Invoke ARN of the Command Handler Lambda function"
  value       = aws_lambda_function.command_handler.invoke_arn
}

output "ws_connect_function_name" {
  description = "Name of the WebSocket Connect Lambda function"
  value       = aws_lambda_function.ws_connect.function_name
}

output "ws_connect_arn" {
  description = "ARN of the WebSocket Connect Lambda function"
  value       = aws_lambda_function.ws_connect.arn
}

output "ws_connect_invoke_arn" {
  description = "Invoke ARN of the WebSocket Connect Lambda function"
  value       = aws_lambda_function.ws_connect.invoke_arn
}

output "ws_disconnect_function_name" {
  description = "Name of the WebSocket Disconnect Lambda function"
  value       = aws_lambda_function.ws_disconnect.function_name
}

output "ws_disconnect_arn" {
  description = "ARN of the WebSocket Disconnect Lambda function"
  value       = aws_lambda_function.ws_disconnect.arn
}

output "ws_disconnect_invoke_arn" {
  description = "Invoke ARN of the WebSocket Disconnect Lambda function"
  value       = aws_lambda_function.ws_disconnect.invoke_arn
}

output "ws_default_function_name" {
  description = "Name of the WebSocket Default Lambda function"
  value       = aws_lambda_function.ws_default.function_name
}

output "ws_default_arn" {
  description = "ARN of the WebSocket Default Lambda function"
  value       = aws_lambda_function.ws_default.arn
}

output "ws_default_invoke_arn" {
  description = "Invoke ARN of the WebSocket Default Lambda function"
  value       = aws_lambda_function.ws_default.invoke_arn
}
