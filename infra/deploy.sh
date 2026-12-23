#!/bin/sh
# deploy.sh
#
# Builds everything and deploys to the AWS account you're signed in to.
# Terraform shows its plan and asks before creating anything - the running
# system costs money until `terraform destroy`.
#
# Author: Taleh Malikov
##
set -eu
cd "$(dirname "$0")"
test -f terraform.tfvars || { echo "copy terraform.tfvars.example to terraform.tfvars first" >&2; exit 1; }

# Hands the current login to Terraform, which can't read `aws login` sessions itself.
eval "$(aws configure export-credentials --format env | tr -d '\r')"

echo "Deploying to AWS account: $(aws sts get-caller-identity --query Account --output text)"
tag=$(git rev-parse --short HEAD)

./build_lambda.sh
terraform init
region=$(echo var.aws_region | terraform console | tr -d '"\r')
# The image repositories have to exist before images can be pushed to them.
terraform apply -target=aws_ecr_repository.this -var "image_tag=$tag"

terraform output -json ecr_repository_urls | python -c '
import json, sys
for name, url in json.load(sys.stdin).items():
    print(name, url)' | tr -d '\r' | while read -r name url; do
  aws ecr get-login-password --region "$region" | docker login --username AWS --password-stdin "${url%%/*}" >/dev/null
  docker build --platform linux/amd64 -f "../docker/$name.Dockerfile" -t "$url:$tag" .. </dev/null
  docker push "$url:$tag" </dev/null
done

terraform apply -var "image_tag=$tag"
terraform output web_page
terraform output globus_redirect_uri
