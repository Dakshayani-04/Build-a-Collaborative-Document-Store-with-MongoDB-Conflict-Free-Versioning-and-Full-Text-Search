FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy entire backend
COPY . .

# Create data directory
RUN mkdir -p /app/data

# Run the ingestion worker
CMD ["python", "-m", "worker.ingestion_worker"]
