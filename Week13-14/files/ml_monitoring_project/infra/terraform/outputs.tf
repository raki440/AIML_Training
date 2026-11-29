output "ecr_repository_url" {
  description = "Push images here (the workflow builds this from the registry and repository name)"
  value       = aws_ecr_repository.api.repository_url
}

output "github_actions_role_arn" {
  description = "Set this as the AWS_ROLE_ARN variable in GitHub"
  value       = aws_iam_role.github_actions.arn
}
