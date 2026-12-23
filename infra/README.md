# Infrastructure

Terraform for the full AWS footprint. Compute runs on ECS Fargate — one
service per deployable, no instance patching.

## Layout

| File | Provisions |
|---|---|
| `providers.tf` | Terraform/provider version pins |
| `variables.tf` | All input variables |
| `networking.tf` | VPC, subnets, NAT gateway, security groups |
| `storage.tf` | S3 buckets (inputs, results), Glacier vault |
| `database.tf` | RDS Postgres (accounts), DynamoDB tables (restorations, archive, subscriptions) |
| `messaging.tf` | SNS topics + the Restoration worker's SQS queue |
| `iam.tf` | ECS task execution role, one least-privilege task role per service |
| `compute.tf` | ECR repos, ECS cluster, task definitions/services, ALB + path routing |
| `lambda.tf` | Restore Lambda (Glacier retrieval-complete → S3) |
| `scheduler.tf` | EventBridge Scheduler group + IAM for the archive-delay mechanism |
| `secrets.tf` | Secrets Manager entries for Stripe/Globus credentials |
| `outputs.tf` | ALB DNS, ECR URLs, table/bucket names, topic ARNs |

## Deployable units

Eight ECS Fargate services share one cluster and ALB (path-routed), except
the Restoration worker, which has no HTTP surface:

| Service | Path on ALB |
|---|---|
| restoration-api | `/jobs*`, `/app` |
| restoration-worker | — (SQS-polling, no target group) |
| archive-webhook | `/archive*` |
| thaw-webhook | `/thaw*` |
| notification-webhook | `/send-email-request*` |
| identity-api | `/identity*` |
| identity-webhook | `/subscription-activated*` |
| billing-api | `/billing*` |

The restore Lambda is separate — triggered by Glacier's own SNS notification,
not HTTP.

## Before `terraform apply`

1. **Container images.** Build and push each service's image (Dockerfiles are
   in `docker/`) to its ECR repo as `<repo_url>:latest` — Terraform creates
   the repos but doesn't build/push images itself.
2. **Lambda package** at `var.lambda_package_path` (default `./build/restore_lambda.zip`):
   ```
   pip install -r requirements.txt -t build/restore_lambda --break-system-packages
   cp -r shared_kernel common services/data_lifecycle build/restore_lambda/
   cd build/restore_lambda && zip -r ../restore_lambda.zip . && cd ../..
   ```
3. **`terraform.tfvars`** — copy `terraform.tfvars.example`, fill in real
   Stripe/Globus values (gitignored).

```
cd infra
terraform init
terraform plan
terraform apply
```

Then create the accounts schema by running `docker/postgres-init.sql` once
against the RDS database, from somewhere inside the VPC.

## Notes

- **Single NAT gateway**, not one per AZ — cost tradeoff for a dev/portfolio deployment.
- **RDS password** is Secrets-Manager-managed (`manage_master_user_password = true`) — never a Terraform variable or plaintext env var.
- **ALB is HTTP only** — no custom domain/ACM cert yet; switch to HTTPS + `protocol = "https"` on the SNS subscriptions once there is one.
- **Per-service IAM roles** — each task role only has the S3/DynamoDB/SNS/SQS/Glacier permissions its own code calls (`iam.tf`).
