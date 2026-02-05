import subprocess
import time
import os
import threading
import sys
import requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from client import KVClient

SERVER_PY = 'app/server.py'

def start_server(port, data_dir):
    data_file = os.path.join(data_dir, f'data_{port}.json')
    wal_file = os.path.join(data_dir, f'wal_{port}.log')
    p = subprocess.Popen(['python3', SERVER_PY, '--host', '127.0.0.1', '--port', str(port), '--data', data_file, '--wal', wal_file], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    # Wait for server to be ready
    for attempt in range(30):
        try:
            r = requests.get(f'http://127.0.0.1:{port}/health', timeout=1)
            if r.status_code == 200:
                return p
        except Exception:
            pass
        time.sleep(0.2)
    raise Exception(f'Server on port {port} failed to start')
    return p

if __name__=='__main__':
    data_dir = 'bench_data'
    os.makedirs(data_dir, exist_ok=True)
    p = start_server(5010, data_dir)
    try:
        client = KVClient(['http://127.0.0.1:5010'])

        sizes = [0,100,1000,5000]
        for s in sizes:
            # pre-populate
            for i in range(s):
                client.set(f'pre{i}', 'x'*100)
            # benchmark writes for 2 seconds
            start = time.time()
            count = 0
            while time.time() - start < 2.0:
                client.set(f'k{count}', 'v')
                count += 1
            t = time.time() - start
            print(f'pre={s} writes={count} throughput={count/t:.2f} w/s')
    finally:
        p.terminate()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
