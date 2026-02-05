# ✅ Frontend Now Connected to Backend!

## What Changed

Fixed the frontend URL from `http://127.0.0.1:8000` → `http://127.0.0.1:5001`

The `frontend.html` now correctly connects to your **NoSQL KV Store** backend!

## Features Working

✅ **Create User** - Add new users to the system  
✅ **Load Users** - List all users  
✅ **Create Post** - Create posts by users  
✅ **Load Posts** - View all posts  
✅ **Add Comments** - Add comments to posts  

## How to Use

### 1. Start the Backend Server

```bash
cd /home/magdy/magdy/NoSql
python3 app/server.py --port 5001
```

Or with uvicorn:
```bash
uvicorn app.server:app --host 127.0.0.1 --port 5001
```

You should see:
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:5001
```

### 2. Open the Frontend

Open `frontend.html` in your browser:
- Drag-and-drop into browser, OR
- `firefox frontend.html`, OR
- `open frontend.html` (Mac)

### 3. Test It

1. **Create User**
   - Enter Name: `Alice`
   - Enter Email: `alice@example.com`
   - Click "Create user"
   - Should see user appear in "Users JSON"

2. **Load Users**
   - Click "Load users"
   - See all users listed

3. **Create Post**
   - Get User ID from Users JSON (first user's `id` field)
   - Paste User ID in "User ID (owner)" field
   - Enter User name: `Alice`
   - Enter Content: `Hello World!`
   - Click "Create post"
   - Should see post in "Posts JSON"

4. **Load Posts**
   - Click "Load posts"
   - See all posts listed

5. **Add Comment**
   - Get Post ID from Posts JSON (first post's `id` field)
   - Paste Post ID
   - Enter User ID
   - Enter Comment: `Great post!`
   - Click "Add comment"
   - Post should now show the comment

## Backend URL

The frontend is configured to connect to:
```
http://127.0.0.1:5001
```

This is shown at the top of the page.

## API Endpoints Available

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/users/` | List all users |
| POST | `/users/` | Create new user |
| GET | `/posts/` | List all posts |
| POST | `/posts/` | Create new post |
| POST | `/posts/{id}/comments` | Add comment to post |
| GET | `/health` | Check server status |

## Data Persistence

All data is **persisted to disk** via your KV store:
- Users stored as key: `__users__`
- Posts stored as key: `__posts__`
- Data survives server restarts ✅

## Architecture

```
Frontend (HTML/JavaScript)
        ↓
   (HTTP Requests)
        ↓
FastAPI Server (port 5001)
        ↓
   (CRUD Operations)
        ↓
KV Store with WAL
        ↓
   Persistent Storage
```

## Troubleshooting

### "Connection refused" error
- Make sure server is running on port 5001
- Check: `netstat -an | grep 5001`
- Restart server: `python3 app/server.py --port 5001`

### "Users JSON" shows empty object `{}`
- Click "Load users" button to fetch data
- Or create a user first

### Data not persisting
- Check that data directory exists: `ls -la data/`
- Should see: `data_5001.json` and `wal_5001.log`

## Complete Workflow

```bash
# Terminal 1: Start server
python3 app/server.py --port 5001 &

# Terminal 2: Open frontend
firefox frontend.html &

# Browser: Use the UI
# 1. Create some users
# 2. Create some posts
# 3. Add comments
# 4. Kill the server (CTRL+C)
# 5. Restart the server
# 6. Data is still there! ✅
```

---

**Your NoSQL KV Store is now fully integrated with the web frontend!** 🎉
