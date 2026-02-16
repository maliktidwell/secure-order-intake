resource "aws_kms_key" "main" {
  description             = "${var.project} encryption key (DynamoDB + SQS)"
  enable_key_rotation     = true
  deletion_window_in_days = 7

  tags = local.tags
}

resource "aws_kms_alias" "main" {
  name          = "alias/${var.project}"
  target_key_id = aws_kms_key.main.key_id
}