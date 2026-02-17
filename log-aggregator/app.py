from flask import Flask, request, jsonify
from collections import deque
import os

app = Flask(__name__)
store = deque(maxlen=10)

@app.route('/health')
def health():
    return 'ok'

@app.route('/logs', methods=['POST'])
def receive_log():
    try:
        obj = request.get_json(force=True)
    except Exception:
        return 'bad request', 400
    # minimal validation
    if not all(k in obj for k in ('level','message','timestamp')):
        return 'missing fields', 400
    # store enriched fields if present
    store.append(obj)
    return '', 202

@app.route('/logs', methods=['GET'])
def list_logs():
    return jsonify(list(store))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8080'))
    app.run(host='0.0.0.0', port=port)
