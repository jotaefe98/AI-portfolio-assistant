# GitHub Actions reaches Google Cloud with short-lived federated tokens, never stored keys.
# Two identities:
#   deployer  applies Terraform and pushes images; only workflows on main can use it.
#   planner   reads, for the Terraform plan on pull requests; any branch of this repository.

locals {
  state_bucket = "${var.project_id}-tfstate"
  pool         = google_iam_workload_identity_pool.github.name

  deployer_roles = [
    "roles/artifactregistry.admin",
    "roles/iam.serviceAccountAdmin",
    "roles/iam.serviceAccountUser",
    "roles/iam.workloadIdentityPoolAdmin",
    "roles/resourcemanager.projectIamAdmin",
    "roles/run.admin",
    "roles/secretmanager.admin",
    "roles/serviceusage.serviceUsageAdmin",
  ]
  planner_roles = [
    "roles/viewer",
    "roles/iam.securityReviewer",
    "roles/secretmanager.viewer",
  ]
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  display_name              = "GitHub Actions"
  depends_on                = [google_project_service.enabled]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"           = "assertion.sub"
    "attribute.repository"     = "assertion.repository"
    "attribute.repository_ref" = "assertion.repository + '@' + assertion.ref"
  }
  # Tokens from any other repository are rejected outright.
  attribute_condition = "assertion.repository == '${var.github_repository}'"

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account" "deployer" {
  account_id   = "github-deployer"
  display_name = "GitHub Actions deployer (main only)"
}

resource "google_service_account" "planner" {
  account_id   = "github-planner"
  display_name = "GitHub Actions Terraform plan (read-only)"
}

resource "google_service_account_iam_member" "deployer_main_only" {
  service_account_id = google_service_account.deployer.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${local.pool}/attribute.repository_ref/${var.github_repository}@refs/heads/main"
}

resource "google_service_account_iam_member" "planner_repository" {
  service_account_id = google_service_account.planner.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${local.pool}/attribute.repository/${var.github_repository}"
}

resource "google_project_iam_member" "deployer" {
  for_each = toset(local.deployer_roles)
  project  = var.project_id
  role     = each.value
  member   = google_service_account.deployer.member
}

resource "google_project_iam_member" "planner" {
  for_each = toset(local.planner_roles)
  project  = var.project_id
  role     = each.value
  member   = google_service_account.planner.member
}

# The state bucket is created by bootstrap.sh, outside Terraform; access to it is managed here.
# Admin on this one bucket only: Terraform must read the bucket's IAM policy to manage the
# two bindings below, which object roles do not allow.
resource "google_storage_bucket_iam_member" "deployer_state" {
  bucket = local.state_bucket
  role   = "roles/storage.admin"
  member = google_service_account.deployer.member
}

resource "google_storage_bucket_iam_member" "planner_state" {
  bucket = local.state_bucket
  role   = "roles/storage.objectViewer"
  member = google_service_account.planner.member
}
