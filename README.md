Secure Order Intake + Fraud Screen (Terraform + AWS)

Serverless order intake API that validates orders, performs basic fraud screening, enforces idempotency, persists results to DynamoDB (SSE-KMS), and routes orders to SQS queues for fulfillment or manual review.


ARCHITECTURE

This service exposes a secure HTTP endpoint that validates incoming orders, performs fraud checks, enforces idempotency, and routes accepted or flagged orders through SQS for downstream processing.

Flow:
Client -> API Gateway -> Lambda (Validation + Fraud)
Lambda -> DynamoDB (Orders, Customers, IP Stats)
Lambda -> SQS (Fulfillment or Review)
All data encrypted using AWS KMS.


FEATURES

- Serverless architecture using AWS Lambda
- Idempotent request handling using DynamoDB
- Fraud detection based on order patterns and IP reuse
- Secure data storage using KMS encryption
- Queue-based processing with Amazon SQS
- Infrastructure defined using Terraform


API USAGE

Endpoint:
POST /orders

Example Request:
{
  "orderId": "o-1002",
  "customerId": "c-900",
  "items": [
    { "sku": "SKU1", "qty": 2, "unitPrice": 199.99 }
  ],
  "currency": "USD",
  "paymentMethod": "card",
  "ipAddress": "203.0.113.10"
}

Possible Responses:
200 – Order accepted
202 – Review required
400 – Validation error
403 – Blocked IP or banned customer
409 – Idempotency conflict


DEPLOYMENT

1. Navigate to the terraform directory:
   cd terraform

2. Initialize Terraform:
   terraform init

3. Deploy infrastructure:
   terraform apply

4. Get API endpoint:
   terraform output -raw api_base_url


TESTING (PowerShell)

$base = terraform output -raw api_base_url

$body = @{
  orderId = "o-1002"
  customerId = "c-900"
  items = @(@{ sku = "SKU1"; qty = 2; unitPrice = 199.99 })
  currency = "USD"
  paymentMethod = "card"
  ipAddress = "203.0.113.10"
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "$base/orders" -Method POST -ContentType "application/json" -Body $body


CLEANUP

cd terraform
terraform destroy


NOTES

- Designed for learning and portfolio demonstration
- Uses AWS-managed encryption (KMS)
- Demonstrates real-world backend patterns: idempotency, validation, event-driven design
