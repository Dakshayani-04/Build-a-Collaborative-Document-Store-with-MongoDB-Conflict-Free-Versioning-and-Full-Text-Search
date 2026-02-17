FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
COPY app.py ./
RUN mkdir -p /var/log/app && chown -R root:root /var/log/app
ENV PORT=3003
EXPOSE 3003
CMD ["python", "app.py"]
