variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "ws_connect_invoke_arn" {
  description = "Invoke ARN of the WebSocket Connect Lambda"
  type        = string
}

variable "ws_disconnect_invoke_arn" {
  description = "Invoke ARN of the WebSocket Disconnect Lambda"
  type        = string
}

variable "ws_default_invoke_arn" {
  description = "Invoke ARN of the WebSocket Default Lambda"
  type        = string
}

variable "ws_connect_function_name" {
  description = "Function name of the WebSocket Connect Lambda"
  type        = string
}

variable "ws_disconnect_function_name" {
  description = "Function name of the WebSocket Disconnect Lambda"
  type        = string
}

variable "ws_default_function_name" {
  description = "Function name of the WebSocket Default Lambda"
  type        = string
}

variable "command_handler_invoke_arn" {
  description = "Invoke ARN of the Command Handler Lambda"
  type        = string
}

variable "command_handler_function_name" {
  description = "Function name of the Command Handler Lambda"
  type        = string
}
