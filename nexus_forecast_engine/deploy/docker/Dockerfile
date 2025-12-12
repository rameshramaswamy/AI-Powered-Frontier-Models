FROM python:3.10-slim

# Install system dependencies for PDF generation and compilation
RUN apt-get update && apt-get install -y \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy Requirements
COPY nexus_forecast_engine/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Phase 1 (Core) and Phase 2 (Forecast) code
# We need Phase 1 because we import 'nexus_data_fabric' logger
COPY nexus_data_fabric /app/nexus_data_fabric
COPY nexus_forecast_engine /app/nexus_forecast_engine

# Set Python Path
ENV PYTHONPATH=/app

# Default Command: Run the daily pipeline
CMD ["python", "-m", "nexus_forecast_engine.src.pipeline.daily_run"]