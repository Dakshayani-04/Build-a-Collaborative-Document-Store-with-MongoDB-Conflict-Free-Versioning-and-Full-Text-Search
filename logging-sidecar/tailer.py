import os
import time
import json
import requests
import threading
from flask import Flask

LOG_FILE = os.environ.get('LOG_FILE', '/var/log/app/app.log')
SERVICE_NAME = os.environ.get('SERVICE_NAME', 'unknown')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'development')
AGG_URL = os.environ.get('LOG_AGGREGATOR_URL', 'http://log-aggregator:8080/logs')
HEALTH_PORT = int(os.environ.get('LOG_HEALTH_PORT', '8081'))

app = Flask(__name__)

@app.route('/health')
def health():
    return 'ok'

def run_health():
    app.run(host='0.0.0.0', port=HEALTH_PORT)

def follow(file):
    file.seek(0, os.SEEK_END)
    while True:
        line = file.readline()
        if not line:
            time.sleep(0.5)
            continue
        yield line

def enrich_and_send(line):
    try:
        obj = json.loads(line)
    except Exception:
        return
    obj['service_name'] = SERVICE_NAME
    obj['environment'] = ENVIRONMENT
    try:
        requests.post(AGG_URL, json=obj, timeout=5)
    except Exception:
        # best-effort; drop on failure
        pass

def main():
    # start health server
    t = threading.Thread(target=run_health, daemon=True)
    t.start()
    # Ensure file exists
    while not os.path.exists(LOG_FILE):
        time.sleep(0.5)
    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        for line in follow(f):
            enrich_and_send(line.strip())

if __name__ == '__main__':
    main()
