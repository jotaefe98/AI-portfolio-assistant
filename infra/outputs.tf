output "app_url" {
  value = local.app_url
}

output "api_url" {
  value = google_cloud_run_v2_service.api.uri
}

output "image_registry" {
  description = "Push images here as <registry>/api:<sha> and <registry>/web:<sha>."
  value       = local.registry
}

output "workload_identity_provider" {
  description = "GitHub variable GCP_WORKLOAD_IDENTITY_PROVIDER."
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "deployer_service_account" {
  description = "GitHub variable GCP_DEPLOYER_SA."
  value       = google_service_account.deployer.email
}

output "planner_service_account" {
  description = "GitHub variable GCP_PLANNER_SA."
  value       = google_service_account.planner.email
}

output "dns_records" {
  description = "Records to add at the DNS provider for the custom domain."
  value = var.domain != "" ? [
    for r in google_cloud_run_domain_mapping.web[0].status[0].resource_records : {
      type = r.type, name = r.name, value = r.rrdata
    }
  ] : []
}
