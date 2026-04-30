variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "device_ids" {
  description = "List of device IDs to create IoT things for"
  type        = list(string)
  default     = ["l1", "l2", "l3", "l4", "l5", "b1", "b2", "b3", "b4", "k1", "k2", "k3", "g1", "g2", "g3"]
}

variable "event_processor_arn" {
  description = "ARN of the Event Processor Lambda function"
  type        = string
}

variable "event_processor_function_name" {
  description = "Function name of the Event Processor Lambda"
  type        = string
}

variable "cert_output_dir" {
  description = "Local directory to write certificate files for the simulator"
  type        = string
  default     = "../../simulator/certs"
}
