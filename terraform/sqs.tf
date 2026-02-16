resource "aws_sqs_queue" "order_fulfillment" {
  name                              = "${var.project}-order-fulfillment"
  kms_master_key_id                 = aws_kms_key.main.arn
  kms_data_key_reuse_period_seconds = 300

  tags = local.tags
}

resource "aws_sqs_queue" "order_review" {
  name                              = "${var.project}-order-review"
  kms_master_key_id                 = aws_kms_key.main.arn
  kms_data_key_reuse_period_seconds = 300

  tags = local.tags
}