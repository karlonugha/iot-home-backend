# ── Lambda deployment packages ────────────────────────────────────────────────
#
# Each Lambda function is packaged as a zip of its source directory.
# The shared/ module is included alongside each handler via a multi-source
# archive so that `from shared.models import ...` works at runtime.

data "archive_file" "event_processor" {
  type        = "zip"
  output_path = "${path.module}/packages/event_processor.zip"

  source {
    content  = file("${var.lambda_source_path}/event_processor/handler.py")
    filename = "handler.py"
  }

  source {
    content  = file("${var.lambda_source_path}/shared/__init__.py")
    filename = "shared/__init__.py"
  }

  source {
    content  = file("${var.lambda_source_path}/shared/models.py")
    filename = "shared/models.py"
  }
}

data "archive_file" "command_handler" {
  type        = "zip"
  output_path = "${path.module}/packages/command_handler.zip"

  source {
    content  = file("${var.lambda_source_path}/command_handler/handler.py")
    filename = "handler.py"
  }

  source {
    content  = file("${var.lambda_source_path}/shared/__init__.py")
    filename = "shared/__init__.py"
  }

  source {
    content  = file("${var.lambda_source_path}/shared/models.py")
    filename = "shared/models.py"
  }
}

data "archive_file" "ws_connect" {
  type        = "zip"
  output_path = "${path.module}/packages/ws_connect.zip"

  source {
    content  = file("${var.lambda_source_path}/ws_connect/handler.py")
    filename = "handler.py"
  }
}

data "archive_file" "ws_disconnect" {
  type        = "zip"
  output_path = "${path.module}/packages/ws_disconnect.zip"

  source {
    content  = file("${var.lambda_source_path}/ws_disconnect/handler.py")
    filename = "handler.py"
  }
}

data "archive_file" "ws_default" {
  type        = "zip"
  output_path = "${path.module}/packages/ws_default.zip"

  source {
    content  = file("${var.lambda_source_path}/ws_default/handler.py")
    filename = "handler.py"
  }
}

# ── CloudWatch Log Groups ────────────────────────────────────────────────────

resource "aws_cloudwatch_log_group" "event_processor" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-event-processor"
  retention_in_days = 14

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_cloudwatch_log_group" "command_handler" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-command-handler"
  retention_in_days = 14

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_cloudwatch_log_group" "ws_connect" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-ws-connect"
  retention_in_days = 14

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_cloudwatch_log_group" "ws_disconnect" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-ws-disconnect"
  retention_in_days = 14

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_cloudwatch_log_group" "ws_default" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-ws-default"
  retention_in_days = 14

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ── Lambda Functions ─────────────────────────────────────────────────────────

resource "aws_lambda_function" "event_processor" {
  function_name    = "${var.project_name}-${var.environment}-event-processor"
  role             = var.event_processor_role_arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  memory_size      = 128
  timeout          = 30
  filename         = data.archive_file.event_processor.output_path
  source_code_hash = data.archive_file.event_processor.output_base64sha256

  environment {
    variables = {
      DEVICE_TABLE_NAME     = var.device_table_name
      CONNECTION_TABLE_NAME = var.connection_table_name
      WEBSOCKET_ENDPOINT    = var.websocket_endpoint
    }
  }

  depends_on = [aws_cloudwatch_log_group.event_processor]

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_lambda_function" "command_handler" {
  function_name    = "${var.project_name}-${var.environment}-command-handler"
  role             = var.command_handler_role_arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  memory_size      = 128
  timeout          = 30
  filename         = data.archive_file.command_handler.output_path
  source_code_hash = data.archive_file.command_handler.output_base64sha256

  environment {
    variables = {
      DEVICE_TABLE_NAME = var.device_table_name
      IOT_ENDPOINT      = var.iot_endpoint
    }
  }

  depends_on = [aws_cloudwatch_log_group.command_handler]

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_lambda_function" "ws_connect" {
  function_name    = "${var.project_name}-${var.environment}-ws-connect"
  role             = var.ws_connect_role_arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  memory_size      = 128
  timeout          = 30
  filename         = data.archive_file.ws_connect.output_path
  source_code_hash = data.archive_file.ws_connect.output_base64sha256

  environment {
    variables = {
      CONNECTION_TABLE_NAME = var.connection_table_name
    }
  }

  depends_on = [aws_cloudwatch_log_group.ws_connect]

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_lambda_function" "ws_disconnect" {
  function_name    = "${var.project_name}-${var.environment}-ws-disconnect"
  role             = var.ws_disconnect_role_arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  memory_size      = 128
  timeout          = 30
  filename         = data.archive_file.ws_disconnect.output_path
  source_code_hash = data.archive_file.ws_disconnect.output_base64sha256

  environment {
    variables = {
      CONNECTION_TABLE_NAME = var.connection_table_name
    }
  }

  depends_on = [aws_cloudwatch_log_group.ws_disconnect]

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_lambda_function" "ws_default" {
  function_name    = "${var.project_name}-${var.environment}-ws-default"
  role             = var.ws_default_role_arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  memory_size      = 128
  timeout          = 30
  filename         = data.archive_file.ws_default.output_path
  source_code_hash = data.archive_file.ws_default.output_base64sha256

  depends_on = [aws_cloudwatch_log_group.ws_default]

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}
