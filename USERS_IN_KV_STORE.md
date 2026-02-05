# 👥 How to Store and Retrieve Users in KV Store

## Quick Answer

When using `kv_store_ui.html` (the KV store frontend), you can store users with custom keys like:

```
Key: "user:alice"
Value: {"name": "Alice", "email": "alice@example.com", "id": "123"}
```

Or simpler:
```
Key: "alice"
Value: {"name": "Alice", "email": "alice@example.com"}
```

## Two Frontend Options

| Frontend | Use Case | Key Format |
|----------|----------|-----------|
| `frontend.html` | MongoDB-style (Users/Posts/Comments) | Automatic MongoDB IDs |
| `kv_store_ui.html` | Simple KV Store | **You define the keys** |

## Using `kv_store_ui.html` for User Management

### Strategy 1: Simple Username as Key (Easiest)

**Store a user:**
```
Key:   alice
Value: {"name": "Alice", "email": "alice@example.com", "age": 30}
```

**To retrieve user "alice":**
```
Key:   alice
→ Get Value: {"name": "Alice", "email": "alice@example.com", "age": 30}
```

### Strategy 2: Namespaced Keys (Recommended)

**Store users with prefix:**
```
Key:   user:alice
Value: {"name": "Alice", "email": "alice@example.com", "id": "uuid-123"}

Key:   user:bob  
Value: {"name": "Bob", "email": "bob@example.com", "id": "uuid-456"}

Key:   user:charlie
Value: {"name": "Charlie", "email": "charlie@example.com", "id": "uuid-789"}
```

**To retrieve user "alice":**
```
Key:   user:alice
→ Get Value: {"name": "Alice", "email": "alice@example.com", "id": "uuid-123"}
```

### Strategy 3: User ID as Key (Most Flexible)

Generate a UUID for each user:
```
Key:   123e4567-e89b-12d3-a456-426614174000
Value: {"name": "Alice", "email": "alice@example.com"}
```

Then also store a mapping of username → ID:
```
Key:   username:alice
Value: "123e4567-e89b-12d3-a456-426614174000"
```

## Step-by-Step Example with `kv_store_ui.html`

### 1. Start Server
```bash
python3 app/server.py --port 5001
```

### 2. Open Frontend
```bash
firefox kv_store_ui.html
```

### 3. Create User "Alice"

**In the Set panel:**
```
Key:   user:alice
Value: {"name": "Alice", "email": "alice@example.com", "age": 30}
```

Click "Set Value" ✅

### 4. Create User "Bob"

**In the Set panel:**
```
Key:   user:bob
Value: {"name": "Bob", "email": "bob@example.com", "age": 25}
```

Click "Set Value" ✅

### 5. Get User "Alice"

**In the Get panel:**
```
Key:   user:alice
```

Click "Get Value" 
→ Returns: `{"name": "Alice", "email": "alice@example.com", "age": 30}` ✅

### 6. Delete User "Bob"

**In the Delete panel:**
```
Key:   user:bob
```

Click "Delete Key" ✅

### 7. Bulk Set Multiple Users

**In the Bulk Set panel:**
```
Click "+ Add Pair" and add:

Pair 1:
  Key:   user:alice
  Value: {"name": "Alice", "email": "alice@example.com"}

Pair 2:
  Key:   user:bob
  Value: {"name": "Bob", "email": "bob@example.com"}

Pair 3:
  Key:   user:charlie
  Value: {"name": "Charlie", "email": "charlie@example.com"}
```

Click "Bulk Set All" ✅

All three users are now stored!

## Common Key Naming Patterns

### Users
```
user:alice           (simple)
users:alice          (plural)
user:123             (with ID)
alice                (just username)
```

### Posts
```
post:post-uuid       (by ID)
post:alice:1         (by user and number)
posts:alice          (all posts by alice)
```

### Comments
```
comment:post-123:1   (by post and comment number)
comments:post-123    (all comments on post)
```

## Data Structure Ideas

### Minimal User
```json
{
  "name": "Alice",
  "email": "alice@example.com"
}
```

### Complete User
```json
{
  "id": "uuid-123",
  "name": "Alice",
  "email": "alice@example.com",
  "age": 30,
  "created_at": "2026-02-05T10:00:00Z",
  "roles": ["user", "admin"],
  "settings": {
    "notifications": true,
    "theme": "dark"
  }
}
```

### Posts by User
Store a list of post IDs for each user:
```json
Key: user:alice:posts
Value: ["post-1", "post-2", "post-3"]
```

## Retrieving All Users (Workaround)

The KV store doesn't have "list all keys" by default, so you need to track them yourself:

```
Key:   users:list
Value: ["user:alice", "user:bob", "user:charlie"]
```

Then:
1. Get `users:list` → returns list of user keys
2. Loop through and get each user

**Or use Bulk Set to update the list whenever you add a user.**

## Comparison: MongoDB Frontend vs KV Frontend

### MongoDB Frontend (`frontend.html`)
```
✅ Automatically manages user IDs
✅ Built-in user collection
✅ Pre-made UI for users/posts
❌ Less flexible with key structure
```

### KV Store Frontend (`kv_store_ui.html`)
```
✅ You control all key names
✅ Flexible value structure
✅ Simple GET/SET/DELETE
❌ You must manage ID generation
❌ Need to track which users exist
```

## Quick Reference Table

| Need | Key | Value |
|------|-----|-------|
| Store user Alice | `user:alice` | `{"name":"Alice","email":"alice@..."}` |
| Get user Alice | `user:alice` | — (just get the key) |
| Store post by Alice | `post:alice:123` | `{"title":"Hello","content":"..."}` |
| Get Alice's posts | `alice:posts` | `["post:alice:123","post:alice:124"]` |
| Store comment | `comment:post-1:1` | `{"user":"alice","text":"..."}` |
| Delete user | `user:alice` | — (just delete the key) |

## Example Workflow

```javascript
// Pseudo-code for managing users in KV store

// 1. Create user
SET key="user:alice" value={"name":"Alice","email":"alice@example.com"}
SET key="users:all" value=["user:alice"]

// 2. Get user
GET key="user:alice"
// Returns: {"name":"Alice","email":"alice@example.com"}

// 3. Update user
SET key="user:alice" value={"name":"Alice","email":"alice.new@example.com"}

// 4. Delete user
DELETE key="user:alice"
GET key="users:all" // ["user:alice"]
SET key="users:all" value=[] // Update the list

// 5. List all users
GET key="users:all" // ["user:alice", "user:bob"]
FOR EACH user_key in users:all
  GET key=user_key
```

## Best Practice

**Recommended structure for users:**

```
Key Pattern: user:{username}
Value: JSON object with user data

Example:
Key: user:alice
Val: {
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "alice",
  "email": "alice@example.com",
  "name": "Alice Smith",
  "created": "2026-02-05T10:00:00Z"
}

Key: user:bob
Val: {
  "id": "550e8400-e29b-41d4-a716-446655440001",
  "username": "bob",
  "email": "bob@example.com",
  "name": "Bob Jones",
  "created": "2026-02-05T10:05:00Z"
}
```

Then track all users:
```
Key: __users_list__
Val: ["alice", "bob"]
```

---

**Summary:** In `kv_store_ui.html`, you're **free to define your own key names!** Use patterns like `user:alice`, `post:123`, etc. to organize your data however you like.
