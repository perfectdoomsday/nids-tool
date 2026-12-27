# Network Intrusion Detection System (NIDS)

### Machine Learning-Based Network Traffic Classification

An end-to-end Machine Learning and MLOps project that classifies labelled network traffic records using supervised learning algorithms.

The project implements a modular ML pipeline covering data ingestion, data validation, preprocessing, model training, hyperparameter tuning, experiment tracking, and prediction through a FastAPI REST API.

**Dataset:** 

**Primary Goal:** Classify network traffic records into their respective categories, such as benign and malicious traffic, using machine learning.

---

## Key Features

- **Data Ingestion:** Import labelled CSV datasets into MongoDB and retrieve data for model development.
- **Data Validation:** Validate dataset structure and perform statistical data drift analysis using the Kolmogorov-Smirnov test.
- **Data Preprocessing:** Handle missing values using K-Nearest Neighbors (KNN) Imputation.
- **Model Training:** Train and compare multiple supervised classification algorithms.
- **Hyperparameter Optimization:** Use GridSearchCV with Stratified K-Fold cross-validation.
- **Model Evaluation:** Evaluate classification performance using Precision, Recall, and Macro F1-score.
- **Experiment Tracking:** Track training experiments and performance metrics using MLflow and DagsHub.
- **Model Persistence:** Save trained models and preprocessing objects for reuse.
- **REST API:** Serve predictions through FastAPI.
- **Containerization:** Package the application using Docker.

---

## Machine Learning Models

The training pipeline compares the following classification algorithms:

| Algorithm | Description |
|---|---|
| Random Forest | Ensemble learning using multiple decision trees |
| Decision Tree | Tree-based classification |
| Gradient Boosting | Sequential boosting-based classification |
| Logistic Regression | Linear classification algorithm |
| AdaBoost | Adaptive boosting ensemble |

### Hyperparameter Tuning

GridSearchCV is used to identify suitable hyperparameters for the classification models.

The evaluation workflow uses:

- Stratified K-Fold Cross-Validation.
- Macro F1-score for model selection.
- A separate held-out test dataset for final evaluation.

### Evaluation Metrics

The selected model is evaluated using:

| Metric | Purpose |
|---|---|
| Precision | Measures the proportion of correct positive predictions |
| Recall | Measures the proportion of actual positive records detected |
| Macro F1-score | Measures the balance between precision and recall across classes |

Macro averaging helps account for class imbalance by assigning equal importance to each class.

---

## Project Architecture

```text
nids-tool/
│
├── Network_Data/
│   └── phishingData.csv
│
├── data_schema/
│   └── schema.yaml
│
├── networksecurity/
│   ├── components/
│   │   ├── data_ingestion.py
│   │   ├── data_validation.py
│   │   ├── data_transformation.py
│   │   └── model_trainer.py
│   │
│   ├── constants/
│   │   └── training_pipeline/
│   │
│   ├── entity/
│   │   ├── artifact_entity.py
│   │   └── config_entity.py
│   │
│   ├── pipeline/
│   │   └── training_pipeline.py
│   │
│   ├── utils/
│   │   ├── main_utils/
│   │   │   └── utils.py
│   │   └── ml_utils/
│   │       ├── metric/
│   │       └── models/
│   │
│   ├── exception/
│   └── logging/
│
├── final_model/
│   ├── model.pkl
│   └── preprocessor.pkl
│
├── Artifacts/
├── prediction_output/
├── templates/
│
├── app.py
├── main.py
├── push_data.py
├── Dockerfile
├── requirements.txt
├── setup.py
└── README.md
```

---

## Technology Stack

**Programming Language:** Python

**Data Processing:** Pandas, NumPy

**Machine Learning:** Scikit-learn

**Database:** MongoDB

**Experiment Tracking:** MLflow, DagsHub

**API Development:** FastAPI

**Containerization:** Docker

**Statistical Analysis:** SciPy

---

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/perfectdoomsday/nids-tool.git

cd nids-tool
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

Windows:

```bash
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Ensure the requirements file includes these direct dependencies used by the existing application:

```text
pymongo
certifi
Jinja2
```

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
MONGO_URI=your_mongodb_connection_string
```

Configure MongoDB credentials securely. Never commit actual database credentials to GitHub.

### 5. Configure your dataset

Place your labelled dataset inside the `Network_Data/` directory.

Before executing the pipeline, update the following according to your dataset:

- Dataset filepath in `push_data.py`.
- Target column and dataset filename in `networksecurity/constants/training_pipeline/__init__.py`.
- Expected dataset columns in `data_schema/schema.yaml`.

Ensure the target labels are properly encoded and the feature columns are numeric.

### 6. Upload the dataset to MongoDB

```bash
python push_data.py
```

This script converts CSV records into JSON documents and inserts them into MongoDB.

### 7. Run the training pipeline

```bash
python main.py
```

The training workflow executes:

1. Data ingestion from MongoDB.
2. Data validation and drift analysis.
3. Feature preprocessing and missing-value handling.
4. Model training and hyperparameter tuning.
5. Classification model evaluation.
6. Model persistence and MLflow experiment tracking.

The trained model and preprocessing objects are saved locally.

---

## Running the FastAPI Application

Start the application:

```bash
python app.py
```

Alternatively:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

Open the interactive API documentation:

```text
http://localhost:8000/docs
```

### Available API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Redirects to API documentation |
| GET | `/train` | Initiates the training pipeline |
| POST | `/predict` | Accepts a CSV file and generates predictions |

### Prediction Workflow

The prediction endpoint:

1. Accepts a CSV file containing input features.
2. Loads the saved preprocessing object.
3. Loads the trained classification model.
4. Processes the uploaded records.
5. Generates predictions.
6. Appends predictions to the input records.
7. Exports the results to `prediction_output/output.csv`.
8. Displays the results as an HTML table.

Example API request:

```bash
curl -X POST "http://localhost:8000/predict" \
  -F "file=@test_data.csv"
```

The uploaded file must contain the expected feature columns in the format used during training.

---

## Docker Deployment

Build the Docker image:

```bash
docker build -t nids-tool .
```

Run the container:

```bash
docker run --env-file .env -p 8000:8000 nids-tool
```

Access the API documentation:

```text
http://localhost:8000/docs
```

Ensure MongoDB is accessible from the Docker container and that the required environment variables are configured.

---

## Experiment Tracking

MLflow is integrated with DagsHub to record model training experiments.

The tracking workflow records:

- Cross-validation Macro F1-score.
- Test Macro F1-score.
- Test precision.
- Test recall.
- Trained model artifacts.

This enables comparison of experiments and inspection of model performance.

Configure DagsHub authentication and repository settings before running the experiment tracking workflow.

---

## Project Limitations

- This project performs offline classification on labelled CSV records.
- It does not currently capture live network packets.
- It does not independently monitor network interfaces.
- It does not block malicious network traffic.
- Performance depends on dataset quality, class distribution and evaluation methodology.

The evaluation results should be interpreted as performance on the selected historical dataset and test split, not as proof of real-world network detection capability.

---

## Future Improvements

- Add confusion matrix and per-class classification reports.
- Implement additional feature engineering techniques.
- Explore XGBoost and LightGBM classifiers.
- Add automated unit and integration tests.
- Improve model monitoring and dataset drift handling.
- Add real-time traffic ingestion and prediction capabilities.
- Implement model versioning and controlled model deployment.

---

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

## Author

GitHub: https://github.com/perfectdoomsday

Project: https://github.com/perfectdoomsday/nids-tool