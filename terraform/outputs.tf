output "websocket_api_url" {
  description = "WebSocket API URL for dashboard connections"
  value       = module.apigateway.websocket_url
}

output "rest_api_url" {
  description = "REST API URL for device queries and commands"
  value       = module.apigateway.rest_api_url
}

output "iot_endpoint" {
  description = "AWS IoT Core data endpoint for MQTT connections"
  value       = module.iot.iot_endpoint
}
