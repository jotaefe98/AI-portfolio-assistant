terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }

  # Remote state, so local and CI runs see the same state. The bucket is created once by
  # bootstrap.sh and passed at init: terraform init -backend-config="bucket=<project>-tfstate"
  backend "gcs" {
    prefix = "portfolio"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
