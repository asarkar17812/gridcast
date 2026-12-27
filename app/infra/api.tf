# The data ------------------------------------------------------------------------------------------------------------

resource "aws_s3_bucket" "data" {
  bucket_prefix = "gridcast-data-"
  force_destroy = true # all of it is a copy of this repository
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

locals {
  repository = "${path.module}/../.."
  data = merge(
    { for name in fileset("${local.repository}/demo/fixtures", "????-??-??.json") : "examples/${name}" => "demo/fixtures/${name}" },
    { for name in ["load_2026.json", "load_days_2026.json"] : name => "data/audit/${name}" },
  )
}

resource "aws_s3_object" "data" {
  for_each     = local.data
  bucket       = aws_s3_bucket.data.id
  key          = each.key
  source       = "${local.repository}/${each.value}"
  source_hash  = filemd5("${local.repository}/${each.value}")
  content_type = "application/json"
}

resource "aws_s3_object" "ledger" {
  bucket = aws_s3_bucket.data.id
  key    = "ledger.jsonl"
  source = "${local.repository}/forecasts/ledger.jsonl"
  lifecycle { ignore_changes = all } # only the first copy comes from here: `refresh` keeps it up to date
}

# The two functions ---------------------------------------------------------------------------------------------------

data "archive_file" "code" {
  type        = "zip"
  output_path = "${path.module}/.terraform/api.zip"
  dynamic "source" {
    for_each = ["aws.py", "service.py"]
    content {
      filename = source.value
      content  = file("${path.module}/../api/${source.value}")
    }
  }
}

locals {
  functions = { # what each may do, besides reading the data and writing its log
    api     = []
    refresh = [{ Effect = "Allow", Action = "s3:PutObject", Resource = "${aws_s3_bucket.data.arn}/ledger.jsonl" }]
  }
}

resource "aws_cloudwatch_log_group" "function" {
  for_each          = local.functions
  name              = "/aws/lambda/gridcast-${each.key}"
  retention_in_days = 14
}

resource "aws_iam_role" "function" {
  for_each = local.functions
  name     = "gridcast-${each.key}"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "function" {
  for_each = local.functions
  role     = aws_iam_role.function[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      { Effect = "Allow", Action = "s3:GetObject", Resource = "${aws_s3_bucket.data.arn}/*" },
      { Effect = "Allow", Action = "s3:ListBucket", Resource = aws_s3_bucket.data.arn },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.function[each.key].arn}:*" },
    ], each.value)
  })
}

resource "aws_lambda_function" "function" {
  for_each         = local.functions
  function_name    = "gridcast-${each.key}"
  role             = aws_iam_role.function[each.key].arn
  runtime          = "python3.14"
  architectures    = ["arm64"]
  handler          = "aws.${each.key}"
  filename         = data.archive_file.code.output_path
  source_code_hash = data.archive_file.code.output_base64sha256
  memory_size      = 256
  timeout          = 30
  environment { variables = { BUCKET = aws_s3_bucket.data.id } }
  depends_on = [aws_cloudwatch_log_group.function, aws_iam_role_policy.function]
}

# Every hour at 40 minutes past: ten minutes after the daily run's attempts at 9:30 and 10:30 -----------------------------

resource "aws_iam_role" "schedule" {
  name = "gridcast-schedule"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "scheduler.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "schedule" {
  role = aws_iam_role.schedule.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "lambda:InvokeFunction", Resource = aws_lambda_function.function["refresh"].arn }]
  })
}

resource "aws_scheduler_schedule" "refresh" {
  name                         = "gridcast-refresh"
  schedule_expression          = "cron(40 * * * ? *)"
  schedule_expression_timezone = "America/New_York"
  flexible_time_window { mode = "OFF" }
  target {
    arn      = aws_lambda_function.function["refresh"].arn
    role_arn = aws_iam_role.schedule.arn
  }
}

# The address the app asks ----------------------------------------------------------------------------------------------

resource "aws_apigatewayv2_api" "api" {
  name          = "gridcast"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "api" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.function["api"].invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "api" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "GET /api/{name}"
  target    = "integrations/${aws_apigatewayv2_integration.api.id}"
}

resource "aws_apigatewayv2_stage" "api" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true
  default_route_settings { # requests a second. More are refused, so that nobody can run up the bill
    throttling_rate_limit  = 10
    throttling_burst_limit = 20
  }
}

resource "aws_lambda_permission" "api" {
  function_name = aws_lambda_function.function["api"].function_name
  action        = "lambda:InvokeFunction"
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*"
}
