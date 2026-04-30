# ── Shared assume-role policy for Lambda ──────────────────────────────────────

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# ── Event Processor Lambda Role ──────────────────────────────────────────────

resource "aws_iam_role" "event_processor" {
  name               = "${var.project_name}-${var.environment}-event-processor"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

data "aws_iam_policy_document" "event_processor" {
  # DynamoDB read/write on both tables
  statement {
    effect = "Allow"
    actions = [
      "dynamodb:PutItem",
      "dynamodb:UpdateItem",
      "dynamodb:GetItem",
      "dynamodb:Scan",
      "dynamodb:DeleteItem",
    ]
    resources = [
      var.device_table_arn,
      var.connection_table_arn,
    ]
  }

  # API Gateway Management API for WebSocket broadcasts
  statement {
    effect    = "Allow"
    actions   = ["execute-api:ManageConnections"]
    resources = ["arn:aws:execute-api:*:*:*/@connections/*"]
  }

  # CloudWatch Logs
  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }
}

resource "aws_iam_role_policy" "event_processor" {
  name   = "${var.project_name}-${var.environment}-event-processor"
  role   = aws_iam_role.event_processor.id
  policy = data.aws_iam_policy_document.event_processor.json
}

# ── Command Lambda Role ──────────────────────────────────────────────────────

resource "aws_iam_role" "command_handler" {
  name               = "${var.project_name}-${var.environment}-command-handler"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

data "aws_iam_policy_document" "command_handler" {
  # DynamoDB read on Device_Table
  statement {
    effect = "Allow"
    actions = [
      "dynamodb:GetItem",
      "dynamodb:Scan",
    ]
    resources = [var.device_table_arn]
  }

  # IoT Data Plane publish
  statement {
    effect    = "Allow"
    actions   = ["iot:Publish"]
    resources = ["arn:aws:iot:*:*:topic/home/devices/*"]
  }

  # CloudWatch Logs
  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }
}

resource "aws_iam_role_policy" "command_handler" {
  name   = "${var.project_name}-${var.environment}-command-handler"
  role   = aws_iam_role.command_handler.id
  policy = data.aws_iam_policy_document.command_handler.json
}

# ── WebSocket Connect Lambda Role ────────────────────────────────────────────

resource "aws_iam_role" "ws_connect" {
  name               = "${var.project_name}-${var.environment}-ws-connect"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

data "aws_iam_policy_document" "ws_connect" {
  statement {
    effect = "Allow"
    actions = [
      "dynamodb:PutItem",
      "dynamodb:GetItem",
      "dynamodb:DeleteItem",
    ]
    resources = [var.connection_table_arn]
  }

  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }
}

resource "aws_iam_role_policy" "ws_connect" {
  name   = "${var.project_name}-${var.environment}-ws-connect"
  role   = aws_iam_role.ws_connect.id
  policy = data.aws_iam_policy_document.ws_connect.json
}

# ── WebSocket Disconnect Lambda Role ─────────────────────────────────────────

resource "aws_iam_role" "ws_disconnect" {
  name               = "${var.project_name}-${var.environment}-ws-disconnect"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

data "aws_iam_policy_document" "ws_disconnect" {
  statement {
    effect = "Allow"
    actions = [
      "dynamodb:PutItem",
      "dynamodb:GetItem",
      "dynamodb:DeleteItem",
    ]
    resources = [var.connection_table_arn]
  }

  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }
}

resource "aws_iam_role_policy" "ws_disconnect" {
  name   = "${var.project_name}-${var.environment}-ws-disconnect"
  role   = aws_iam_role.ws_disconnect.id
  policy = data.aws_iam_policy_document.ws_disconnect.json
}

# ── WebSocket Default Lambda Role ────────────────────────────────────────────

resource "aws_iam_role" "ws_default" {
  name               = "${var.project_name}-${var.environment}-ws-default"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

data "aws_iam_policy_document" "ws_default" {
  statement {
    effect = "Allow"
    actions = [
      "dynamodb:PutItem",
      "dynamodb:GetItem",
      "dynamodb:DeleteItem",
    ]
    resources = [var.connection_table_arn]
  }

  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }
}

resource "aws_iam_role_policy" "ws_default" {
  name   = "${var.project_name}-${var.environment}-ws-default"
  role   = aws_iam_role.ws_default.id
  policy = data.aws_iam_policy_document.ws_default.json
}
