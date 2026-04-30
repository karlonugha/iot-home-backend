variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "device_table_name" {
  description = "Name of the Device DynamoDB table"
  type        = string
}

variable "connection_table_name" {
  description = "Name of the Connection DynamoDB table"
  type        = string
}

variable "websocket_endpoint" {
  description = "WebSocket API management endpoint URL"
  type        = string
  default     = ""
}

variable "iot_endpoint" {
  description = "AWS IoT Core data endpoint URL"
  type        = string
  default     = ""
}

variable "event_processor_role_arn" {
  description = "IAM role ARN for the Event Processor Lambda"
  type        = string
}

variable "command_handler_role_arn" {
  description = "IAM role ARN for the Command Handler Lambda"
  type        = string
}

variable "ws_connect_role_arn" {
  description = "IAM role ARN for the WebSocket Connect Lambda"
  type        = string
}

variable "ws_disconnect_role_arn" {
  description = "IAM role ARN for the WebSocket Disconnect Lambda"
  type        = string
}

variable "ws_default_role_arn" {
  description = "IAM role ARN for the WebSocket Default Lambda"
  type        = string
}

variable "lambda_source_path" {
  description = "Relative path to the lambda source directory"
  type        = string
  default     = "../../lambda"
}
