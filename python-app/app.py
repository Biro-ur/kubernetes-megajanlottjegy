import os
import socket
import time
import requests
from flask import Flask, jsonify, request
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)
VERSION = "2.0"


@app.route("/api/message")
def message():
    return jsonify(message="Hello from Python! (version 2.0)", application="Kubernetes homework")


@app.route("/api/info")
def info():
    return jsonify(hostname=socket.gethostname(), version=VERSION)


def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0:
            return False
    return True


@app.route("/api/compute")
def compute():
    seconds = min(float(request.args.get("seconds", 5)), 15)
    start = time.time()
    n, count = 2, 0
    while time.time() - start < seconds:
        if is_prime(n):
            count += 1
        n += 1
    return jsonify(hostname=socket.gethostname(),
                   execution_time=round(time.time() - start, 2),
                   calculation="prime numbers",
                   result=count)


@app.route("/health")
def health():
    return "OK", 200

def load_generator():
    url = os.environ["BACKEND_URL"]
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = float(os.environ["COMPUTE_DURATION"])
    concurrent = int(os.environ["CONCURRENT_REQUESTS"])
    print(f"Load generator started: url={url} interval={interval}s "
          f"duration={duration}s concurrent={concurrent}", flush=True)

    def send_request():
        r = requests.get(f"{url}/api/compute", params={"seconds": duration},
                         timeout=duration + 30)
        return r.json()

    with ThreadPoolExecutor(max_workers=concurrent) as pool:
        while True:
            futures = [pool.submit(send_request) for _ in range(concurrent)]
            for f in futures:
                try:
                    data = f.result()
                    print(f"OK host={data['hostname']} time={data['execution_time']}s", flush=True)
                except Exception as e:
                    print(f"ERROR {e}", flush=True)
            time.sleep(interval)

if __name__ == "__main__":
    mode = os.environ.get("APP_MODE", "server")
    if mode == "server":
        app.run(host="0.0.0.0", port=5000, threaded=True)
    elif mode == "load-generator":
        load_generator()
