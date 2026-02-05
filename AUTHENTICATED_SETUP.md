# 🔐 Authenticated MongoDB Setup Guide

This guide shows how to set up the multi-backend system with **authenticated MongoDB**.

## Default Credentials

```
Username: admin
Password: admin123
URI: mongodb://admin:admin123@localhost:27017/?authSource=admin
```

---

## Quick Start (Docker - 2 minutes)

### 1. Start MongoDB with Authentication

```bash
docker run -d \
  --name mongodb \
  -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=admin123 \
  mongo:latest

# Wait for it to start
sleep 5

# Verify it's running
docker logs mongodb | grep "Listening on"
```

### 2. Start Cassandra (Optional)

```bash
docker run -d \
  --name cassandra \
  -p 9042:9042 \
  cassandra:latest

# Wait for it to be ready (takes ~30 seconds)
sleep 30
```

### 3. Start the Multi-Backend Server

```bash
cd /home/magdy/magdy/NoSql
python3 app/server.py --port 5001 --multi-backend
```

You should see:
```
[INFO] Multi-backend storage initialized successfully
```

### 4. Test It Works

```bash
# Write data
curl -X POST http://127.0.0.1:5001/set \
  -H "Content-Type: application/json" \
  -d '{"key":"test","value":"hello"}'

# Check sync status
curl http://127.0.0.1:5001/compare | jq '.backends'

# Expected output: {"kv": 1, "mongo": 1, "cassandra": 1}
```

---

## Full Installation

### Prerequisites

```bash
pip3 install -r requirements.txt
```

### MongoDB Setup

#### Option A: Docker (Recommended)

```bash
# Start MongoDB with auth
docker run -d \
  --name mongodb \
  -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=admin123 \
  mongo:latest

# Test connection
docker exec mongodb mongosh -u admin -p admin123 --authenticationDatabase admin --eval "db.adminCommand('ping')"
```

#### Option B: Local Installation

**Ubuntu/Debian:**
```bash
# Install MongoDB
curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | sudo gpg --dearmor -o /usr/share/keyrings/mongodb-archive-keyring.gpg
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-archive-keyring.gpg ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list
sudo apt-get update
sudo apt-get install -y mongodb-org

# Start service
sudo systemctl start mongod

# Enable auth in /etc/mongod.conf (set security.authorization: enabled)
sudo nano /etc/mongod.conf

# Add admin user
mongosh
> use admin
> db.createUser({
    user: "admin",
    pwd: "admin123",
    roles: ["root"]
  })

# Restart with auth
sudo systemctl restart mongod
```

**macOS:**
```bash
# Install with Homebrew
brew tap mongodb/brew
brew install mongodb-community

# Start service
brew services start mongodb-community

# Create admin user
mongosh
> use admin
> db.createUser({
    user: "admin",
    pwd: "admin123",
    roles: ["root"]
  })
```

### Cassandra Setup (Optional)

**Docker:**
```bash
docker run -d \
  --name cassandra \
  -p 9042:9042 \
  cassandra:latest

# Wait for startup
sleep 30

# Verify
docker exec cassandra nodetool status
```

**Manual:**
```bash
# Download and extract Cassandra
wget https://downloads.apache.org/cassandra/4.1.1/apache-cassandra-4.1.1-bin.tar.gz
tar -xzf apache-cassandra-4.1.1-bin.tar.gz
cd apache-cassandra-4.1.1

# Start
bin/cassandra -f
```

---

## Running the Server

### Multi-Backend Mode (All Three)

```bash
python3 app/server.py \
  --port 5001 \
  --multi-backend \
  --mongo-uri "mongodb://admin:admin123@localhost:27017/?authSource=admin" \
  --cassandra-hosts 127.0.0.1
```

### Custom MongoDB Credentials

```bash
python3 app/server.py \
  --port 5001 \
  --multi-backend \
  --mongo-uri "mongodb://myuser:mypass@mongodb.example.com:27017/?authSource=admin" \
  --cassandra-hosts cassandra.example.com
```

### KV Store Only (No Auth Needed)

```bash
python3 app/server.py --port 5001
```

---

## API Endpoints

### Write Data (Syncs to All Backends)

```bash
curl -X POST http://127.0.0.1:5001/set \
  -H "Content-Type: application/json" \
  -d '{"key":"user:alice","value":{"name":"Alice","age":30}}'
```

### Read Data (From KV, falls back to MongoDB/Cassandra)

```bash
curl http://127.0.0.1:5001/get/user:alice
```

### Delete Data

```bash
curl -X POST http://127.0.0.1:5001/delete/user:alice
```

### Bulk Write (Write Multiple at Once)

