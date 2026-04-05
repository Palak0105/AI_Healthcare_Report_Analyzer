FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV FLASK_APP=run:app

RUN mkdir -p data/uploads data/cache/embeddings

EXPOSE 5000

# Single worker: in-memory report store is per-process. Scale out with Redis + multiple workers.
CMD ["gunicorn", "--workers", "1", "--threads", "8", "-b", "0.0.0.0:5000", "run:app"]
