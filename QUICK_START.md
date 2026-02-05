# NoSQL KV Store - Complete Run Guide

## One-Line Setup & Run Everything

```bash
cd /home/magdy/magdy/NoSql && \
pip install -r requirements.txt && \
python3 -m pytest tests/ -v && \
python3 benchmarks/bench_write_throughput.py
```

Or use the provided script:
```bash
cd /home/magdy/magdy/NoSql && python3 run_all.py
```

---

## Step-by-Step Commands

### 1. Install Dependencies
```bash
cd /home/magdy/magdy/NoSql
pip install -r requirements.txt
```

**What gets installed:**
- fastapi, uvicorn, pydantic - web framework
- requests - HTTP client  
- pytest - testing framework
- pymongo, cassandra-driver - optional backends

---

### 2. Run All Tests
```bash
cd /home/magdy/magdy/NoSql
python3 -m pytest tests/ -v
```

**What runs:**
- `tests/test_basic.py` - Basic functionality (get, set, delete, bulk_set, overwrite)
- `tests/test_durability.py` - Durability with server kills

**Expected output:**
```
tests/test_basic.py::test_set_get_delete_overwrite_and_restart PASSED
tests/test_basic.py::test_bulk_set PASSED
tests/test_durability.py::test_durability_with_random_kills PASSED
======================== 3 passed in X.XXs ========================
```

---

### 3. Run Specific Test
```bash
# Run just one test
python3 -m pytest tests/test_basic.py::test_set_get_delete_overwrite_and_restart -v

# Run just basic tests
python3 -m pytest tests/test_basic.py -v

# Run just durability tests
python3 -m pytest tests/test_durability.py -v

# Run with coverage
python3 -m pytest tests/ --cov=app --cov-report=html
```

---

### 4. Run Benchmarks
```bash
cd /home/magdy/magdy/NoSql
python3 benchmarks/bench_write_throughput.py
```

**What it measures:**
- Write throughput (writes/second) at different dataset sizes
- Sizes: 0, 100, 1000, 5000 pre-populated keys
- Test duration: 2 seconds per size
- Payload: small (single character) values

**Expected output:**
```
pre=0 writes=500+ throughput=250+ w/s
pre=100 writes=490+ throughput=245+ w/s
pre=1000 writes=480+ throughput=240+ w/s
pre=5000 writes=450+ throughput=225+ w/s
```

---

### 5. Start a Server Manually
```bash
# Start on port 5001
python3 app/server.py --port 5001

# Or with explicit paths
python3 app/server.py \
  --host 127.0.0.1 \
  --port 5001 \
  --data data/data_5001.json \
  --wal data/wal_5001.log
```

Server will start on `http://127.0.0.1:5001`

Available endpoints:
- `GET /health` - Health check
- `GET /get/{key}` - Get value
- `POST /set` - Set value (JSON: `{"key": "k", "value": "v"}`)
- `POST /delete/{key}` - Delete key
- `POST /bulk_set` - Bulk set (JSON: `{"items": [[k1, v1], [k2, v2]]}`)

---

### 6. Interact with Server via Python Client
```bash
cd /home/magdy/magdy/NoSql
python3
```

```python
from client import KVClient

# Connect to server
c = KVClient(['http://127.0.0.1:5001'])

# Set a value
c.set('hello', 'world')

# Get a value
print(c.get('hello'))  # 'world'

# Delete a key
c.delete('hello')

# Get returns None for deleted key
print(c.get('hello'))  # None

# Bulk set multiple keys
c.bulk_set([('a', '1'), ('b', '2'), ('c', '3')])
print(c.get('a'))  # '1'
```

---

### 7. Use Make Commands (Shortcuts)
```bash
cd /home/magdy/magdy/NoSql

make help           # Show all available commands
make setup          # Install dependencies
make test           # Run all tests
make test-basic     # Run only basic tests
make test-durability # Run durability tests
make bench          # Run benchmarks
make server         # Start server on port 5001
make server-p       # Start 3 servers (5001, 5002, 5003) for clustering
make clean          # Remove all data files and caches
```

---

## Project Structure

```
/home/magdy/magdy/NoSql/
├── app/
│   ├── __init__.py
│   ├── server.py              # FastAPI server with storage
│   └── storage.py             # WAL + snapshot storage engine
├── tests/
│   ├── conftest.py            # Pytest fixtures (server startup)
│   ├── test_basic.py          # Basic functionality tests
│   └── test_durability.py     # Durability/crash tests
├── benchmarks/
│   └── bench_write_throughput.py  # Write throughput benchmark
├── client.py                  # KVClient class for connecting to server
├── requirements.txt           # Python dependencies
├── Makefile                   # Command shortcuts
├── setup.sh                   # Setup script
├── run_all.py                 # All-in-one runner
└── README_RUN.md              # This file
```

---

## Features Implemented

✅ **Storage**
- Write-Ahead Log (WAL) with append-only format
- Synchronous fsync on every write for durability
- Periodic snapshots for data compaction
- Crash-safe operations

✅ **Server**
- FastAPI-based HTTP server
- Endpoints for Get, Set, Delete, Bulk Set
- Health check endpoint
- Request/response validation with Pydantic

✅ **Client**
- KVClient class with Get, Set, Delete, BulkSet methods
- Automatic node discovery and failover
- Error handling and retries

✅ **Tests**
- Basic functionality (get, set, delete, overwrite)
- Bulk operations
- Server restart persistence
- Durability with random kills

✅ **Benchmarks**
- Write throughput measurement
- Pre-populated data scaling tests
- Throughput degradation analysis

---

## Debugging

### Server won't start?
```bash
# Check if port is in use
lsof -i :5001

# Kill existing server
pkill -f 'app/server.py'

# Try starting with debug output
python3 app/server.py --port 5001 2>&1
```

### Tests hanging?
```bash
# Kill any orphaned server processes
pkill -f 'app/server.py'

# Clear pytest cache
rm -rf .pytest_cache

# Run tests again
pytest tests/ -v -s
```

### Check data persistence
```bash
# Files are stored in data/ directory
ls -lah data/

# View WAL file (JSON lines)
cat data/wal_5001.log

# View snapshot (JSON)
cat data/data_5001.json | python3 -m json.tool
```

---

## Next Steps (Future Enhancements)

- [ ] Clustering with replication (primary + 2 secondaries)
- [ ] Leader election on primary failure  
- [ ] Full-text search with inverted indexes
- [ ] Word embeddings for semantic search
- [ ] Master-less replication topology
- [ ] Concurrent ACID tests with bulk writes
- [ ] Power loss simulation (random fsync failures)
- [ ] Compression for large values
- [ ] TTL (time-to-live) for keys

---

## Support

For issues or questions:
1. Check the test output carefully
2. Review the logs in the console output
3. Verify all dependencies are installed: `pip list | grep -E 'fastapi|uvicorn|pydantic|pytest|requests'`
4. Ensure ports 5001-5003 and 5010 are available

---

**Created**: February 2026  
**Updated**: February 5, 2026
