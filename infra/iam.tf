# One identity per workload, each with only what it needs.

resource "google_service_account" "api" {
  account_id   = "portfolio-api"
  display_name = "Portfolio API (runtime)"
}

resource "google_service_account" "web" {
  account_id   = "portfolio-web"
  display_name = "Portfolio web (runtime, no permissions)"
}

resource "google_service_account" "migrate" {
  account_id   = "portfolio-migrate"
  display_name = "Portfolio migrations (one-off job)"
}

# The API reads its own database URL (the app role, under Row-Level Security) and the model key.
resource "google_secret_manager_secret_iam_member" "api" {
  for_each  = toset(["database-url", "gemini-api-key"])
  secret_id = google_secret_manager_secret.app[each.value].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.api.member
}

# Only the migration job can read the table owner's URL.
resource "google_secret_manager_secret_iam_member" "migrate" {
  secret_id = google_secret_manager_secret.app["migration-database-url"].id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.migrate.member
}
