import os
import time
import threading
import requests
from flask import Flask, Response

SCRAPE_URL = os.environ.get('SCRAPE_URL', 'http://localhost:3001/metrics')
SERVICE_NAME = os.environ.get('SERVICE_NAME', 'unknown')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'development')
LISTEN_PORT = int(os.environ.get('LISTEN_PORT', '9100'))
INTERVAL = int(os.environ.get('SCRAPE_INTERVAL', '15'))

app = Flask(__name__)
latest = ''
lock = threading.Lock()

def enrich_metrics(text):
    out_lines = []
    for line in text.splitlines():
        if not line or line.startswith('#'):
            out_lines.append(line)
            continue
        # metric line
        if '{' in line:
            name, rest = line.split('{', 1)
            labels, value = rest.split('}', 1)
            # append our labels
            if labels.strip():
                labels = labels + ',' + f'service_name="{SERVICE_NAME}",environment="{ENVIRONMENT}"'
            else:
                labels = f'service_name="{SERVICE_NAME}",environment="{ENVIRONMENT}"'
            out_lines.append(f'{name}{{{labels}}}{value}')
        else:
            # no labels
            if ' ' in line:
                parts = line.split(' ', 1)
                out_lines.append(f'{parts[0]}{{service_name="{SERVICE_NAME}",environment="{ENVIRONMENT}"}} {parts[1]}')
            else:
                out_lines.append(line)
    return '\n'.join(out_lines) + '\n'

def scrape_loop():
    global latest
    while True:
        try:
            r = requests.get(SCRAPE_URL, timeout=5)
            if r.status_code == 200:
                enriched = enrich_metrics(r.text)
                with lock:
                    latest = enriched
        except Exception:
            pass
        time.sleep(INTERVAL)

@app.route('/metrics')
def metrics():
    with lock:
        data = latest
    return Response(data, mimetype='text/plain')

@app.route('/health')
def health():
    return 'ok'

if __name__ == '__main__':
    t = threading.Thread(target=scrape_loop, daemon=True)
    t.start()
    app.run(host='0.0.0.0', port=LISTEN_PORT)
