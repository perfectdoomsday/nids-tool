FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt pyproject.toml ./
COPY src ./src
RUN pip install --upgrade pip && pip install -r requirements.txt && pip install --no-deps -e .
COPY config ./config
COPY scripts ./scripts
COPY docs ./docs
COPY sample_data ./sample_data
RUN useradd --create-home --uid 10001 appuser && \
    mkdir -p data/raw data/processed data/reference data/predictions models reports artifacts /home/appuser/.prefect && \
    chown -R appuser:appuser /app /home/appuser/.prefect
USER appuser
EXPOSE 8000 8501
CMD ["uvicorn", "nids.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
