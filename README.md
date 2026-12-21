# Intelligent Network Intrusion Detection System (NIDS) — MLOps

A modular, local-first MLOps project for historical network-flow classification using the **CIC-IDS2017** dataset. It includes a supervised binary classifier (benign vs. malicious), an attack-family classifier, experiment tracking, model registry integration, drift monitoring, guarded challenger promotion, a FastAPI inference service, and a Streamlit dashboard.

> **Scope and responsible-use note:** This repository analyses labelled CSV flow records. It does not capture packets, inspect a live interface, install an endpoint/network sensor, block traffic, or provide a production SOC integration. CIC-IDS2017 results are historical offline benchmark results. The included CSV fixture and generated traffic are synthetic software-demo data and must not be used to claim model performance or real-world detection capability.

## 1. Capabilities

### Data and modelling

- Ingest one CSV or a directory of CIC-IDS2017 CSV files, normalise column names, validate the target schema, and exclude identifiers such as IP addresses, flow IDs and timestamps from model features.
- Generate a self-contained downloadable HTML EDA report with dataset summaries, missingness, numeric distributions and label distribution.
- Convert invalid infinities to missing values, remove exact duplicate feature/label rows before splitting, canonicalise known CIC-IDS2017 labels, handle numeric missing values, and clip outliers using quantiles learned on the training partition only.
- Make deterministic stratified train/validation/test partitions (defaults: 70/15/15). Label encoding is fitted only on training labels. Feature preprocessing is fitted inside each estimator pipeline, not on the full dataset.
- Compare Random Forest, XGBoost and LightGBM for binary and attack-family tasks. Random Forest is class-weighted; XGBoost and LightGBM receive balanced sample weights. Optuna tunes Random Forest with stratified cross-validation.
- Report precision, recall, F1, balanced accuracy and false-positive rate for binary classification; report macro/weighted metrics and class-level results for multiclass classification.

**Split limitation:** exact duplicates are removed before partitioning, and the random split is reproducible. CIC-IDS2017 is not a chronological or site-held-out evaluation in this default configuration. For a stronger generalisation study, add a capture-day/file grouping strategy and report day-held-out results separately; do not interpret the random split as proof of deployment performance.

### MLOps

- **DVC:** version raw datasets and run the declared training stage with tracked parameters/metrics.
- **MLflow:** log runs, model parameters, test metrics and artifacts. Register the binary and multiclass estimators; use `challenger` and `champion` aliases.
- **Prefect 3:** run one-off training/monitoring flows or serve a recurring monitoring deployment.
- **GitHub Actions:** run Ruff, Pytest, compile checks and a Docker image build. An optional manual workflow publishes an image to GitHub Container Registry.
- **FastAPI:** expose single and batch inference, input schema, feedback and guarded administrative operations.
- **Docker Compose:** run PostgreSQL, MLflow, Prefect, FastAPI, Streamlit and the scheduled monitoring process locally.

### Monitoring and promotion safety

- Log prediction events and per-request latency in a local SQLite store.
- Calculate feature drift with PSI and generate an Evidently HTML drift report when Evidently is installed. When a champion is available, the same Evidently report includes the categorical predicted-attack distribution alongside feature drift; a PSI comparison against held-out reference predictions supplies the configurable trigger score.
- Calculate precision, recall, F1 and false-positive rate only for events with submitted ground-truth feedback. Performance-based retraining triggers wait for the configured minimum feedback sample (30 by default); unlabelled traffic cannot provide these metrics.
- Send a minimal optional alert to `NIDS_ALERT_WEBHOOK_URL` when drift or labelled performance crosses configured thresholds. Without a webhook, the alert is written to the application log.
- A trigger may start supervised retraining only when a labelled dataset is available. A candidate is evaluated on a held-out test partition and compared with the current champion on that same partition. The model bundle and MLflow `champion` aliases are updated only after configured quality gates pass. A failed candidate remains a challenger; the previous champion is retained.

## 2. Repository layout

```text
nids-mlops/
├── .github/workflows/       # CI and optional GHCR publishing
├── config/                  # App, monitoring and model configuration
├── data/
│   ├── raw/                 # Place CIC-IDS2017 CSV files here (DVC-managed)
│   ├── processed/           # Simulated/current traffic files
│   ├── reference/           # Training-time reference features/predictions
│   └── predictions/         # SQLite event store
├── docs/                    # Architecture and API reference
├── models/                  # Local champion/challenger artifacts
├── reports/                 # EDA, training and drift reports
├── sample_data/             # Synthetic smoke-test fixture (not real traffic)
├── scripts/                 # Demo data generator
├── src/nids/
│   ├── api/                  # FastAPI application
│   ├── data/                 # Ingestion, validation, splitting, EDA
│   ├── inference/            # Model loading and inference
│   ├── models/               # Estimators, metrics, training, registry
│   ├── monitoring/           # Drift, feedback metrics, alerts and event store
│   ├── orchestration/        # Prefect flows and recurring schedule
│   └── ui/                   # Streamlit dashboard
├── tests/                    # Unit and API smoke tests
├── Dockerfile
├── docker-compose.yml
├── dvc.yaml
└── requirements.txt
```

