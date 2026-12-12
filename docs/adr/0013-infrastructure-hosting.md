# 0013. Infrastructure and hosting

- **Status:** Proposed
- **Version:** 1.0
- **Date:** 2026-12-12

This is the only document that names cloud providers and their products. Other ADRs refer
here instead of repeating these details.

## Context
The app is built to be portable (look for *Twelve-factor*), but it still has to run somewhere. Google
Cloud is the first target. Moving to AWS must be a matter of configuration and deploy
scripts, not code.

## Decision
Run on **Google Cloud** first:

| Need | Google Cloud (now) | AWS equivalent (if we move) |
|---|---|---|
| Run the backend and frontend containers (separate services) | Cloud Run | App Runner or ECS Fargate |
| Managed Postgres with pgvector | Cloud SQL for PostgreSQL | RDS for PostgreSQL |
| Container images | Artifact Registry | ECR |
| Secrets, injected as env vars | Secret Manager | Secrets Manager |
| Collecting stdout logs | Cloud Logging | CloudWatch Logs |
| CI/CD access without long-lived keys | Workload Identity Federation | IAM OIDC provider |

**Terraform defines and deploys everything above.** All cloud resources live as code in
`infra/`; nothing is created by hand in the console. Terraform state is kept remotely (a
Google Cloud Storage bucket, or S3 on AWS) so every run, local or CI, sees the same state.
A deploy is a Terraform apply with the new image tags (when it runs is decided in the *CI/CD* ADR).

- The frontend is a static build served from its own small container.
- Migrations run as a one-off job before the new backend version goes live (look for *CI/CD*).

## Alternatives considered
- **Kubernetes (GKE/EKS).** It is too much operational overhead for two small services.
- **VMs.** They need patching and manual scaling, and they are harder to make repeatable.
- **Provider CLIs or console clicks for deploys.** They are not repeatable or reviewable,
  and they would need rewriting for every provider.
- **Provider-specific IaC (Deployment Manager, CloudFormation).** It ties the infrastructure
  code to one cloud; Terraform works with both.
- **Provider AI/search services (e.g. Vertex AI Search, Bedrock Knowledge Bases).** They
  would lock us in to one provider and hide the retrieval we want to show (look for *Retrieval*).

## Consequences
- Cloud Run scales to zero, so the app costs little when idle but may have cold starts.
- Cloud SQL runs all the time, so it is the main fixed cost.
- Moving to AWS means filling in the right-hand column: new Terraform resources, with no
  application code changes.
- Infrastructure changes are reviewed in pull requests like any other code.

## Open questions
- Terraform layout: one root per environment, and whether to split the infrastructure into modules.
- Region (an EU region, for GDPR).
- Whether a cheaper serverless Postgres fits better than Cloud SQL for a low-traffic app.
