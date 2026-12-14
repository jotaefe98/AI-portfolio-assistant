# 0013. Infrastructure and hosting

- **Status:** Proposed
- **Version:** 1.2
- **Date:** 2026-12-14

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
| Managed Postgres with pgvector | Neon (serverless Postgres, EU region: Frankfurt) | Neon stays, or RDS for PostgreSQL |
| Container images | Artifact Registry | ECR |
| Secrets, injected as env vars | Secret Manager | Secrets Manager |
| Collecting stdout logs | Cloud Logging | CloudWatch Logs |
| CI/CD access without long-lived keys | Workload Identity Federation | IAM OIDC provider |

**Terraform defines and deploys everything above** except the database. All cloud
resources live as code in `infra/` (one root, one environment, no modules yet: small enough
to read in one sitting); nothing is created by hand in the console. Terraform state is kept remotely (a
Google Cloud Storage bucket, or S3 on AWS) so every run, local or CI, sees the same state.
A deploy is a Terraform apply with the new image tags (when it runs is decided in the *CI/CD* ADR).

- The frontend is a static build served from its own small container. It also forwards
  `/api/` to the backend, so the browser sees a single site and the login cookie stays
  first-party even though the two services have different hostnames.
- The public hostname (a subdomain of Juan's domain) is mapped to the frontend service by
  a Cloud Run domain mapping, which is free and includes the TLS certificate. A load
  balancer would cost a fixed monthly fee for nothing this app needs.
- Each workload has its own service account with only what it needs: the backend reads its
  database URL and the model key, the migration job reads the table owner's URL, the
  frontend reads nothing.
- CI uses two federated identities: a **deployer**, usable only by workflows running on
  `main`, and a read-only **planner** for the Terraform plan on pull requests.
- Terraform owns the secrets' containers, never their values: values are added with
  `gcloud`, so they never reach the state file or the repo.
- The state bucket is the one thing created outside Terraform (`infra/bootstrap.sh`), since
  Terraform needs it to exist before it can run.
- **Neon is set up by hand, once**, not in Terraform: the API's role must be created with
  SQL so that Row-Level Security applies to it (roles made through Neon's API skip it).
  Its two URLs reach Google Cloud only as secret values.
- Migrations run as a one-off job before the new backend version goes live (look for *CI/CD*).

## Alternatives considered
- **Cloud SQL for PostgreSQL.** It runs all the time, so it would be the main fixed cost of
  a low-traffic app, and it ties the database to Google Cloud.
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
- Neon scales to zero like Cloud Run, so an idle app has almost no fixed cost; the first
  query after a pause waits for the database to wake up.
- Neon is not tied to Google Cloud, so moving clouds does not mean moving the database.
- Moving to AWS means filling in the right-hand column: new Terraform resources, with no
  application code changes.
- Infrastructure changes are reviewed in pull requests like any other code.

## Open questions
- Terraform layout: one root per environment, and whether to split the infrastructure into modules.
