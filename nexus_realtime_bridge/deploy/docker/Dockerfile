FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONPATH=/app

# OPTIMIZATION: Use Gunicorn with Uvicorn Workers
# -w: Number of workers (usually 2 x CPU + 1)
# -k: Worker class (Uvicorn for Async)
# --bind: Port
CMD ["gunicorn", "nexus_realtime_bridge.src.api.main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--log-level", "warning"]