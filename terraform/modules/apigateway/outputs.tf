output "websocket_api_id" {
  description = "ID of the WebSocket API"
  value       = aws_apigatewayv2_api.websocket.id
}

output "websocket_api_endpoint" {
  description = "WebSocket API endpoint URL"
  value       = aws_apigatewayv2_api.websocket.api_endpoint
}

output "websocket_url" {
  description = "Full WebSocket URL including stage"
  value       = "${aws_apigatewayv2_api.websocket.api_endpoint}/${aws_apigatewayv2_stage.websocket.name}"
}

output "websocket_management_endpoint" {
  description = "WebSocket management endpoint for post_to_connection calls"
  value       = "https://${aws_apigatewayv2_api.websocket.id}.execute-api.${data.aws_region.current.name}.amazonaws.com/${aws_apigatewayv2_stage.websocket.name}"
}

output "rest_api_id" {
  description = "ID of the REST (HTTP) API"
  value       = aws_apigatewayv2_api.rest.id
}

output "rest_api_url" {
  description = "REST API URL including stage"
  value       = "${aws_apigatewayv2_api.rest.api_endpoint}/${aws_apigatewayv2_stage.rest.name}"
}
