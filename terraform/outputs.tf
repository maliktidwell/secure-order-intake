output "kms_key_arn" {
  value = aws_kms_key.main.arn
}

output "kms_alias" {
  value = aws_kms_alias.main.name
}

output "order_tables_name" {
  value = aws_dynamodb_table.orders.name
}

output "customer_table_name" {
  value = aws_dynamodb_table.customers.name
}

output "blocked_ips_table_name" {
  value = aws_dynamodb_table.blocked_ips.name
}

output "ip_stats_table_name" {
  value = aws_dynamodb_table.ip_stats.name
}

output "queue_fulfillment_url" {
  value = aws_sqs_queue.order_fulfillment.id
}

output "queue_review_url" {
  value = aws_sqs_queue.order_review.id
}

output "queue_fulfillment_arn" {
  value = aws_sqs_queue.order_fulfillment.arn
}

output "queue_review_arn" {
  value = aws_sqs_queue.order_review.arn
}

output "lambda_role_arn" {
  value = aws_iam_role.lambda_role.arn
}

output "lambda_function_name" {
  value = aws_lambda_function.orders_handler.function_name
}

output "api_base_url" {
  value = aws_apigatewayv2_api.orders_api.api_endpoint
}
