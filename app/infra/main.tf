# Everything the app needs on Amazon. `terraform apply` first lists what it will create or change, and waits for a yes.
#
#   visitor ─ CloudFront ─┬─ website bucket                     the built app
#                         └─ /api/* ─ API Gateway ─ Lambda ─ data bucket
#                             once an hour ─ Lambda ─ copies the public ledger, electricity use and weather into the data bucket
#
# No bucket is open to the public. Of NYISO's values the data bucket holds one: the middle of its forecast for days that are over,
# in others.json, which the record page draws.

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.0" }
  }
}

variable "email" {
  description = "Where Amazon writes if the month gets expensive or the hourly gathering stays broken"
  type        = string
}

variable "monthly_limit" {
  description = "US dollars a month from which Amazon writes. It is a warning, not a cap"
  type        = number
  default     = 5
}

variable "region" {
  description = "Left out, it is the one that `aws login` chose. Newer accounts allow only that one"
  type        = string
  default     = null
}

variable "domain" {
  description = "An address of your own, such as example.org. Left out, the app has only the one that Amazon gives it"
  type        = string
  default     = null
}

provider "aws" {
  region = var.region
  default_tags { tags = { Project = "gridcast" } }
}

output "website" { value = local.address }

# The bill ------------------------------------------------------------------------------------------------------------

resource "aws_budgets_budget" "month" {
  name         = "gridcast"
  budget_type  = "COST"
  limit_amount = var.monthly_limit
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  cost_types { include_credit = false } # warn also while credits still pay

  dynamic "notification" {
    for_each = { ACTUAL = 50, FORECASTED = 100 } # half of it spent, or all of it expected by the end of the month
    content {
      notification_type          = notification.key
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      comparison_operator        = "GREATER_THAN"
      subscriber_email_addresses = [var.email]
    }
  }
}
