FROM apache/airflow:2.8.1-python3.11

USER root

# Install system dependencies if required
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

USER airflow

# Install Python packages needed by Airflow tasks
COPY ../backend/requirements.txt /tmp/backend-requirements.txt
RUN pip install --no-cache-dir requests psycopg2-binary
