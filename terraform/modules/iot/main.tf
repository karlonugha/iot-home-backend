# ── Data sources ─────────────────────────────────────────────────────────────

data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

data "aws_iot_endpoint" "data" {
  endpoint_type = "iot:Data-ATS"
}

# ── IoT Thing Type ───────────────────────────────────────────────────────────

resource "aws_iot_thing_type" "home_device" {
  name = "home-device"

  properties {
    description = "Home automation device type for ${var.project_name}"
  }
}

# ── IoT Things (one per device) ──────────────────────────────────────────────

resource "aws_iot_thing" "device" {
  for_each = toset(var.device_ids)

  name            = each.value
  thing_type_name = aws_iot_thing_type.home_device.name

  attributes = {
    environment = var.environment
    project     = var.project_name
  }
}

# ── X.509 Certificates (one per device) ─────────────────────────────────────

resource "aws_iot_certificate" "device" {
  for_each = toset(var.device_ids)

  active = true
}

# ── IoT Policies (one per device, restricting to own topics) ─────────────────

resource "aws_iot_policy" "device" {
  for_each = toset(var.device_ids)

  name = "${var.project_name}-${var.environment}-${each.value}"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "iot:Connect"
        Resource = "arn:aws:iot:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:client/${each.value}"
      },
      {
        Effect   = "Allow"
        Action   = "iot:Publish"
        Resource = "arn:aws:iot:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:topic/home/devices/${each.value}/telemetry"
      },
      {
        Effect   = "Allow"
        Action   = "iot:Subscribe"
        Resource = "arn:aws:iot:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:topicfilter/home/devices/${each.value}/command"
      },
      {
        Effect   = "Allow"
        Action   = "iot:Receive"
        Resource = "arn:aws:iot:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:topic/home/devices/${each.value}/command"
      },
    ]
  })
}

# ── Attach certificates to things ────────────────────────────────────────────

resource "aws_iot_thing_principal_attachment" "device" {
  for_each = toset(var.device_ids)

  thing     = aws_iot_thing.device[each.value].name
  principal = aws_iot_certificate.device[each.value].arn
}

# ── Attach policies to certificates ─────────────────────────────────────────

resource "aws_iot_policy_attachment" "device" {
  for_each = toset(var.device_ids)

  policy = aws_iot_policy.device[each.value].name
  target = aws_iot_certificate.device[each.value].arn
}

# ── IoT Topic Rule (telemetry → Event Processor Lambda) ──────────────────────

resource "aws_iot_topic_rule" "telemetry" {
  name        = "${replace(var.project_name, "-", "_")}_${var.environment}_telemetry"
  enabled     = true
  sql         = "SELECT * FROM 'home/devices/+/telemetry'"
  sql_version = "2016-03-23"

  lambda {
    function_arn = var.event_processor_arn
  }

  tags = {
    Environment = var.environment
    Project     = var.project_name
  }
}

# ── Lambda permission for IoT to invoke Event Processor ──────────────────────

resource "aws_lambda_permission" "iot_invoke_event_processor" {
  statement_id  = "AllowIoTInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.event_processor_function_name
  principal     = "iot.amazonaws.com"
  source_arn    = aws_iot_topic_rule.telemetry.arn
}

# ── Write certificate files to local directory for the simulator ─────────────

resource "local_file" "device_cert" {
  for_each = toset(var.device_ids)

  content  = aws_iot_certificate.device[each.value].certificate_pem
  filename = "${var.cert_output_dir}/${each.value}.cert.pem"
}

resource "local_file" "device_private_key" {
  for_each = toset(var.device_ids)

  content  = aws_iot_certificate.device[each.value].private_key
  filename = "${var.cert_output_dir}/${each.value}.private.key"
}
