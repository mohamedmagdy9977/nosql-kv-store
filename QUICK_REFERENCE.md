# ⚡ Quick Reference Card

## 📍 One-Liner Commands

### Setup (30 seconds)
```bash
# MongoDB with auth
docker run -d --name mongodb -p 27017:27017 -e MONGO_INITDB_ROOT_USERNAME=admin -e MONGO_INITDB_ROOT_PASSWORD=admin123 mongo:latest && sleep 5

# Start server
python3 app/server.py --port 5001 --multi-backend
```

### API Endpoints (Copy & Paste)
```bash
# Write
curl -X POST http://127.0.0.1:5001/set -d '{"key":"k","value":"v"}'

# Read
curl http://127.0.0.1:5001/get/k

# Delete
curl -X POST http://127.0.0.1:5001/delete/k

# Bulk
curl -X POST http://127.0.0.1:5001/bulk-set -d '{"items":{"k1":"v1","k2":"v2"}}'

# Compare
curl http://127.0.0.1:5001/compare | jq

# Sync
curl -X POST http://127.0.0.1:5001/sync

# Migrate
curl -X POST http://127.0.0.1:5001/migrate -d '{"source":"kv","target":"mongo"}'

# Health
curl http://127.0.0.1:5001/health
```

---

## 📚 Documentation

| Need | File |
|------|------|
| **Start Here** | AUTHENTICATED_SETUP.md |
| **Overview** | ENHANCEMENT_SUMMARY.md |
| **All Info** | COMPLETE_GUIDE.md |
| **5-Min Start** | QUICK_START.md |
| **Step-by-Step** | SETUP_MULTI_BACKEND.md |

---

## 🔐 Credentials

```
Host:     localhost:27017
Username: admin
Password: admin123
Database: nosql_db
Auth DB:  admin
```

**Full URI:**
```
mongodb://admin:admin123@localhost:27017/?authSource=admin
```

---

## 🐳 Docker Commands

```bash
# Start MongoDB
docker run -d --name mongodb -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=admin123 \
  mongo:latest

# Start Cassandra
docker run -d --name cassandra -p 9042:9042 cassandra:latest

# Check running
docker ps

# View logs
docker logs mongodb
docker logs cassandra

# Stop
docker stop mongodb cassandra

# Remove
docker rm mongodb cassandra
```

---

## 🚀 Server Commands

```bash
# Multi-backend (default auth)
python3 app/server.py --port 5001 --multi-backend

# Custom auth
python3 app/server.py --port 5001 --multi-backend \
  --mongo-uri "mongodb://user:pass@host:27017/?authSource=admin"

# With Cassandra hosts
python3 app/server.py --port 5001 --multi-backend \
  --cassandra-hosts host1 host2 host3

# KV only
python3 app/server.py --port 5001
```

---

## 📊 API Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | /set | Write to all backends |
| GET | /get/{key} | Read from primary |
| POST | /delete/{key} | Delete from all |
| POST | /bulk-set | Write multiple |
| GET | /compare | Check sync |
| POST | /sync | Auto-fix sync |
| POST | /migrate | Copy between |
| GET | /health | Status |

---

## ✅ Testing

```bash
# Unit tests
python3 -m pytest tests/ -v

# Benchmarks
python3 benchmarks/bench_write_throughput.py

# Manual test
curl -X POST http://127.0.0.1:5001/set -d '{"key":"test","value":"ok"}'
curl http://127.0.0.1:5001/get/test
```

---

## 🔧 Troubleshooting

```bash
# Port in use?
lsof -i :5001

# MongoDB down?
docker logs mongodb

# Check sync
curl http://127.0.0.1:5001/compare | jq

# Need sync?
curl -X POST http://127.0.0.1:5001/sync
```

---

## 📁 Project Structure

```
app/
  ├── server.py         ← Main server
  ├── multi_backend.py  ← Sync engine
  ├── storage.py        ← KV store
  └── ...

tests/                  ← Unit tests

benchmarks/             ← Performance tests

docs/ (*.md files)      ← Guides
```

---

## 🎯 Common Tasks

### Full Workflow
```bash
# 1. Start backends
docker run -d --name mongodb ... mongo:latest
docker run -d --name cassandra ... cassandra:latest
sleep 30

# 2. Start server
python3 app/server.py --port 5001 --multi-backend

# 3. Write
curl -X POST /set -d '{"key":"user:1","value":{"name":"Alice"}}'

# 4. Read
curl /get/user:1

# 5. Check sync
curl /compare

# 6. Auto-sync if needed
curl -X POST /sync

# 7. Done!
```

### Migrate Data
```bash
# KV to MongoDB
curl -X POST /migrate -d '{"source":"kv","target":"mongo"}'

# All to all
curl -X POST /migrate -d '{"source":"kv","target":"all"}'
```

### Clean State
```bash
# Delete all
curl -X POST /delete/<key> for each key

# Or restart server
kill <server_pid>
rm data/*.json data/*.log
python3 app/server.py --port 5001 --multi-backend
```

---

## 🚨 Error Messages & Fixes

| Error | Fix |
|-------|-----|
| `Connection refused` | Start MongoDB: `docker run ... mongo` |
| `Authentication failed` | Check credentials: admin/admin123 |
| `Port already in use` | Use different port: `--port 5002` |
| `Cassandra unavailable` | Optional - can run without it |
| `Backends out of sync` | Run: `curl -X POST /sync` |

---

## 💾 File Changes

**Modified:**
- `app/multi_backend.py` - MongoDB auth URI
- `app/server.py` - MongoDB auth URI (2 places)

**Created:**
- `AUTHENTICATED_SETUP.md` - Full auth guide
- `ENHANCEMENT_SUMMARY.md` - What changed
- `SETUP_COMPLETE.md` - Overview

**Deleted:** 20+ old/duplicate files

---

## 🎓 Learn More

```bash
# Full guide
cat AUTHENTICATED_SETUP.md

# All features
cat COMPLETE_GUIDE.md

# Quick start
cat QUICK_START.md

# Multi-backend details
cat MULTI_BACKEND.md
```

---

**Ready to go!** 🚀

Start with: `AUTHENTICATED_SETUP.md`
