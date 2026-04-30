output "iot_endpoint" {
  description = "AWS IoT Core data endpoint"
  value       = data.aws_iot_endpoint.data.endpoint_address
}

output "thing_names" {
  description = "List of created IoT thing names"
  value       = [for id in var.device_ids : aws_iot_thing.device[id].name]
}

output "certificate_arns" {
  description = "Map of device ID to certificate ARN"
  value       = { for id in var.device_ids : id => aws_iot_certificate.device[id].arn }
}

output "topic_rule_arn" {
  description = "ARN of the telemetry IoT topic rule"
  value       = aws_iot_topic_rule.telemetry.arn
}
