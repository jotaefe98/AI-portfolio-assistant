# Example documents (fictional)

Fictional source documents for developing and testing ingestion and retrieval. The person,
companies and projects in them are invented. Real career content and real company
material are not stored here (company material never enters this repo).

- `corpus/`: shared documents, visible to every tenant (career and projects).
- `tenants/example-co/`: documents owned by one fictional tenant (its job ad).

Each file starts with a small header (`kind`: career, project, job_ad or company; `title`),
then Markdown. Ingest them with the admin CLI (see the main README).
