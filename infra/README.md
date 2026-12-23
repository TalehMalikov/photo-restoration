# Infrastructure

Terraform for the full AWS footprint. Compute runs on ECS Fargate — one
service per deployable, no instance patching.

## Layout

| File | Provisions |
|---|---|
| `providers.tf` | Terraform/provider version pins |
| `variables.tf` | All input variables |
| `networking.tf` | VPC, subnets, NAT gateway, security groups |
| `storage.tf` | S3 buckets (inputs, results, archive) |
| `database.tf` | RDS Postgres (accounts), DynamoDB tables (restorations, archive, subscriptions) |
| `messaging.tf` | SNS topics + the Restoration worker's SQS queue |
| `iam.tf` | ECS task execution role, one least-privilege task role per service |
| `compute.tf` | ECR repos, ECS cluster, task definitions/services, ALB + path routing |
| `lambda.tf` | Restore Lambda (Glacier retrieval-complete → S3) |
| `scheduler.tf` | EventBridge Scheduler group + IAM for the archive-delay mechanism |
| `secrets.tf` | Secrets Manager entries: Stripe, Globus, session signing key |
| `outputs.tf` | ALB DNS, ECR URLs, table/bucket names, topic ARNs |

## Deployable units

Eight ECS Fargate services share one cluster and ALB (path-routed), except
the Restoration worker, which has no HTTP surface:

| Service | Path on ALB |
|---|---|
| restoration-api | `/jobs*`, `/app`, `/app/*` |
| restoration-worker | — (SQS-polling, no target group) |
| archive-webhook | `/archive*` |
| thaw-webhook | `/thaw*` |
| notification-webhook | `/send-email-request*` |
| identity-api | `/identity*` |
| identity-webhook | `/subscription-activated*` |
| billing-api | `/billing*` |

The restore Lambda is separate — triggered through SNS when S3 finishes a Glacier
retrieval, not HTTP.

## Deploy

This creates resources that cost money until you destroy them; the NAT gateway, load
balancer, database and eight always-on containers make up most of it.

1. Install Terraform, Docker and the AWS CLI, then sign in to AWS.
2. Create a Globus Auth app and a Stripe test-mode price.
3. Copy `terraform.tfvars.example` to `terraform.tfvars` (git-ignored) and fill it in.
   For anything beyond a short test, also set `domain_name` and `certificate_arn`:
   without them the site, including its session cookie, travels over plain HTTP.
4. Run `./deploy.sh`. It builds the Lambda and images, and asks before creating anything.
5. Register the printed `globus_redirect_uri` with Globus. With a custom domain, point
   it at the load balancer (`alb_dns_name`) **before** the final apply, because SNS
   confirms its subscriptions through it.
6. In SES, verify the sender address. New accounts can only email verified addresses
   until AWS lifts the sandbox.

To remove everything: empty the S3 buckets and image repositories, then `terraform destroy`.

## Notes

- **Single NAT gateway**, not one per AZ — cost tradeoff for a dev/portfolio deployment.
- **RDS password** is Secrets-Manager-managed (`manage_master_user_password = true`) — never a Terraform variable or plaintext env var.
- **HTTPS is optional** — set `domain_name` and `certificate_arn`; HTTP then redirects to it.
- **Per-service IAM roles** — each task role only has the S3/DynamoDB/SNS/SQS permissions its own code calls (`iam.tf`).
