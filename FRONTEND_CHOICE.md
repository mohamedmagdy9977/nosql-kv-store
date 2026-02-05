# 🎯 Which Frontend Should I Use?

## Two Different Systems - Choose One!

Your server supports **TWO completely different frontend interfaces**:

### Frontend 1: `frontend.html` - MongoDB Style (Users/Posts/Comments)

**Use this if you want:** Managing Users, Posts, and Comments

**How it works:**
- Stores users in `__users__` key internally
- Stores posts in `__posts__` key internally
- Automatically generates IDs
- Has built-in UI for Users/Posts/Comments

**Features:**
✅ Create User → automatically gets an ID  
✅ Create Post → linked to a user  
✅ Add Comments → to posts  
✅ View all users/posts  

**Example workflow:**
```
1. Create User "Mohamed"
   → System generates ID "abc-123"
   
2. Create Post with owner "abc-123"
   → Post is linked to Mohamed
   
3. Add Comment to the post
   → Comment appears under the post
```

---

### Frontend 2: `kv_store_ui.html` - Simple KV Store

**Use this if you want:** Direct key-value operations

**How it works:**
- Store any key-value pair
- You define the key names
- Simple GET/SET/DELETE interface

**Features:**
✅ Get value by key  
✅ Set key-value pairs  
✅ Delete keys  
✅ Bulk set multiple pairs  

**Example workflow:**
```
1. Set key="user:mohamed" with value={"name":"Mohamed",...}
   
2. Get key="user:mohamed"
   → Returns {"name":"Mohamed",...}
   
3. Delete key="user:mohamed"
   → Key is removed
```

---

## Decision Tree

```
Do you want to manage Users/Posts/Comments?
  └─ YES  → Use frontend.html 
  └─ NO   → Use kv_store_ui.html

Do you want automatic ID generation?
  └─ YES  → Use frontend.html
  └─ NO   → Use kv_store_ui.html

Do you want to define your own key names?
  └─ YES  → Use kv_store_ui.html
  └─ NO   → Use frontend.html

Want a simple database for custom data?
  └─ YES  → Use kv_store_ui.html
  └─ NO   → Use frontend.html
```

---

## Current Problem

You're mixing both:
- ✅ Stored user with `frontend.html` (POST /users/)
- ❌ Tried to get with `kv_store_ui.html` (GET /get/user:mohamed)

These are **two different storage systems**!

---

## The Right Way

### If using `frontend.html`:

1. ✅ Create User: Click "Create user" button
2. ✅ See Users: Click "Load users" button
3. ✅ Copy the user ID from the JSON
4. ✅ Use that ID to create posts

**DON'T use:** `/get/user:...` endpoint

### If using `kv_store_ui.html`:

1. ✅ Set User: Key=`user:mohamed`, Value=`{"name":"Mohamed",...}`
2. ✅ Get User: Key=`user:mohamed`
3. ✅ Delete User: Key=`user:mohamed`
4. ✅ Bulk Set: Add multiple users at once

**DON'T use:** `/users/` endpoint

---

## API Endpoints Reference

### MongoDB Style (for `frontend.html`)
```
POST   /users/                  → Create user
GET    /users/                  → List users
POST   /posts/                  → Create post
GET    /posts/                  → List posts
POST   /posts/{id}/comments     → Add comment
```

### KV Store Style (for `kv_store_ui.html`)
```
GET    /get/{key}               → Get value
POST   /set                     → Set value
POST   /delete/{key}            → Delete key
POST   /bulk_set                → Set multiple
GET    /health                  → Check status
```

---

## Example: Store User "Mohamed"

### Using `frontend.html`:
```
1. Click "Create user" button
2. Name: Mohamed
3. Email: mohamed@example.com
4. System creates user with automatic ID
5. Use that ID for posts/comments
```

### Using `kv_store_ui.html`:
```
1. In Set panel:
   Key: user:mohamed
   Value: {"name":"Mohamed","email":"mohamed@example.com"}
2. Click "Set Value"
3. Later, get with key "user:mohamed"
```

---

## Server Architecture

```
One Server (Port 5001)
    ↓
    ├─ MongoDB Endpoints (/users/, /posts/, /posts/{id}/comments)
    │   └─ Used by: frontend.html
    │   └─ Storage: __users__ and __posts__ keys in KV store
    │
    └─ KV Store Endpoints (/get/, /set, /delete/, /bulk_set)
        └─ Used by: kv_store_ui.html
        └─ Storage: Direct key-value pairs
```

---

## ✅ Correct Steps to Follow

### Step 1: Choose One Frontend
- Option A: Use `frontend.html` for Users/Posts
- Option B: Use `kv_store_ui.html` for pure KV operations

### Step 2: Open the Chosen Frontend
```bash
# Option A
firefox frontend.html

# Option B
firefox kv_store_ui.html
```

### Step 3: Use Only That Frontend's Features
- Don't mix endpoints!
- If using `frontend.html`, ignore KV endpoints
- If using `kv_store_ui.html`, ignore MongoDB endpoints

### Step 4: Test
- Create some data
- Retrieve it
- Delete it
- Restart server
- Verify persistence

---

## Common Mistakes

❌ **Mistake 1:** Create user with `/users/` then try to get with `/get/`
```
POST /users/ {"name": "Mohamed"}  → Stored in __users__
GET /get/user:mohamed             → Looks in KV store, not found!
```

✅ **Fix:** Use the same frontend consistently

---

❌ **Mistake 2:** Try to use MongoDB features in KV store
```
POST /set {"key": "user:1", "value": {...}}  → Stored
GET /posts/                                   → Not available!
```

✅ **Fix:** Use MongoDB endpoints for Users/Posts, or use raw KV operations

---

## Summary Table

| Want | Frontend | Create | Retrieve | Delete |
|------|----------|--------|----------|--------|
| Users/Posts | `frontend.html` | Click UI | Click "Load" | Use UI |
| KV pairs | `kv_store_ui.html` | /set | /get/{key} | /delete/{key} |
| Custom data | `kv_store_ui.html` | /bulk_set | /get/{key} | /delete/{key} |

---

**Pick one frontend and stick with it!** Both work great, just don't mix them. 🎯
