from flask import Flask, request, jsonify
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
import logging
import os
import sys
from datetime import datetime
import json

app = Flask(__name__)

REQUEST_COUNTER = Counter('http_requests_total', 'Total HTTP requests', ['method', 'path'])

log_dir = '/var/log/app'
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, 'app.log')

handler = logging.FileHandler(log_file)
formatter = logging.Formatter('%(message)s')
handler.setFormatter(formatter)
logger = logging.getLogger('app_logger')
logger.setLevel(logging.INFO)
logger.addHandler(handler)

SERVICE_NAME = os.environ.get('SERVICE_NAME', 'product-service')

def write_log(level, message):
    entry = {
        'level': level,
        'message': message,
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }
    logger.info(json.dumps(entry))

@app.route('/health')
def health():
    REQUEST_COUNTER.labels(method='GET', path='/health').inc()
    return jsonify({'status': 'ok'})

@app.route('/')
def index():
    REQUEST_COUNTER.labels(method='GET', path='/').inc()
    entry = {
        'level': 'info',
        'message': 'Hello from {}'.format(SERVICE_NAME),
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }
    logger.info(json.dumps(entry))
    return jsonify({'service': SERVICE_NAME})

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '3002'))
    app.run(host='0.0.0.0', port=port)
