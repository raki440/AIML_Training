# Terraform: ECR repository and GitHub Actions role

Creates the AWS pieces the `docker-ecr.yml` workflow needs: an ECR repository (scan on push, keeps the last 10 images), the GitHub OIDC provider (optional) and an IAM role limited to this repository's `main` branch and `v*` tags.

    cp terraform.tfvars.example terraform.tfvars    # edit the values
    terraform fmt
    terraform init
    terraform validate
    terraform plan -out tfplan
    terraform apply tfplan
    terraform output                                  # copy github_actions_role_arn to the AWS_ROLE_ARN variable in GitHub
    terraform destroy                                 # remove everything when you are done

- Use a sandbox AWS account for practice. Read the plan before every apply.
- State (`terraform.tfstate`) can contain sensitive values: never commit it. Teams keep state in a remote backend.
- OpenTofu (`tofu`) accepts the same commands and files.
- Validated with `tofu fmt` only; run `init`, `validate` and `plan` yourself.
