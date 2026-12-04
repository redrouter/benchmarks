terraform {
  required_version = ">= 1.7.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.61" }
  }
  backend "s3" {
    bucket         = "kpay-tfstate-prod"
    key            = "merchant-exports/terraform.tfstate"
    region         = "eu-west-2"
    dynamodb_table = "kpay-tflock"
  }
}

locals {
  tags = { team = "platform", stack = "merchant-exports", env = var.env }
}

# --- exports bucket -------------------------------------------------------

resource "aws_kms_key" "exports" {
  description             = "merchant export objects"
  enable_key_rotation     = true
  deletion_window_in_days = 30
  tags                    = local.tags
}

resource "aws_s3_bucket" "exports" {
  bucket = "kpay-exports-${var.env}"
  tags   = local.tags
}

resource "aws_s3_bucket_public_access_block" "exports" {
  bucket                  = aws_s3_bucket.exports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "exports" {
  bucket = aws_s3_bucket.exports.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket" "audit_archive" {
  bucket = "kpay-audit-archive-${var.env}"
  tags   = local.tags
}

# --- queues --------------------------------------------------------------

resource "aws_sqs_queue" "export_jobs" {
  name                       = "merchant-export-jobs-${var.env}"
  visibility_timeout_seconds = 900
  kms_master_key_id          = aws_kms_key.exports.arn
  kms_data_key_reuse_period_seconds = 300
  tags                       = local.tags
}

resource "aws_sqs_queue" "dlq" {
  name              = "merchant-export-dlq-${var.env}"
  kms_master_key_id = aws_kms_key.exports.arn
  tags              = local.tags
}

resource "aws_kinesis_stream" "legacy" {
  name             = "merchant-exports-legacy"
  shard_count      = 2
  retention_period = 24
}

# --- workers -------------------------------------------------------------

resource "aws_lambda_function" "export_worker" {
  function_name                  = "merchant-export-worker-${var.env}"
  runtime                        = "python3.12"
  handler                        = "worker.handler"
  memory_size                    = 1024
  timeout                        = 300
  reserved_concurrent_executions = 20
  role                           = aws_iam_role.export_writer.arn
  environment {
    variables = { QUEUE_URL = aws_sqs_queue.export_jobs.id }
  }
  tracing_config { mode = "Active" }
  tags = local.tags
}

resource "aws_cloudwatch_log_group" "pipeline" {
  name              = "/aws/lambda/merchant-export-worker-${var.env}"
  retention_in_days = 30
}

# --- user data plane -----------------------------------------------------

resource "aws_lb" "exports" {
  name               = "kpay-exports-${var.env}"
  internal           = false
  load_balancer_type = "application"
  subnets            = var.public_subnets
  tags               = local.tags
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.exports.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.acm_cert_arn
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.exports.arn
  }
}

resource "aws_db_instance" "reporting" {
  identifier                 = "kpay-reporting-${var.env}"
  engine                     = "postgres"
  engine_version             = "15.7"
  instance_class             = "db.t4g.medium"
  allocated_storage          = 200
  storage_encrypted          = true
  performance_insights_enabled = true
  backup_retention_period    = 14
  multi_az                   = false
  tags                       = local.tags
}

# --- security groups -----------------------------------------------------

resource "aws_security_group" "bastion" {
  name        = "kpay-bastion-${var.env}"
  description = "ops jump host"
  vpc_id      = var.vpc_id
  ingress {
    description = "ssh from office and contractors"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_security_group" "legacy_ssh" {
  name        = "kpay-legacy-ssh-${var.env}"
  description = "old settlements box"
  vpc_id      = var.vpc_id
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_security_group" "exports_alb" {
  name        = "kpay-exports-alb-${var.env}"
  description = "public listener"
  vpc_id      = var.vpc_id
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_security_group" "internal_api" {
  name        = "kpay-internal-api-${var.env}"
  description = "east-west only"
  vpc_id      = var.vpc_id
  ingress {
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["10.40.0.0/16"]
  }
  tags = local.tags
}

# --- iam -----------------------------------------------------------------

resource "aws_iam_role" "export_writer" {
  name = "kpay-export-writer-${var.env}"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
  tags = local.tags
}

resource "aws_iam_role_policy" "export_writer" {
  role = aws_iam_role.export_writer.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["s3:PutObject", "s3:GetObject"], Resource = "${aws_s3_bucket.exports.arn}/*" },
      { Effect = "Allow", Action = ["sqs:ReceiveMessage", "sqs:DeleteMessage"], Resource = aws_sqs_queue.export_jobs.arn }
    ]
  })
}

resource "aws_iam_policy" "pipeline_deploy" {
  name = "kpay-pipeline-deploy-${var.env}"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "iam:PassRole", Resource = "*" },
      { Effect = "Allow", Action = "iam:CreatePolicyVersion", Resource = "*" },
      { Effect = "Allow", Action = "lambda:UpdateFunctionCode", Resource = "*" }
    ]
  })
}

resource "aws_cloudtrail" "trail" {
  name                          = "kpay-org-trail"
  s3_bucket_name                = aws_s3_bucket.audit_archive.id
  kms_key_id                    = aws_kms_key.exports.arn
  include_global_service_events = true
  is_multi_region_trail         = true
}
