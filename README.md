# NHL Coaching Analytics Platform

Advanced analytics API and data pipeline for NHL coaches. The platform provides coach rankings, archetype classification (K-Means), similarity search (PCA), and a medallion-architecture pipeline that ingests from the NHL Stats API into GCS (Bronze) and BigQuery (Silver/Gold).

## Architecture

- **API** (`api/`): FastAPI service on Cloud Run. Reads from BigQuery gold layer; exposes coaches, rankings, archetypes, compare, and similar-coaches endpoints.
- **Pipeline** (`pipeline/`): Python job on Cloud Run. Bronze (NHL API → GCS NDJSON) → Silver (GCS → BigQuery, clean/merge) → Gold (rankings, K-Means archetypes, PCA). Triggered daily by Cloud Scheduler.
- **Infra** (`infra/`): Terraform. GCS bucket, BigQuery silver/gold datasets, Artifact Registry, Cloud Run service + job, Cloud Scheduler, IAM (API: BQ read-only; Pipeline: GCS + BQ write; Scheduler: Run invoker).

```mermaid
flowchart LR
  subgraph sources [Data Sources]
    NHLAPI[NHL Stats API]
  end
  subgraph pipeline_svc [Pipeline - Cloud Run Job]
    Bronze[Bronze]
    Silver[Silver]
    Gold[Gold]
  end
  subgraph storage [GCP]
    GCS[Cloud Storage]
    BQSilver[BigQuery Silver]
    BQGold[BigQuery Gold]
  end
  subgraph api_svc [API - Cloud Run]
    FastAPI[FastAPI]
  end
  NHLAPI --> Bronze --> GCS --> Silver --> BQSilver --> Gold --> BQGold --> FastAPI
```

## Project layout

- `api/` – FastAPI app, routers, services, tests
- `pipeline/` – Medallion layers, NHL client, GCP clients, tests
- `infra/` – Terraform root + modules (storage, api, pipeline, scheduler)
- `docker-compose.yml` – Local API service in Docker
- `.env.example` – Config reference; copy to `.env` and set values

## Configuration

Copy `.env.example` to `.env` and set at least:

- `GCP_PROJECT_ID` – GCP project
- `GCS_BRONZE_BUCKET` – Bucket for raw NDJSON (or leave unset to use `{project_id}-nhl-bronze`)
- `GCP_REGION` – e.g. `us-central1`

All other variables have defaults (see `.env.example`).

## Setup (local)

1. **Python 3.11+**, **uv** (recommended), **Docker**, **Terraform**.
2. Install deps and sync:
   - `cd api && uv sync`
   - `cd pipeline && uv sync`
3. Run API: `make run-api` (or `cd api && uv run uvicorn nhl_coaching_api.main:app --reload --port 8080`).
4. Run pipeline (needs GCP creds and `.env`): `make run-pipeline`.

### Local development with Docker

`docker-compose.yml` runs the API in a container so you can develop without installing Python/uv locally. It uses your `.env` and mounts `api/src` so code changes are reflected after rebuild.

```bash
# From repo root (ensure .env exists)
docker compose up --build
```

The API is at `http://localhost:8080` (or `API_PORT` from `.env`). The API still needs real or mock BigQuery; there is no BigQuery emulator in this stack.

## Testing

- **API**: `make test-api` or `cd api && uv run pytest tests/ -v`
  - Unit: `pytest tests/ -m unit`
  - Integration: `pytest tests/ -m integration`
- **Pipeline**: `make test-pipeline` or `cd pipeline && uv run pytest tests/ -v`
  - Unit: `pytest tests/ -m unit`
  - Integration: `pytest tests/ -m integration`
- **All**: `make test`
- **Coverage**: `make coverage` (runs in both api and pipeline)

## Deployment (GCP, single command)

1. **First time**: Create Artifact Registry and other resources (optional; otherwise first `make deploy` will create them with placeholder images, then you re-run after building/pushing):
   ```bash
   cd infra && terraform init -upgrade && terraform apply -var-file=environments/dev.tfvars -auto-approve
   ```
2. **Configure Docker for GCP**:
   ```bash
   gcloud auth configure-docker ${GCP_REGION}-docker.pkg.dev
   ```
3. **Deploy API + Pipeline** (build images, push, apply Terraform with image vars):

   ```bash
   make deploy
   ```

   Requires `GCP_PROJECT_ID` and `GCP_REGION` in `.env`. Override image tag with `IMAGE_TAG=dev make deploy` if needed.

4. **Tear down**: `make destroy` (from repo root).

## API endpoints

- `GET /api/v1/health` – Health check
- `GET /api/v1/coaches` – List coaches (optional: `team_id`, `min_games`, `limit`, `offset`)
- `GET /api/v1/coaches/{coach_id}` – Coach detail (composite id: `name|team_id|tenure_start|tenure_end`)
- `GET /api/v1/coaches/{coach_id}/similar` – Similar coaches by style (PC distance)
- `GET /api/v1/coaches/compare?ids=...` – Compare coaches (comma-separated ids)
- `GET /api/v1/rankings/{category}` – Rankings: `overall`, `offense`, `defense`, `special_teams`, `discipline`, `clutch`
- `GET /api/v1/archetypes` – List archetypes
- `GET /api/v1/archetypes/{archetype_id}/coaches` – Coaches in an archetype

## Cost notes

- Cloud Run (API and Job): scale-to-zero; pay per request / per run.
- BigQuery: on-demand; first 1 TB query/month and 10 GB storage free tier.
- GCS: lifecycle on Bronze (e.g. Nearline after 90 days) to reduce cost.
- Cloud Scheduler: 3 free jobs/month.

Estimated low-usage cost: under ~$5/month.
