FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Don't run as root (best practice for production images)
RUN adduser --system --no-create-home appuser
USER appuser

EXPOSE 8000
# Modern default: uvicorn directly with --workers (no gunicorn needed).
# Gunicorn variant: package `uvicorn-worker` + `-k uvicorn_worker.UvicornWorker`
# (the old class `uvicorn.workers.UvicornWorker` is deprecated).
CMD ["uvicorn", "app:app", \
     "--workers", "2", \
     "--host", "0.0.0.0", "--port", "8000"]
