# 🚀 Quick Setup - Multi-Backend System

## TL;DR - 5 Minutes to Multi-Backend

### With Docker (Easiest)

```bash
# Terminal 1: Start MongoDB
docker run -d --name mongodb -p 27017:27017 mongo:latest

# Terminal 2: Start Cassandra
docker run -d --name cassandra -p 9042:9042 cassandra:latest
sleep 30  # Wait for startup

# Terminal 3: Start your server
cd /home/magdy/magdy/NoSql
python3 app/server.py --port 5001 --multi-backend
```

### Test It

```bash
# Terminal 4: Write data
curl -X POST http://127.0.0.1:5001/set \
  -H "Content-Type: application/json" \
  -d '{"key":"user:alice","value":{"name":"Alice","age":30}}'

# Check comparison
curl http://127.0.0.1:5001/compare | jq

# Output should show: synced_keys: 1, differences: []
```

---

## Step-by-Step Setup

### Prerequisites

```bash
# Check you have Python 3.11+
python3 --version

# Check requirements are installed
pip list | grep -E "fastapi|uvicorn|pydantic|pymongo|cassandra"
```

### Option A: Docker Setup (Recommended)

#### 1. Start MongoDB

```bash
docker run -d \
  --name mongodb \
  -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=admin \
  -e MONGO_INITDB_ROOT_PASSWORD=password \
  mongo:latest
```

#### 2. Start Cassandra

```bash
docker run -d \
  --name cassandra \
  -p 9042:9042 \
  -e CASSANDRA_CLUSTER_NAME=MyCluster \
  cassandra:latest
```

Wait 30 seconds for Cassandra to start:
```bash
sleep 30
```

#### 3. Verify Both Running

```bash
# Check MongoDB
docker exec mongodb mongosh --eval "db.version()" 2>/dev/null || echo "MongoDB starting..."

# Check Cassandra
docker exec cassandra cqlsh -e "SELECT now() FROM system.local;" 2>/dev/null || echo "Cassandra starting..."
```

### Option B: Local Installation

#### 1. Install MongoDB

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y mongodb
sudo systemctl start mongodb
sudo systemctl enable mongodb
```

**macOS:**
```bash
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb-community
```

#### 2. Install Cassandra

**Ubuntu/Debian:**
```bash
wget https://archive.apache.org/dist/cassandra/4.0.7/apache-cassandra-4.0.7-bin.tar.gz
tar -xzf apache-cassandra-4.0.7-bin.tar.gz
sudo mv apache-cassandra-4.0.7 /opt/cassandra
export CASSANDRA_HOME=/opt/cassandra
$CASSANDRA_HOME/bin/cassandra
```

**macOS:**
```bash
brew install cassandra
brew services start cassandra
```

#### 3. Verify Services Running

```bash
# MongoDB
mongo --eval "db.version()" || echo "MongoDB not running"

# Cassandra
cqlsh
```

---

## Start the Server

### Single Backend (Default)

```bash
python3 app/server.py --port 5001
```

Data only in KV Store.

### Multi-Backend (New!)

```bash
python3 app/server.py --port 5001 --multi-backend
```

Data in KV Store + MongoDB + Cassandra.

### Custom Hosts

```bash
python3 app/server.py --port 5001 --multi-backend \
  --mongo-uri mongodb://localhost:27017 \
  --cassandra-hosts 127.0.0.1
```

---

## Test Multi-Backend

### Test 1: Basic Write

```bash
curl -X POST http://127.0.0.1:5001/set \
  -H "Content-Type: application/json" \
  -d '{"key":"test","value":"hello world"}'

# Response: {"ok":true}
```

### Test 2: Compare Backends

```bash
curl http://127.0.0.1:5001/compare | jq

# Response:
{
  "status": "ok",
  "total_keys": 1,
  "synced_keys": 1,
  "differences": [],
  "backends": {
    "kv": 1,
    "mongo": 1,
    "cassandra": 1
  }
}
```

✅ All three backends have the same data!

### Test 3: Read from Different Backends

```bash
# Read from KV (primary)
curl http://127.0.0.1:5001/get/test

# Check MongoDB
docker exec mongodb mongosh --eval "db.nosql_db.data.findOne({_id:'test'})"

# Check Cassandra
docker exec cassandra cqlsh -e "SELECT * FROM nosql_ks.kv_data WHERE key='test';"
```

All three should have the same value!

---

## Common Operations

### Write Data

```bash
# Single key-value
curl -X POST http://127.0.0.1:5001/set \
  -d '{"key":"user:alice","value":{"name":"Alice","age":30}}'

# Multiple keys
curl -X POST http://127.0.0.1:5001/bulk_set \
  -d '{"items":[["k1","v1"],["k2","v2"],["k3","v3"]]}'
```

### Check Sync Status

```bash
curl http://127.0.0.1:5001/compare | jq '.backends'

# Output: {"kv": 3, "mongo": 3, "cassandra": 3}
```

### Sync All Backends

```bash
curl -X POST http://127.0.0.1:5001/sync | jq

