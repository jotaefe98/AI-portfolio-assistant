# Values live in terraform.tfvars locally (gitignored) and in GitHub variables in CI.

variable "project_id" {
  description = "Google Cloud project that hosts everything."
  type        = string
}

variable "region" {
  description = "Region for Cloud Run and the image registry (an EU region, for GDPR)."
  type        = string
  default     = "europe-west1"
}

variable "github_repository" {
  description = "owner/name of the GitHub repository allowed to deploy."
  type        = string
}

variable "domain" {
  description = "Public hostname of the app (the web service). Empty: no custom domain."
  type        = string
  default     = ""
}

variable "api_image" {
  description = "Backend image to run, tagged by git commit SHA. Also used by the migration job."
  type        = string
}

variable "web_image" {
  description = "Frontend image to run, tagged by git commit SHA."
  type        = string
}

variable "candidate_name" {
  description = "Whose career the assistant presents."
  type        = string
}

variable "contact_url" {
  description = "Where people without a login link can ask for access. Optional."
  type        = string
  default     = ""
}

variable "chat_model" {
  type    = string
  default = "gemini/gemini-3.1-flash-lite"
}

variable "embedding_model" {
  type    = string
  default = "gemini/gemini-embedding-001"
}

variable "max_instances" {
  description = "Upper bound per service: caps cost if traffic spikes."
  type        = number
  default     = 2
}

variable "posthog_api_key" {
  description = "PostHog project key (write-only, not a secret). Empty: analytics off."
  type        = string
  default     = ""
}
