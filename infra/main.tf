# Infrastructure: everything the app runs on in Google Cloud (look for *Infrastructure* in
# docs/adr). The database is Neon, outside this project: its URLs reach the services only
# as Secret Manager values.

locals {
  services = [
    "artifactregistry.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "sts.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "serviceusage.googleapis.com",
  ]
  registry = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
  # Cloud Run URLs are predictable, which avoids a cycle (the API needs the web's URL for
  # login links, and the web needs the API's URL to forward /api/).
  web_run_url = "https://portfolio-web-${data.google_project.this.number}.${var.region}.run.app"
  app_url     = var.domain != "" ? "https://${var.domain}" : local.web_run_url
}

data "google_project" "this" {}

resource "google_project_service" "enabled" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}

# Container images, tagged by git commit SHA. Old images are kept, so any SHA can be redeployed.
resource "google_artifact_registry_repository" "images" {
  repository_id = "portfolio"
  location      = var.region
  format        = "DOCKER"
  description   = "Backend and frontend images, tagged by git commit SHA."
  depends_on    = [google_project_service.enabled]
}

# Secrets: Terraform owns the containers, never the values. Values are added with
# `gcloud secrets versions add`, so they never touch the state or the repo.
resource "google_secret_manager_secret" "app" {
  for_each  = toset(["database-url", "migration-database-url", "gemini-api-key"])
  secret_id = each.value
  replication {
    auto {}
  }
  depends_on = [google_project_service.enabled]
}
