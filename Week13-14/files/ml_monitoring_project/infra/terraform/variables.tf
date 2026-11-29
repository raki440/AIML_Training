variable "aws_region" {
  description = "AWS region for the ECR repository"
  type        = string
}

variable "github_owner" {
  description = "GitHub user or organisation that owns the repository"
  type        = string
}

variable "github_repo" {
  description = "GitHub repository name"
  type        = string
}

variable "ecr_repository_name" {
  description = "Name of the ECR repository"
  type        = string
  default     = "churn-api"
}

variable "keep_last_images" {
  description = "How many images the ECR lifecycle policy keeps"
  type        = number
  default     = 10
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub OIDC provider. Only one can exist per AWS account: set false if it already exists."
  type        = bool
  default     = true
}

variable "role_name" {
  description = "Name of the IAM role that GitHub Actions assumes"
  type        = string
  default     = "github-actions-ecr-push"
}
