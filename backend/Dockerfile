FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    fastapi uvicorn python-multipart openpyxl python-docx

COPY backend/ backend/
COPY etl/ etl/
COPY data/db/health.sqlite data/db/health.sqlite
COPY data/geo/ data/geo/

EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
