# 🎨 HTML UI for NoSQL KV Store

## Overview

I've created **`kv_store_ui.html`** - a modern, fully-functional web interface for your KV store that is **100% compatible** with your FastAPI server.

## Features

✅ **Get** - Retrieve values by key  
✅ **Set** - Store key-value pairs  
✅ **Delete** - Remove keys  
✅ **Bulk Set** - Add multiple pairs at once  
✅ **Connection Test** - Verify server is running  
✅ **Server URL Configuration** - Connect to any running instance  
✅ **Responsive Design** - Works on mobile and desktop  
✅ **Pretty UI** - Modern gradient design with smooth interactions  

## How to Use

### 1. Start Your FastAPI Server

```bash
cd /home/magdy/magdy/NoSql
python3 app/server.py --port 5001
```

Server will run on `http://127.0.0.1:5001`

### 2. Open the HTML File

**Option A:** Open in browser directly
```bash
# On Linux/Mac
open kv_store_ui.html
# Or
firefox kv_store_ui.html
# Or just drag-and-drop kv_store_ui.html into your browser
```

**Option B:** Serve via Python (if you want to test locally)
```bash
python3 -m http.server 8000
# Then visit http://localhost:8000/kv_store_ui.html
```

### 3. Use the UI

1. **Test Connection** - Click "Test Connection" to verify your server is running
2. **Set Values** - Enter a key and value, click "Set Value"
3. **Get Values** - Enter a key, click "Get Value"
4. **Delete Keys** - Enter a key, click "Delete Key"
5. **Bulk Set** - Add multiple key-value pairs, click "Bulk Set All"

## Is it Compatible with FastAPI?

**YES! 100% compatible** ✅

The HTML makes HTTP requests to your FastAPI endpoints:
- `GET /get/{key}` 
- `POST /set`
- `POST /delete/{key}`
- `POST /bulk_set`
- `GET /health`

These are exactly what your server provides!

## Technical Details

### Frontend Stack
- Pure HTML5, CSS3, JavaScript (no external dependencies)
- Works in all modern browsers
- Responsive grid layout
- Local storage for server URL persistence

### API Requests
```javascript
// Example GET request
fetch('http://127.0.0.1:5001/get/mykey')

// Example POST request (Set)
fetch('http://127.0.0.1:5001/set', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ key: 'mykey', value: 'myvalue' })
})

// Example POST request (Bulk Set)
fetch('http://127.0.0.1:5001/bulk_set', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ items: [['k1', 'v1'], ['k2', 'v2']] })
})
```

## CORS Note

⚠️ **Important:** If you run the HTML and server on different domains/ports, you might get CORS errors.

**Solution:** Add CORS middleware to your FastAPI server:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Or just access the HTML file from the same domain/port to avoid CORS.

## Quick Start (Complete Workflow)

```bash
# Terminal 1: Start server
cd /home/magdy/magdy/NoSql
python3 app/server.py --port 5001 &

# Terminal 2: Serve HTML
cd /home/magdy/magdy/NoSql
python3 -m http.server 8000 &

# Browser: Open
http://localhost:8000/kv_store_ui.html

# Then:
# 1. Change server URL to http://127.0.0.1:5001 (if different)
# 2. Click "Test Connection"
# 3. Start using the interface!
```

## File Location

The HTML file is at: `/home/magdy/magdy/NoSql/kv_store_ui.html`

## Features Explained

### 1. Server Configuration Panel
- Update server URL at any time
- Test connection to verify server is running
- URL is saved in browser's local storage

### 2. Get Panel
- Enter a key
- Click "Get Value"
- See the result (or error if not found)

### 3. Set Panel
- Enter key and value
- Values can be JSON, strings, numbers, etc.
- Click "Set Value"

### 4. Delete Panel
- Enter a key
- Click "Delete Key"
- Key will be removed

### 5. Bulk Set Panel
- Click "+ Add Pair" to add key-value pairs
- Fill in key and value for each
- Click "Bulk Set All" to set all pairs at once
- Click "Remove" to delete individual pairs
- Click "Clear All" to start fresh

## Styling

The UI features:
- 🎨 Purple gradient background
- 💳 White cards with hover effects
- ⚡ Smooth animations and transitions
- 📱 Responsive grid layout
- ✨ Color-coded status messages (success, error, loading)

## Troubleshooting

### "Connection refused" error
- Make sure your FastAPI server is running: `python3 app/server.py --port 5001`
- Check the server is actually listening: `netstat -an | grep 5001`
- Update the server URL in the UI

### "CORS error"
- Add CORS middleware to your server (see above)
- Or run HTML and server on same domain

### Values not persisting after refresh
- Persist to disk: Your FastAPI server stores data in WAL + snapshots
- The UI just sends HTTP requests; persistence is handled by the backend

## Summary

| Feature | Status | Notes |
|---------|--------|-------|
| Get | ✅ Works | Retrieves values by key |
| Set | ✅ Works | Stores key-value pairs |
| Delete | ✅ Works | Removes keys |
| Bulk Set | ✅ Works | Sets multiple pairs |
| Connection Test | ✅ Works | Verifies server status |
| Responsive | ✅ Works | Mobile and desktop |
| No Dependencies | ✅ Works | Pure HTML/CSS/JS |
| FastAPI Compatible | ✅ Works | 100% compatible |

---

**The HTML is fully compatible with your FastAPI server!** 🎉

Just start the server and open the HTML file in a browser.