# Output:
{
  "status": "ok",
  "action": "synced all backends to KV store",
  "before": {"total_keys": 10, "synced_keys": 10},
  "after": {"migrated_keys": 10, "failed_keys": 0}
}
```

### Migrate Data

From KV to MongoDB:
```bash
curl -X POST http://127.0.0.1:5001/migrate \
  -d '{"source":"kv","target":"mongo"}'
```

From MongoDB to Cassandra:
```bash
curl -X POST http://127.0.0.1:5001/migrate \
  -d '{"source":"mongo","target":"cassandra"}'
```

From any to all:
```bash
curl -X POST http://127.0.0.1:5001/migrate \
  -d '{"source":"mongo","target":"all"}'
```

---

## Monitoring

### Check Backend Availability

```bash
# KV Store health
curl http://127.0.0.1:5001/health | jq

# MongoDB
docker exec mongodb mongosh --eval "db.version()" >/dev/null && echo "MongoDB: OK" || echo "MongoDB: DOWN"

# Cassandra
docker exec cassandra cqlsh -e "SELECT * FROM system.local LIMIT 1;" >/dev/null && echo "Cassandra: OK" || echo "Cassandra: DOWN"
```

### Monitor Sync Status

```bash
# Create a monitoring script
cat > monitor.sh << 'EOF'
#!/bin/bash
while true; do
  echo "=== Sync Status ==="
  curl -s http://127.0.0.1:5001/compare | jq '{total_keys: .total_keys, synced_keys: .synced_keys, differences: (.differences | length)}'
  sleep 5
done
EOF

chmod +x monitor.sh
./monitor.sh
```

---

## Troubleshooting

### MongoDB Not Connecting

```bash
# Check if running
docker ps | grep mongodb
# or
pgrep -l mongod

# Check logs
docker logs mongodb
# or
tail /var/log/mongodb/mongod.log

# Restart
docker restart mongodb
```

### Cassandra Not Connecting

```bash
# Check if running
docker ps | grep cassandra
# or
pgrep -l cassandra

# Check logs
docker logs cassandra
# or
tail $CASSANDRA_HOME/logs/system.log

# Restart (may take time)
docker restart cassandra
sleep 30
```

### Data Not Syncing

```bash
# 1. Check differences
curl http://127.0.0.1:5001/compare | jq '.differences'

# 2. Manually sync
curl -X POST http://127.0.0.1:5001/sync

# 3. Verify fixed
curl http://127.0.0.1:5001/compare | jq '.differences'
```

### Server Won't Start

```bash
# Check port in use
lsof -i :5001

# Use different port
python3 app/server.py --port 5002 --multi-backend

# Check errors
python3 app/server.py --port 5001 --multi-backend 2>&1 | head -20
```

---

## Cleanup

### Stop All Services

```bash
# Stop server: CTRL+C

# Stop Docker containers
docker stop mongodb cassandra
docker rm mongodb cassandra

# Or stop local services
sudo systemctl stop mongodb
brew services stop cassandra
```

### Clean Data

```bash
# Remove local data
rm -rf data/

# Reset MongoDB
docker exec mongodb mongosh --eval "db.dropDatabase()"

# Reset Cassandra
docker exec cassandra cqlsh -e "DROP KEYSPACE nosql_ks;"
```

---

## Performance Tips

### For Development

```bash
# Single node setup
python3 app/server.py --port 5001 --multi-backend
```

### For Production

```bash
# Multiple Cassandra nodes
python3 app/server.py --port 5001 --multi-backend \
  --cassandra-hosts node1.example.com node2.example.com node3.example.com

# Custom MongoDB replica set
python3 app/server.py --port 5001 --multi-backend \
  --mongo-uri mongodb://replica1:27017,replica2:27017,replica3:27017
```

---

## Complete Example Workflow

```bash
# 1. Start backends
docker run -d --name mongodb -p 27017:27017 mongo:latest
docker run -d --name cassandra -p 9042:9042 cassandra:latest
sleep 30

# 2. Start server
python3 app/server.py --port 5001 --multi-backend &
sleep 2

# 3. Write some data
curl -X POST http://127.0.0.1:5001/set \
  -d '{"key":"user:alice","value":{"name":"Alice","age":30}}'

curl -X POST http://127.0.0.1:5001/set \
  -d '{"key":"user:bob","value":{"name":"Bob","age":25}}'

# 4. Verify sync
curl http://127.0.0.1:5001/compare | jq '.backends'
# Should show: {"kv": 2, "mongo": 2, "cassandra": 2}

# 5. Test migration
curl -X POST http://127.0.0.1:5001/migrate \
  -d '{"source":"mongo","target":"cassandra"}'

# 6. Verify still in sync
curl http://127.0.0.1:5001/compare | jq '.synced_keys'
# Should show: 2

echo "✅ Multi-backend system is working!"
```

---

## What's Next?

Read **MULTI_BACKEND.md** for:
- ✅ Detailed architecture
- ✅ All endpoint documentation
- ✅ Advanced scenarios
- ✅ Troubleshooting guide
- ✅ Performance optimization

---

**You now have a production-ready multi-backend system!** 🎉
