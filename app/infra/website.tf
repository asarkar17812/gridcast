# The place for the built app ---------------------------------------------------------------------------------------------

resource "aws_s3_bucket" "website" {
  bucket_prefix = "gridcast-website-"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "website" {
  bucket                  = aws_s3_bucket.website.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_policy" "website" {
  bucket = aws_s3_bucket.website.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ # only this CloudFront distribution may read it
      Effect    = "Allow"
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.website.arn}/*"
      Principal = { Service = "cloudfront.amazonaws.com" }
      Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.app.arn } }
    }]
  })
}

# One address for both, near the visitor --------------------------------------------------------------------------------

resource "aws_cloudfront_origin_access_control" "website" {
  name                              = "gridcast-website"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_function" "screens" {
  name    = "gridcast-screens"
  runtime = "cloudfront-js-2.0"
  code    = file("${path.module}/screens.js")
}

# An address of your own needs a certificate, which is free. Amazon issues it, and renews it, once the records that
# `terraform output dns` prints stand where the address was bought. `terraform apply` waits for that.
resource "aws_acm_certificate" "own" {
  count                     = var.domain == null ? 0 : 1
  region                    = "us-east-1" # the only place where CloudFront looks for certificates
  domain_name               = var.domain
  subject_alternative_names = ["www.${var.domain}"]
  validation_method         = "DNS"
  lifecycle { create_before_destroy = true }
}

resource "aws_acm_certificate_validation" "own" {
  count           = length(aws_acm_certificate.own)
  region          = "us-east-1"
  certificate_arn = aws_acm_certificate.own[0].arn
}

output "dns" {
  description = "The records to add where the address was bought, each as name, type and value"
  value = var.domain == null ? [] : concat(
    [for proof in aws_acm_certificate.own[0].domain_validation_options : [proof.resource_record_name, proof.resource_record_type, proof.resource_record_value]],
    [for name in [var.domain, "www.${var.domain}"] : [name, "CNAME", aws_cloudfront_distribution.app.domain_name]],
  )
}

# Amazon's ready-made rules, the same in every account
locals {
  address          = "https://${coalesce(var.domain, aws_cloudfront_distribution.app.domain_name)}"
  keep_as_told     = "658327ea-f89d-4fab-a63d-7e88639e58f6" # Managed-CachingOptimized: as long as cache-control says
  security_headers = "67f7725c-6f97-4210-82d7-5512b31e9d03" # Managed-SecurityHeadersPolicy
}

resource "aws_cloudfront_distribution" "app" {
  enabled             = true
  comment             = "Gridcast"
  default_root_object = "index.html"
  is_ipv6_enabled     = true
  http_version        = "http2and3"
  price_class         = "PriceClass_100" # North America and Europe, the cheapest
  aliases             = var.domain == null ? [] : [var.domain, "www.${var.domain}"]

  origin {
    origin_id                = "website"
    domain_name              = aws_s3_bucket.website.bucket_regional_domain_name
    origin_access_control_id = aws_cloudfront_origin_access_control.website.id
  }

  origin {
    origin_id   = "api"
    domain_name = trimprefix(aws_apigatewayv2_api.api.api_endpoint, "https://")
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  default_cache_behavior {
    target_origin_id           = "website"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = local.keep_as_told
    response_headers_policy_id = local.security_headers
    function_association {
      event_type   = "viewer-request"
      function_arn = aws_cloudfront_function.screens.arn
    }
  }

  ordered_cache_behavior {
    path_pattern               = "/api/*"
    target_origin_id           = "api"
    viewer_protocol_policy     = "https-only"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = local.keep_as_told
    response_headers_policy_id = local.security_headers
  }

  custom_error_response { # what the closed bucket answers for a file that is not there
    error_code         = 403
    response_code      = 404
    response_page_path = "/not-found.html"
  }

  restrictions {
    geo_restriction { restriction_type = "none" }
  }

  viewer_certificate {
    cloudfront_default_certificate = var.domain == null
    acm_certificate_arn            = one(aws_acm_certificate_validation.own[*].certificate_arn)
    ssl_support_method             = var.domain == null ? null : "sni-only"
    minimum_protocol_version       = var.domain == null ? null : "TLSv1.2_2021"
  }
}