```bash
curl -X POST http://127.0.0.1:5001/bulk-set \
  -H "Content-Type: application/json" \
  -d '{
    "items": {
      "user:bob": {"name":"Bob","age":25},
      "user:charlie": {"name":"Charlie","age":35}
    }
  }'
```

### Compare Backends (Check Consistency)

```bash
curl http://127.0.0.1:5001/compare | jq
```

Response:
```json
{
  "total_keys": 3,
  "synced_keys": 3,
  "differences": [],
  "backends": {
    "kv": 3,
    "mongo": 3,
    "cassandra": 3
  }
}
```

### Migrate Data Between Backends

```bash
# Copy all from KV to MongoDB
curl -X POST http://127.0.0.1:5001/migrate \
  -H "Content-Type: application/json" \
  -d '{"source":"kv","target":"mongo"}'

# Copy all from MongoDB to Cassandra
curl -X POST http://127.0.0.1:5001/migrate \
  -H "Content-Type: application/json" \
  -d '{"source":"mongo","target":"cassandra"}'
```

### Sync All Backends

```bash
curl -X POST http://127.0.0.1:5001/sync | jq
```

---

## Troubleshooting

### MongoDB Connection Error

**Error:**
```
[WARN] MongoDB unavailable: [Errno 111] Connection refused
```

**Solution:**
```bash
# Check if MongoDB is running
docker ps | grep mongodb

# If not running:
docker run -d --name mongodb -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=admin123 \
  mongo:latest

# Wait 5 seconds
sleep 5

# Try again
python3 app/server.py --port 5001 --multi-backend
```

### Authentication Failed

**Error:**
```
[WARN] MongoDB unavailable: authentication failed
```

**Solution:**
```bash
# Verify credentials
mongosh -u admin -p admin123 --authenticationDatabase admin --eval "db.adminCommand('ping')"

# If works, check URI format is exact:
mongodb://admin:admin123@localhost:27017/?authSource=admin

# Special characters in password? URL-encode them:
# @ = %40
# : = %3A
# # = %23
```

### Cassandra Not Ready

**Error:**
```
[WARN] Cassandra unavailable: No servers matched query
```

**Solution:**
```bash
# Cassandra takes time to start. Wait longer:
docker run -d --name cassandra -p 9042:9042 cassandra:latest
sleep 60  # Wait 60 seconds instead of 30

# Verify it's ready
docker exec cassandra nodetool status
```

### Port Already in Use

**Error:**
```
Address already in use
```

**Solution:**
```bash
# Find what's using port 5001
lsof -i :5001

# Kill it or use different port
python3 app/server.py --port 5002 --multi-backend
```

---

## Testing

### Run Unit Tests

```bash
cd /home/magdy/magdy/NoSql
python3 -m pytest tests/ -v
```

### Run Benchmarks

```bash
python3 benchmarks/bench_write_throughput.py
```

### Manual Testing

```bash
# Test 1: Write
curl -X POST http://127.0.0.1:5001/set -d '{"key":"k1","value":"v1"}'

# Test 2: Read
curl http://127.0.0.1:5001/get/k1

# Test 3: Verify sync
curl http://127.0.0.1:5001/compare

# Test 4: Bulk
curl -X POST http://127.0.0.1:5001/bulk-set -d '{"items":{"k2":"v2","k3":"v3"}}'

# Test 5: Delete
curl -X POST http://127.0.0.1:5001/delete/k1

# Test 6: Verify delete
curl http://127.0.0.1:5001/compare
```

---

## Docker Compose (All-in-One)

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  mongodb:
    image: mongo:latest
    ports:
      - "27017:27017"
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: admin123
    healthcheck:
      test: ["CMD", "mongosh", "-u", "admin", "-p", "admin123", "--authenticationDatabase", "admin", "--eval", "db.adminCommand('ping')"]
      interval: 5s
      timeout: 5s
      retries: 10

  cassandra:
    image: cassandra:latest
    ports:
      - "9042:9042"
    healthcheck:
      test: ["CMD", "nodetool", "status"]
      interval: 10s
      timeout: 5s
      retries: 10

  # Run Python server separately:
  # python3 app/server.py --port 5001 --multi-backend
```

Start with:
```bash
docker-compose up -d
sleep 30
python3 app/server.py --port 5001 --multi-backend
```

---

## Summary

| Component | Status | Command |
|-----------|--------|---------|
| MongoDB | ✅ Authenticated | `docker run ... mongo:latest` |
| Cassandra | ✅ Optional | `docker run ... cassandra:latest` |
| KV Store | ✅ Always | Built-in |
| Multi-Backend | ✅ Enabled | `--multi-backend` flag |
| API | ✅ Ready | `http://127.0.0.1:5001` |

---

**Your authenticated multi-backend system is ready!** 🚀
