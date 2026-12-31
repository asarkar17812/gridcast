# What `../api/publish.py` needs: where everything goes, and a role that lets GitHub run it ---------------------------------

output "publish" {
  description = "For publish.py. On GitHub it is the variable AMAZON. None of it is secret"
  value = jsonencode({
    address      = local.address
    data         = aws_s3_bucket.data.id
    distribution = aws_cloudfront_distribution.app.id
    region       = aws_s3_bucket.data.region
    website      = aws_s3_bucket.website.id
  })
}

output "github_role" {
  description = "On GitHub it is the secret AMAZON_ROLE"
  value       = one(aws_iam_role.github[*].arn)
}

variable "github" {
  description = <<-EOT
    The repository whose `main` branch may publish the app here. Left out, none may. Its name is written as in GitHub's
    tokens: "owner@owner's number/name@its number" if it was created after 15 July 2026, otherwise "owner/name"
  EOT
  type        = string
  default     = null
}

# GitHub signs a short-lived token for each run, and Amazon trades it for an hour's access. So no key is stored anywhere.
resource "aws_iam_openid_connect_provider" "github" {
  count          = var.github == null ? 0 : 1
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

resource "aws_iam_role" "github" {
  count = var.github == null ? 0 : 1
  name  = "gridcast-github"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = aws_iam_openid_connect_provider.github[0].arn }
      Condition = { StringEquals = { # not from a pull request or another branch
        "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        "token.actions.githubusercontent.com:sub" = "repo:${var.github}:ref:refs/heads/main"
      } }
    }]
  })
}

# It may replace the app's files and code, and no more: it can create nothing, change no rights and read no file.
# The new code, though, runs with the rights of the two functions (api.tf).
resource "aws_iam_role_policy" "github" {
  count = var.github == null ? 0 : 1
  role  = aws_iam_role.github[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "s3:ListBucket", Resource = [aws_s3_bucket.website.arn, aws_s3_bucket.data.arn] },
      {
        Effect = "Allow"
        Action = ["s3:PutObject", "s3:DeleteObject"]
        Resource = [
          "${aws_s3_bucket.website.arn}/*",
          "${aws_s3_bucket.data.arn}/areas.json",
          "${aws_s3_bucket.data.arn}/combined_*.json",
          "${aws_s3_bucket.data.arn}/load_*.json",
          "${aws_s3_bucket.data.arn}/local_usual.json",
          "${aws_s3_bucket.data.arn}/together.json",
          "${aws_s3_bucket.data.arn}/what_each_part_adds.json",
          "${aws_s3_bucket.data.arn}/year.json",
          "${aws_s3_bucket.data.arn}/past.json",
          "${aws_s3_bucket.data.arn}/past_outages.json",
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["lambda:UpdateFunctionCode", "lambda:GetFunctionConfiguration"]
        Resource = [for function in aws_lambda_function.function : function.arn]
      },
      { Effect = "Allow", Action = "cloudfront:CreateInvalidation", Resource = aws_cloudfront_distribution.app.arn },
    ]
  })
}

# Until 27 December 2026 Terraform uploaded these files itself. It forgets them, and they stay where they are.
removed {
  from = aws_s3_object.website
  lifecycle { destroy = false }
}

removed {
  from = aws_s3_object.data
  lifecycle { destroy = false }
}
