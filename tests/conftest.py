import pytest
import subprocess
import time
import requests
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def start_server(port, data_dir):
    """Start a server and wait for it to be ready."""
    data_file = os.path.join(data_dir, f'data_{port}.json')
    wal_file = os.path.join(data_dir, f'wal_{port}.log')
    p = subprocess.Popen(
        ['python3', 'app/server.py', '--host', '127.0.0.1', '--port', str(port), 
         '--data', data_file, '--wal', wal_file],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait for server to be ready
    for attempt in range(30):
        try:
            r = requests.get(f'http://127.0.0.1:{port}/health', timeout=1)
            if r.status_code == 200:
                return p
        except Exception:
            pass
        time.sleep(0.2)
    
    p.kill()
    raise Exception(f'Server on port {port} failed to start after 6 seconds')

@pytest.fixture
def server_5001(tmp_path):
    """Fixture that provides a running server on port 5001."""
    p = start_server(5001, str(tmp_path))
    yield p
    try:
        p.terminate()
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()

@pytest.fixture
def server_5002(tmp_path):
    """Fixture that provides a running server on port 5002."""
    p = start_server(5002, str(tmp_path))
    yield p
    try:
        p.terminate()
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()
