# ══════════════════════════════════════════════════════════════════════════════
# WebSocket API
# ══════════════════════════════════════════════════════════════════════════════

resource "aws_apigatewayv2_api" "websocket" {
  name                       = "${var.project_name}-${var.environment}-ws"
  protocol_type              = "WEBSOCKET"
  route_selection_expression = "$request.body.action"

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ── WebSocket integrations ───────────────────────────────────────────────────

resource "aws_apigatewayv2_integration" "ws_connect" {
  api_id             = aws_apigatewayv2_api.websocket.id
  integration_type   = "AWS_PROXY"
  integration_uri    = var.ws_connect_invoke_arn
  integration_method = "POST"
}

resource "aws_apigatewayv2_integration" "ws_disconnect" {
  api_id             = aws_apigatewayv2_api.websocket.id
  integration_type   = "AWS_PROXY"
  integration_uri    = var.ws_disconnect_invoke_arn
  integration_method = "POST"
}

resource "aws_apigatewayv2_integration" "ws_default" {
  api_id             = aws_apigatewayv2_api.websocket.id
  integration_type   = "AWS_PROXY"
  integration_uri    = var.ws_default_invoke_arn
  integration_method = "POST"
}

# ── WebSocket routes ─────────────────────────────────────────────────────────

resource "aws_apigatewayv2_route" "ws_connect" {
  api_id    = aws_apigatewayv2_api.websocket.id
  route_key = "$connect"
  target    = "integrations/${aws_apigatewayv2_integration.ws_connect.id}"
}

resource "aws_apigatewayv2_route" "ws_disconnect" {
  api_id    = aws_apigatewayv2_api.websocket.id
  route_key = "$disconnect"
  target    = "integrations/${aws_apigatewayv2_integration.ws_disconnect.id}"
}

resource "aws_apigatewayv2_route" "ws_default" {
  api_id    = aws_apigatewayv2_api.websocket.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.ws_default.id}"
}

# ── WebSocket Lambda permissions ─────────────────────────────────────────────

resource "aws_lambda_permission" "ws_connect" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.ws_connect_function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.websocket.execution_arn}/*/*"
}

resource "aws_lambda_permission" "ws_disconnect" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.ws_disconnect_function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.websocket.execution_arn}/*/*"
}

resource "aws_lambda_permission" "ws_default" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.ws_default_function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.websocket.execution_arn}/*/*"
}

# ── WebSocket deployment and stage ───────────────────────────────────────────

resource "aws_apigatewayv2_stage" "websocket" {
  api_id      = aws_apigatewayv2_api.websocket.id
  name        = var.environment
  auto_deploy = true

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ══════════════════════════════════════════════════════════════════════════════
# REST API (HTTP API via API Gateway v2)
# ══════════════════════════════════════════════════════════════════════════════

resource "aws_apigatewayv2_api" "rest" {
  name          = "${var.project_name}-${var.environment}-rest"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["GET", "POST", "OPTIONS"]
    allow_headers = ["Content-Type", "Authorization"]
    max_age       = 3600
  }

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ── REST integration (single Lambda handles all routes) ──────────────────────

resource "aws_apigatewayv2_integration" "command_handler" {
  api_id                 = aws_apigatewayv2_api.rest.id
  integration_type       = "AWS_PROXY"
  integration_uri        = var.command_handler_invoke_arn
  integration_method     = "POST"
  payload_format_version = "1.0"
}

# ── REST routes ──────────────────────────────────────────────────────────────

resource "aws_apigatewayv2_route" "get_devices" {
  api_id    = aws_apigatewayv2_api.rest.id
  route_key = "GET /devices"
  target    = "integrations/${aws_apigatewayv2_integration.command_handler.id}"
}

resource "aws_apigatewayv2_route" "get_device" {
  api_id    = aws_apigatewayv2_api.rest.id
  route_key = "GET /devices/{deviceId}"
  target    = "integrations/${aws_apigatewayv2_integration.command_handler.id}"
}

resource "aws_apigatewayv2_route" "post_command" {
  api_id    = aws_apigatewayv2_api.rest.id
  route_key = "POST /devices/{deviceId}/command"
  target    = "integrations/${aws_apigatewayv2_integration.command_handler.id}"
}

# ── REST Lambda permission ───────────────────────────────────────────────────

resource "aws_lambda_permission" "rest_api" {
  statement_id  = "AllowHTTPAPIInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.command_handler_function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.rest.execution_arn}/*/*"
}

# ── REST deployment and stage ────────────────────────────────────────────────

resource "aws_apigatewayv2_stage" "rest" {
  api_id      = aws_apigatewayv2_api.rest.id
  name        = var.environment
  auto_deploy = true

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ── Data sources ─────────────────────────────────────────────────────────────

data "aws_region" "current" {}
