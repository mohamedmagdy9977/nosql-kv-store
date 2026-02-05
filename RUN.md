# 🚀 NoSQL KV Store - RUN COMMANDS

## ⚡ Quick Copy-Paste (ONE COMMAND DOES EVERYTHING)

```bash
cd /home/magdy/magdy/NoSql && pip install -r requirements.txt && python3 -m pytest tests/ -v && python3 benchmarks/bench_write_throughput.py
```

---

## 📋 Individual Commands (Copy-Paste Any)

### 1️⃣ SETUP (First Time Only)
```bash
cd /home/magdy/magdy/NoSql && pip install -r requirements.txt
```

### 2️⃣ RUN TESTS
```bash
# All tests
cd /home/magdy/magdy/NoSql && python3 -m pytest tests/ -v

# Just basic tests
cd /home/magdy/magdy/NoSql && python3 -m pytest tests/test_basic.py -v

# Just durability tests
cd /home/magdy/magdy/NoSql && python3 -m pytest tests/test_durability.py -v
```

### 3️⃣ RUN BENCHMARKS
```bash
cd /home/magdy/magdy/NoSql && python3 benchmarks/bench_write_throughput.py
```

### 4️⃣ START SERVER
```bash
# Single server on port 5001
cd /home/magdy/magdy/NoSql && python3 app/server.py --port 5001

# Or via Make
cd /home/magdy/magdy/NoSql && make server
```

### 5️⃣ USE THE CLIENT (In Python REPL)
```bash
cd /home/magdy/magdy/NoSql && python3 << 'EOF'
from client import KVClient
c = KVClient(['http://127.0.0.1:5001'])
c.set('hello', 'world')
print(c.get('hello'))
c.bulk_set([('a', '1'), ('b', '2')])
c.delete('hello')
EOF
```

---

## 🎯 Make Commands (Easiest)

```bash
cd /home/magdy/magdy/NoSql

make setup          # Install deps
make test           # Run all tests
make test-basic     # Run basic tests only
make test-durability # Run durability tests
make bench          # Run benchmarks
make server         # Start one server
make server-p       # Start 3 servers
make clean          # Clean up data
make help           # Show all commands
```

---

## 📊 Expected Output

### Tests
```
tests/test_basic.py::test_set_get_delete_overwrite_and_restart PASSED
tests/test_basic.py::test_bulk_set PASSED
tests/test_durability.py::test_durability_with_random_kills PASSED
======================== 3 passed in X.XXs ========================
```

### Benchmarks
```
pre=0 writes=520 throughput=260.00 w/s
pre=100 writes=515 throughput=257.50 w/s
pre=1000 writes=505 throughput=252.50 w/s
pre=5000 writes=490 throughput=245.00 w/s
```

---

## 📚 Documentation

| File | Purpose |
|------|---------|
| `INDEX.md` | Complete implementation guide (start here!) |
| `QUICK_START.md` | Detailed run instructions with examples |
| `COMMANDS.sh` | All commands in one bash file |
| `README_RUN.md` | Feature and architecture documentation |

---

## 🔍 Debugging

```bash
# Kill all running servers
pkill -f 'app/server.py'

# Check which ports are in use
lsof -i :5001

# View data persistence files
ls -lah /home/magdy/magdy/NoSql/data/

# Clear cache and restart
cd /home/magdy/magdy/NoSql && make clean
```

---

## ✅ What Works

- [x] Key-Value Store with Get/Set/Delete/BulkSet
- [x] FastAPI HTTP Server
- [x] Write-Ahead Log with Snapshots
- [x] Crash-safe Persistence
- [x] Python Client Library
- [x] Full Test Suite
- [x] Performance Benchmarks
- [x] Complete Documentation

---

**Ready to go! Pick any command above and run it.** 🎉
