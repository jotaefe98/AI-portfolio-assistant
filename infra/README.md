# Infrastructure

Everything the app runs on in Google Cloud, as Terraform. Why it looks like this: look for
*Infrastructure* and *CI/CD* in `docs/adr`. Normally you do not run this by hand: every
merge to `main` deploys through `.github/workflows/deploy.yml`.

## First-time setup

1. **State bucket** (once): `bash infra/bootstrap.sh <project-id>`
2. **Values:** copy `terraform.tfvars.example` to `terraform.tfvars` (gitignored) and fill it in.
3. **Apply** with an owner account:
   ```bash
   cd infra
   terraform init -backend-config="bucket=<project-id>-tfstate"
   terraform apply
   ```
4. **Secret values** (never in Terraform), one version each:
   ```bash
   printf %s "$VALUE" | gcloud secrets versions add database-url --data-file=-
   ```
   Secrets: `database-url` (the API's role), `migration-database-url` (the table owner),
   `gemini-api-key`. All database URLs use `postgresql+asyncpg://…?ssl=require`.
5. **GitHub variables** (repository settings, not secrets): `GCP_PROJECT_ID`,
   `GCP_REGION`, `GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_DEPLOYER_SA`, `GCP_PLANNER_SA`
   (the last three are Terraform outputs), `APP_DOMAIN`, `CANDIDATE_NAME`, `CONTACT_URL`, `POSTHOG_API_KEY` (optional).

## Custom domain

1. Verify the domain once with the account that applies: `gcloud domains verify <domain>`.
2. Set `domain` and apply; then add the records from `terraform output dns_records` at the
   DNS provider. The certificate is issued automatically once DNS resolves (up to an hour).

## Rollback

Run the **Deploy** workflow by hand with an older commit SHA. Its images are reused.

## The database

Neon, set up by hand once (look for *Infrastructure*). Database `portfolio`, pgvector, and
the two roles from `db/init/01-roles.sql`. The API's role must be created with SQL, not
through Neon's console or API, so that Row-Level Security applies to it.
