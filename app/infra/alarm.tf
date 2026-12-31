# An e-mail when the hourly gathering stays broken -------------------------------------------------------------------
#
# One bad hour stays silent, because the next one usually mends it. Amazon writes once after three clock hours without a run that
# worked, and once when it works again. A run that never started counts as one that failed.

resource "aws_cloudwatch_metric_alarm" "refresh" {
  alarm_name        = "gridcast-refresh"
  alarm_description = "ALARM: the hourly gathering has not worked for three hours, so the site shows older data. The log ${aws_cloudwatch_log_group.function["refresh"].name} names the step that failed. OK: it works again."

  # Each new try counts as a run, and each failed try as a run and an error. What is left are the runs that worked
  metric_query {
    id          = "worked"
    expression  = "runs - errors"
    label       = "Runs that worked"
    return_data = true
  }

  dynamic "metric_query" {
    for_each = { runs = "Invocations", errors = "Errors" }
    content {
      id = metric_query.key
      metric {
        namespace   = "AWS/Lambda"
        metric_name = metric_query.value
        dimensions  = { FunctionName = aws_lambda_function.function["refresh"].function_name }
        stat        = "Sum"
        period      = 3600
      }
    }
  }

  comparison_operator = "LessThanThreshold"
  threshold           = 1
  evaluation_periods  = 3
  treat_missing_data  = "breaching"
  evaluation_window {
    wall_clock_window { timezone = "America/New_York" } # whole hours: a run starts at minute 50, and its new tries end before the next
  }

  alarm_actions = [aws_sns_topic.alarm.arn]
  ok_actions    = [aws_sns_topic.alarm.arn]
}

resource "aws_sns_topic" "alarm" {
  name = "gridcast-alarm"

  lifecycle {
    prevent_destroy = true # a new topic would be silent until somebody clicks the link again
  }
}

resource "aws_sns_topic_subscription" "alarm" { # Amazon first sends a link to this address. Without a click on it, no alarm arrives
  topic_arn = aws_sns_topic.alarm.arn
  protocol  = "email"
  endpoint  = var.email
}
