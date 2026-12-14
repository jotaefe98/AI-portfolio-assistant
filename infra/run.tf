# Two Cloud Run services (API and web) and the migration job. All scale to zero.

resource "google_cloud_run_v2_service" "api" {
  name                = "portfolio-api"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.api.email

    scaling {
      min_instance_count = 0
      max_instance_count = var.max_instances
    }

    containers {
      image = var.api_image

      env {
        name  = "CHAT_MODEL"
        value = var.chat_model
      }
      env {
        name  = "EMBEDDING_MODEL"
        value = var.embedding_model
      }
      env {
        name  = "CANDIDATE_NAME"
        value = var.candidate_name
      }
      dynamic "env" {
        for_each = var.contact_url != "" ? [var.contact_url] : []
        content {
          name  = "CONTACT_URL"
          value = env.value
        }
      }
      dynamic "env" {
        for_each = var.posthog_api_key != "" ? [var.posthog_api_key] : []
        content {
          name  = "POSTHOG_API_KEY"
          value = env.value
        }
      }
      env {
        name  = "APP_BASE_URL"
        value = local.app_url
      }
      env {
        name  = "SECURE_COOKIE"
        value = "true"
      }
      env {
        name  = "LOG_LEVEL"
        value = "INFO"
      }
      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.app["database-url"].secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.app["gemini-api-key"].secret_id
            version = "latest"
          }
        }
      }

      # Python plus the first database connection can take a while on a cold start:
      # allow up to a minute before the revision counts as failed.
      startup_probe {
        period_seconds    = 5
        timeout_seconds   = 3
        failure_threshold = 12
        http_get {
          path = "/health"
        }
      }
    }
  }

  depends_on = [google_secret_manager_secret_iam_member.api]
}

# The web serves the static build and forwards /api/ to the API, so the browser sees one
# site and the login cookie stays first-party.
resource "google_cloud_run_v2_service" "web" {
  name                = "portfolio-web"
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.web.email

    scaling {
      min_instance_count = 0
      max_instance_count = var.max_instances
    }

    containers {
      image = var.web_image

      ports {
        container_port = 8080
      }
      env {
        name  = "API_BASE_URL"
        value = "/api"
      }
      env {
        name  = "API_UPSTREAM"
        value = google_cloud_run_v2_service.api.uri
      }
    }
  }
}

# Both services are public: the app does its own login (look for *Security*).
resource "google_cloud_run_v2_service_iam_member" "public" {
  for_each = {
    api = google_cloud_run_v2_service.api.name
    web = google_cloud_run_v2_service.web.name
  }
  name     = each.value
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# Migrations: same image as the API, run once per deploy before the new API goes live.
resource "google_cloud_run_v2_job" "migrate" {
  name                = "portfolio-migrate"
  location            = var.region
  deletion_protection = false

  template {
    task_count = 1
    template {
      service_account = google_service_account.migrate.email
      max_retries     = 0
      timeout         = "600s"

      containers {
        image   = var.api_image
        command = ["python", "-m", "portfolio.migrate", "upgrade"]

        env {
          name = "MIGRATION_DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.app["migration-database-url"].secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  depends_on = [google_secret_manager_secret_iam_member.migrate]
}
