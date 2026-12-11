# Small, reproducible image that runs the SARB ingestion job.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=container \
    BRONZE_PATH=/app/data/bronze

WORKDIR /app

# Install dependencies and the package first so Docker can cache this layer.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

COPY config ./config

# Run as a non-root user; secrets are NOT copied in, they arrive at runtime.
RUN useradd --create-home appuser && mkdir -p /app/data && chown -R appuser /app/data
USER appuser

CMD ["python", "-m", "sarb_market_monitor.ingestion.sarb_job"]
