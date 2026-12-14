# Custom domain on the web service. Google must first know the domain is yours: verify it
# once in Search Console with the account that runs the first apply (see infra/README.md).

resource "google_cloud_run_domain_mapping" "web" {
  count    = var.domain != "" ? 1 : 0
  name     = var.domain
  location = var.region

  metadata {
    namespace = var.project_id
  }

  spec {
    route_name = google_cloud_run_v2_service.web.name
  }
}
