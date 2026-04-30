# ── Device Table ──────────────────────────────────────────────────────────────

resource "aws_dynamodb_table" "device_table" {
  name         = "${var.project_name}-${var.environment}-devices"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "deviceId"

  attribute {
    name = "deviceId"
    type = "S"
  }

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ── Connection Table ─────────────────────────────────────────────────────────

resource "aws_dynamodb_table" "connection_table" {
  name         = "${var.project_name}-${var.environment}-connections"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "connectionId"

  attribute {
    name = "connectionId"
    type = "S"
  }

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}
