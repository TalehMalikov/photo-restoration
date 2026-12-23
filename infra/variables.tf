# variables.tf
#
# Input variables for the photo restoration infrastructure
#
# Author: Taleh Malikov
##

variable "project_name" {
  description = "Short name prefixed onto every resource (e.g. photo-dev-inputs)"
  type        = string
  default     = "photo"
}

variable "environment" {
  description = "Deployment environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

# --- Networking ---

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "Availability zones to spread subnets across"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for public subnets (one per AZ, hosts the ALB and NAT gateway)"
  type        = list(string)
  default     = ["10.0.0.0/24", "10.0.1.0/24"]
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for private subnets (one per AZ, hosts Fargate tasks and RDS)"
  type        = list(string)
  default     = ["10.0.10.0/24", "10.0.11.0/24"]
}

# --- Database ---

variable "db_engine_version" {
  description = "Postgres engine version for the Identity/Billing accounts database"
  type        = string
  default     = "15.4"
}

variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.micro"
}

variable "db_allocated_storage" {
  description = "RDS allocated storage in GB"
  type        = number
  default     = 20
}

variable "db_name" {
  description = "Name of the accounts database"
  type        = string
  default     = "photo_accounts"
}

variable "db_username" {
  description = "Master username for the accounts database (password is AWS-managed via Secrets Manager)"
  type        = string
  default     = "photo_admin"
}

# --- Application config ---

variable "free_tier_max_bytes" {
  description = "Max input file size, in bytes, allowed for free-tier users"
  type        = number
  default     = 10485760
}

variable "mail_default_sender" {
  description = "From address used by the Notification service"
  type        = string
  default     = "no-reply@photo.example.com"
}

variable "domain_name" {
  description = "Domain the site is served from, e.g. restore.example.com. Set together with certificate_arn to turn on HTTPS"
  type        = string
  default     = ""
}

variable "certificate_arn" {
  description = "ACM certificate for domain_name. Without it the site is plain HTTP, which is only fit for a short test"
  type        = string
  default     = ""
}

variable "archive_delay_seconds" {
  description = "How long free users can download a result before it's archived"
  type        = number
  default     = 180
}

# --- Third-party secrets (no defaults - supply via terraform.tfvars or a secure var source) ---

variable "stripe_secret_key" {
  description = "Stripe secret API key used by Billing"
  type        = string
  sensitive   = true
}

variable "stripe_price_id" {
  description = "Stripe price ID for the premium subscription"
  type        = string
  sensitive   = true
}

variable "globus_client_id" {
  description = "Globus Auth OAuth2 client ID used by Identity"
  type        = string
  sensitive   = true
}

variable "globus_client_secret" {
  description = "Globus Auth OAuth2 client secret used by Identity"
  type        = string
  sensitive   = true
}

# --- Compute ---

variable "image_tag" {
  description = "Container image tag to deploy for every service (pushed to each service's ECR repo by CI before apply)"
  type        = string
  default     = "latest"
}

variable "lambda_package_path" {
  description = "Path to the zipped restore Lambda deployment package, built by CI before `terraform apply` (see infra/README.md)"
  type        = string
  default     = "./build/restore_lambda.zip"
}

### EOF
