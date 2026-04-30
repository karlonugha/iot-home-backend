# ══════════════════════════════════════════════════════════════════════════════
# Root Module – IoT Home Backend
#
# Composes all sub-modules and wires their outputs together.
# ══════════════════════════════════════════════════════════════════════════════

# ── DynamoDB ─────────────────────────────────────────────────────────────────

module "dynamodb" {
  source = "./modules/dynamodb"

  environment  = var.environment
  project_name = var.project_name
}

# ── IAM ──────────────────────────────────────────────────────────────────────

module "iam" {
  source = "./modules/iam"

  environment          = var.environment
  project_name         = var.project_name
  device_table_arn     = module.dynamodb.device_table_arn
  connection_table_arn = module.dynamodb.connection_table_arn
}

# ── API Gateway (created before Lambda so we can pass the WS endpoint) ───────

module "apigateway" {
  source = "./modules/apigateway"

  environment  = var.environment
  project_name = var.project_name

  ws_connect_invoke_arn    = module.lambda.ws_connect_invoke_arn
  ws_disconnect_invoke_arn = module.lambda.ws_disconnect_invoke_arn
  ws_default_invoke_arn    = module.lambda.ws_default_invoke_arn

  ws_connect_function_name    = module.lambda.ws_connect_function_name
  ws_disconnect_function_name = module.lambda.ws_disconnect_function_name
  ws_default_function_name    = module.lambda.ws_default_function_name

  command_handler_invoke_arn    = module.lambda.command_handler_invoke_arn
  command_handler_function_name = module.lambda.command_handler_function_name
}

# ── Lambda ───────────────────────────────────────────────────────────────────

module "lambda" {
  source = "./modules/lambda"

  environment  = var.environment
  project_name = var.project_name

  device_table_name     = module.dynamodb.device_table_name
  connection_table_name = module.dynamodb.connection_table_name
  websocket_endpoint    = module.apigateway.websocket_management_endpoint
  iot_endpoint          = "https://${module.iot.iot_endpoint}"

  event_processor_role_arn = module.iam.event_processor_role_arn
  command_handler_role_arn = module.iam.command_handler_role_arn
  ws_connect_role_arn      = module.iam.ws_connect_role_arn
  ws_disconnect_role_arn   = module.iam.ws_disconnect_role_arn
  ws_default_role_arn      = module.iam.ws_default_role_arn
}

# ── IoT Core ─────────────────────────────────────────────────────────────────

module "iot" {
  source = "./modules/iot"

  environment  = var.environment
  project_name = var.project_name

  event_processor_arn           = module.lambda.event_processor_arn
  event_processor_function_name = module.lambda.event_processor_function_name
}