See [docs/architecture.mmd](docs/architecture.mmd) for the architecture diagram and [docs/api.md](docs/api.md) for endpoint examples.

## 3. Requirements

- Python **3.11** (recommended) or **3.12**.
- Git.
- CIC-IDS2017 CSV files from the [Canadian Institute for Cybersecurity dataset page](https://www.unb.ca/cic/datasets/ids-2017.html).
- Docker Desktop / Docker Engine + Docker Compose v2 for the container deployment.
- Optional: a DVC remote (S3, Azure, SSH, Google Drive, etc.) for off-machine dataset storage.

The dependency file pins compatible major-version ranges rather than an OS-specific lockfile. Resolve and freeze a platform-specific lock before using this project as a controlled production build.

## 4. Local setup

### 4.1 Create the environment

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install --no-deps -e .
Copy-Item .env.example .env
```

Linux/macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install --no-deps -e .
cp .env.example .env
```

Edit `.env` and set a strong `NIDS_ADMIN_TOKEN` and `MLFLOW_DB_PASSWORD` before starting Compose. Use a long, randomly generated alphanumeric database password so it is safe in the Compose PostgreSQL connection URL. Never commit `.env` or real credentials.

### 4.2 Add CIC-IDS2017 data

Download the CSV flow files from the official dataset page and place the extracted CSVs in `data/raw/`. Preserve the original `Label` column. The training loader accepts multiple CSVs and concatenates them. Do not add the included synthetic fixture to `data/raw/` when reporting CIC-IDS2017 results.

Example:

```text
data/raw/
├── Monday-WorkingHours.pcap_ISCX.csv
├── Tuesday-WorkingHours.pcap_ISCX.csv
├── Wednesday-workingHours.pcap_ISCX.csv
└── ...
```

Check ingestion and generate EDA:

```bash
python -m nids.cli eda --data data/raw --output reports/cicids2017_eda.html
```

### 4.3 Start MLflow before training (recommended)

The model registry requires a database-backed MLflow backend. For a local single-user development setup, start MLflow with SQLite in one terminal:

```bash
mlflow server \
  --backend-store-uri sqlite:///mlflow.db \
  --default-artifact-root ./mlartifacts \
  --host 127.0.0.1 --port 5000
```

The `.env` example points to `http://localhost:5000`. Visit `http://localhost:5000` to view the experiment UI.

### 4.4 Train and compare models

```bash
# Quick run without Optuna; still compares the configured estimator families.
python -m nids.cli train --data data/raw --skip-optuna

# Full configured run (Optuna trial count is in config/model.yaml).
python -m nids.cli train --data data/raw
```

Training writes:

- `models/challenger_<timestamp>.joblib` — the current candidate bundle.
- `models/champion.joblib` — only updated when the promotion gate passes.
- `data/reference/reference_features.csv` and `reference_predictions.csv` — held-out reference distributions for monitoring.
- `reports/training_<timestamp>.json` and `reports/latest_training_metrics.json` — measured validation/test results and promotion decision.
- MLflow runs and registered `NIDS-Binary` / `NIDS-Attack-Classifier` models when MLflow is reachable.

If MLflow is unavailable, local training and candidate artifacts can still be created. MLflow logging/registry operations are skipped with a warning; in this fallback, a first champion is written only when the quality gate passes. For full registry functionality, start a database-backed MLflow server before training.

### 4.5 Run the API and dashboard

Terminal 1:

```bash
uvicorn nids.api.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2:

```bash
streamlit run src/nids/ui/app.py --server.port 8501
```

Terminal 3 (needed for Prefect-backed retraining workflows and the recurring schedule):

```bash
prefect server start --host 127.0.0.1
```

Open:

- Streamlit: `http://localhost:8501`
- FastAPI docs: `http://localhost:8000/docs`
- FastAPI health: `http://localhost:8000/health`
- MLflow UI: `http://localhost:5000`

The API returns `503` for inference until a champion bundle exists.

## 5. Docker Compose deployment

From the repository root:

```bash
cp .env.example .env
# Edit .env: set a strong NIDS_ADMIN_TOKEN and MLFLOW_DB_PASSWORD.
docker compose up --build -d
```

Services:

| Service | Local URL / role |
|---|---|
| Streamlit | `http://localhost:8501` |
| FastAPI | `http://localhost:8000` |
| FastAPI OpenAPI | `http://localhost:8000/docs` |
| MLflow | `http://localhost:5000` |
| Prefect UI | `http://localhost:4200` |
| PostgreSQL | Internal service for MLflow registry |
| monitor-scheduler | Runs the recurring Prefect monitor deployment |

Place CIC-IDS2017 files in the host `data/raw/` folder, then train inside the API container:

```bash
docker compose exec api python -m nids.cli train --data data/raw --skip-optuna
```

The host `data/raw/` folder is mounted read-only into the containers. Processed traffic, reference profiles, prediction events, model bundles, reports and artifacts live in named Docker volumes shared by the relevant services. MLflow proxies artifact uploads and downloads into the persistent `mlflow_artifacts` volume; PostgreSQL data uses `postgres_data`; Prefect state uses `prefect_data`. The API refreshes its in-memory model when the champion artifact is atomically replaced by a scheduled promotion. To generate a simulated traffic file inside the shared processed-data volume, run `docker compose exec api python -m nids.cli simulate --rows 1000 --scenario drift --output data/processed/traffic_latest.csv`.

Useful commands:

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f monitor-scheduler
docker compose down
# Removes containers and network only; persistent volumes remain.
docker compose down -v  # Destructive: also removes PostgreSQL's persisted registry database.
```

## 6. DVC dataset and pipeline versioning

Initialise DVC once, then add the raw dataset:

```bash
dvc init
dvc add data/raw
git add .dvc .dvcignore data/raw.dvc data/raw/.gitignore dvc.yaml config/model.yaml .gitignore
git commit -m "Track CIC-IDS2017 dataset with DVC"
```

Configure a remote (example only; fill in your own remote details):

```bash
dvc remote add -d storage s3://YOUR-BUCKET/nids-data
dvc push
```

Reproduce the declared training stage after confirming the MLflow server and environment are configured:

```bash
dvc repro
dvc metrics show
```

DVC tracks the raw dataset through its metadata/cache, the training command, relevant model configuration and the generated reference/metrics outputs. A remote is required to share the data cache with collaborators; do not push sensitive captured network traffic to an unapproved storage location.

## 7. Prefect orchestration and automated retraining

A one-off training flow can be started from Python:

```bash
python -c "from nids.orchestration.flow import training_flow; training_flow(data_path='data/raw', skip_optuna=True)"
```

For recurring monitoring, set `NIDS_MONITOR_CRON` in `.env` (default `*/30 * * * *`) and keep the Prefect server and scheduler containers running. The scheduler evaluates the configured `data/processed/traffic_latest.csv` path on each run. Replace that file with the latest flow batch from an approved source. The `labelled_retrain_path` is the labelled data used only when a trigger fires.

Create a single drifted demonstration batch:

```bash
python -m nids.cli simulate --rows 1000 --scenario drift --output data/processed/traffic_latest.csv
```

To run a continuously refreshed stream that cycles through baseline and drift scenarios (stop with `Ctrl+C`):

```bash
python scripts/run_demo_stream.py --rows 1000 --interval-seconds 30
```

In Docker Compose, run the stream inside the API container so the monitor scheduler sees the shared processed-data volume:

```bash
docker compose exec api python scripts/run_demo_stream.py --rows 1000 --interval-seconds 30
```

For a quick local demonstration, set `NIDS_MONITOR_CRON=*/1 * * * *` in `.env` before starting the scheduler. The simulation is synthetic. It is useful for checking the pipeline wiring, not for validating a detector. The scheduler compares features and model-output distributions to the saved training reference. A drift/performance trigger requests retraining, but the supervised training step is blocked when the configured retraining path has no labels. This avoids learning from unlabelled model predictions.

Manual trigger from a local shell (replace the token with the `.env` value):

```bash
curl -X POST \
  "http://localhost:8000/admin/monitor-and-retrain?current_data_path=data/processed/traffic_latest.csv&labelled_retrain_path=data/raw" \
  -H "X-Admin-Token: YOUR_LOCAL_ADMIN_TOKEN"
```

Tune thresholds in `config/app.yaml` and model acceptance criteria in `config/model.yaml`. Optional webhook alerting is configured using `NIDS_ALERT_WEBHOOK_URL`; the webhook receives a small JSON body containing `source`, `event`, `summary` and non-sensitive `details` fields.

## 8. Synthetic local smoke test

The repository includes `sample_data/synthetic_flows.csv`, which is generated from toy statistical patterns and intentionally labelled as synthetic. Use it only to test ingestion, the UI, and small training runs:

```bash
python -m nids.cli eda --data sample_data/synthetic_flows.csv
python -m nids.cli train --data sample_data/synthetic_flows.csv --skip-optuna
```

Synthetic class patterns are artificial and may be trivially separable. Never quote their test metrics as CIC-IDS2017 results or claim that they predict performance on real network traffic.

To generate a new demo stream:

```bash
python -m nids.cli simulate --rows 1000 --scenario baseline --output data/processed/traffic_latest.csv
python -m nids.cli simulate --rows 1000 --scenario drift --output data/processed/traffic_latest.csv
```

Supported scenarios: `baseline`, `drift`, `high_rate`, `benign_shift`.

## 9. Tests and code quality

```bash
pytest
ruff check src tests
python -m compileall -q src
```

Tests use synthetic fixtures and validate ingestion, schema handling, reproducible splitting, preprocessing, metrics, inference bundle loading, drift calculations and the API health endpoint. CI installs dependencies and runs these checks before building the application image.

## 10. API quick start

Single-flow request:

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"features":{"Destination Port":443,"Flow Duration":124000,"Total Fwd Packets":12,"Total Backward Packets":9}}'
```

Batch request:

```bash
curl -X POST http://localhost:8000/predict/batch \
  -H "Content-Type: application/json" \
  -d '{"records":[{"Destination Port":443,"Flow Duration":124000},{"Destination Port":22,"Flow Duration":5000}]}'
```

A subset of fields is accepted because absent fields are imputed by the fitted pipeline. This is convenient for demonstrations, but deployment integrations should validate that the upstream feature extraction process matches the model's expected CIC-IDS2017 flow schema. See [docs/api.md](docs/api.md) for feedback and administrative endpoint details.

## 11. Security and deployment considerations

This project is a local development and portfolio-grade MLOps implementation, not a pre-certified production intrusion prevention service.

Before deployment in an enterprise environment:

- Put the API and dashboards behind TLS, authentication/SSO, authorization and rate limiting. The local admin-token header is a demonstration control, not a complete identity system.
- Rotate all secrets; use a secret manager rather than plain environment files in production.
- Restrict upload size, file type, request size, network exposure and filesystem permissions. Keep raw traffic under approved retention and privacy policies.
- Run containers as non-root, scan images/dependencies, pin and verify a tested lockfile, and use approved base images.
- Secure PostgreSQL, MLflow, Prefect, model artifacts and DVC remotes. Do not expose their administrative interfaces publicly.
- Add capture-day/time-based holdout tests, calibration, threshold analysis, adversarial validation, explainability, drift baselines and a representative operational validation set before relying on model decisions.
- Keep a human review path for high-impact actions. Model predictions should not automatically block or quarantine production traffic without a separately engineered and validated enforcement layer.

### AWS Deployment
#### S3 Bucket

- Go AWS Console -> Create new IAM User (user_name)
- Attach policies -> AdministratorAccess (for this project).
- (user_name) -> Security Credentials pane -> Create Access Key -> CLI -> Create key.
- In project root terminal -> `aws configure` -> Paste access key ID and secret access key.
- Create an S3 bucket (Same name as in code) : Search `S3` -> Click `Create`
- Choose `AWS Region`, `Bucket Type (General purpose) `, `Bucket name`  
(All configs are in `networksecurity/constant/training_pipeline/__init__.py`)
- Run `uvicorn app:app --reload` in terminal.

#### EC2 Instance
- Create ECR repo
- Copy the URI of created repo
- In Github > Actions > New workflow > Search ECR or EC2
- Settings > Secrets and Variables > Actions > New Repo secret
- Add following secrets:
```bash
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_REGION
AWS_ECR_LOGIN_URI
ECR_REPOSITORY_NAME
```
- In AWS Console > New EC2 Instance > Name> Type (cpu etc.)
- Create key pair > Launch Instance > Connect using EC2 Instance
Security > Edit Inbound rules > Add rule:  
Type: Custom TCP  
Port Range: 8080  
Source: Anywhere  
- Save rule

## 12. Further documentation

- Official dataset: https://www.unb.ca/cic/datasets/ids-2017.html
- MLflow Model Registry: https://www.mlflow.org/docs/latest/registry/
- Evidently data drift: https://evidentlyai.github.io/evidently/
- Prefect 3 documentation: https://docs.prefect.io/v3/
- DVC pipelines: https://dvc.org/doc/user-guide/pipelines
- FastAPI: https://fastapi.tiangolo.com/
- Streamlit: https://docs.streamlit.io/
