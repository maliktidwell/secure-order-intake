data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../app"
  output_path = "${path.module}/lambda.zip"
}

resource "aws_lambda_function" "orders_handler" {
  function_name = "${var.project}-orders-handler"
  role          = aws_iam_role.lambda_role.arn

  runtime = "python3.12"
  handler = "handler.handler"

  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256

  timeout     = 5
  memory_size = 512

  environment {
    variables = {
      ORDERS_TABLE      = aws_dynamodb_table.orders.name
      CUSTOMERS_TABLE   = aws_dynamodb_table.customers.name
      BLOCKED_IPS_TABLE = aws_dynamodb_table.blocked_ips.name
      IP_STATS_TABLE    = aws_dynamodb_table.ip_stats.name

      QUEUE_FULFILLMENT_URL = aws_sqs_queue.order_fulfillment.url
      QUEUE_REVIEW_URL      = aws_sqs_queue.order_review.url
    }
  }

  tags = local.tags
}
