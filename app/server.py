from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
import argparse
import threading
import time
import os
import sys
import uuid
import uvicorn

# Handle relative imports when running as script
try:
    from .storage import Storage
    from .multi_backend import MultiBackendStorage
except ImportError:
    from storage import Storage
    try:
        from multi_backend import MultiBackendStorage
    except ImportError:
        MultiBackendStorage = None

# Global storage instance
_storage = None
_storage_lock = threading.Lock()
_use_multi_backend = False


class SetRequest(BaseModel):
    key: str
    value: object


class BulkSetRequest(BaseModel):
    items: list


# MongoDB-style models for Users and Posts
class UserCreate(BaseModel):
    name: str
    email: str = None


class User(BaseModel):
    id: str
    name: str
    email: str = None


class PostCreate(BaseModel):
    user_id: str
    user_name: str
    content: str
    comments: list = []


class Post(BaseModel):
    id: str
    user_id: str
    user_name: str
    content: str
    comments: list = []


class CommentCreate(BaseModel):
    user_id: str
    content: str


app = FastAPI()

# Add CORS middleware to handle cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store startup args in a dict for the startup event
_startup_args = {}

@app.on_event('startup')
async def startup_event():
    """Initialize storage on app startup."""
    global _storage, _use_multi_backend
    with _storage_lock:
        if _storage is None:
            # Use the args passed to run_server(), or defaults
            data_file = _startup_args.get('data_file', 'data/data.json')
            wal_file = _startup_args.get('wal_file', 'data/wal.log')
            use_multi_backend = _startup_args.get('use_multi_backend', False)
            mongo_uri = _startup_args.get('mongo_uri')
            cassandra_hosts = _startup_args.get('cassandra_hosts')
            
            print(f"[STARTUP] Initializing storage...")
            print(f"[STARTUP] data_file={data_file}, wal_file={wal_file}")
            print(f"[STARTUP] multi_backend={use_multi_backend}")
            
            if use_multi_backend and MultiBackendStorage:
                _storage = MultiBackendStorage(
                    data_file, wal_file,
                    mongo_uri=mongo_uri or "mongodb://admin:admin123@localhost:27017/?authSource=admin",
                    cassandra_hosts=cassandra_hosts or ['127.0.0.1']
                )
                _use_multi_backend = True
                print(f"[STARTUP] Multi-backend storage initialized successfully")
            else:
                _storage = Storage(data_file, wal_file)
                _use_multi_backend = False
                print(f"[STARTUP] Single-backend (KV) storage initialized successfully")

@app.on_event('shutdown')
async def shutdown_event():
    """Close storage on app shutdown."""
    global _storage
    if _storage:
        _storage.close()

@app.get('/get/{key}')
def get_key(key: str):
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    v = _storage.get(key)
    if v is None:
        raise HTTPException(status_code=404, detail='not found')
    return {'value': v}


@app.post('/set')
def set_key(req: SetRequest):
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    if req.key is None:
        raise HTTPException(status_code=400, detail='missing key')
    _storage.set(req.key, req.value)
    return {'ok': True}


@app.post('/delete/{key}')
def delete_key(key: str):
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    _storage.delete(key)
    return {'ok': True}


@app.post('/bulk_set')
def bulk_set(req: BulkSetRequest):
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    items = req.items
    if not isinstance(items, list):
        raise HTTPException(status_code=400, detail='items must be list')
    _storage.bulk_set(items)
    return {'ok': True}


@app.post('/replicate')
def replicate(data: dict):
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    op = data.get('op')
    if op == 'set':
        _storage.set(data['key'], data['value'])
    elif op == 'delete':
        _storage.delete(data['key'])
    else:
        raise HTTPException(status_code=400, detail='unknown op')
    return {'ok': True}


@app.get('/health')
def health():
    return {'status': 'ok' if _storage else 'initializing', 'role': getattr(app.state, 'role', 'secondary')}


# ==================== Multi-Backend Endpoints ====================

@app.get('/compare')
def compare_backends():
    """Compare data across all backends (KV, MongoDB, Cassandra)."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    
    if not _use_multi_backend or not isinstance(_storage, MultiBackendStorage):
        raise HTTPException(status_code=400, detail='multi-backend not enabled')
    
    try:
        comparison = _storage.compare_backends()
        return {
            'status': 'ok',
            'total_keys': comparison.get('total_keys', 0),
            'synced_keys': comparison.get('synced_keys', 0),
            'differences': comparison.get('differences', []),
            'backends': {
                'kv': len(comparison.get('kv', [])),
                'mongo': len(comparison.get('mongo', [])),
                'cassandra': len(comparison.get('cassandra', []))
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/migrate')
def migrate_data(params: dict = None):
    """
    Migrate data between backends.
    
    Params:
        - source: 'kv', 'mongo', or 'cassandra' (default: 'kv')
        - target: 'kv', 'mongo', 'cassandra', or 'all' (default: 'all')
    """
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    
    if not _use_multi_backend or not isinstance(_storage, MultiBackendStorage):
        raise HTTPException(status_code=400, detail='multi-backend not enabled')
    
    try:
        source = params.get('source', 'kv') if params else 'kv'
        target = params.get('target', 'all') if params else 'all'
        
        result = _storage.migrate_data(source=source, target=target)
        
        return {
            'status': 'ok',
            'source': result['source'],
            'target': result['target'],
            'migrated_keys': result['migrated_keys'],
            'failed_keys': result['failed_keys'],
            'errors': result['errors']
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/sync')
def sync_backends():
    """
    Sync all backends to the same state.
    This is a convenience endpoint that:
    1. Compares all backends
    2. Fixes any differences
    3. Ensures all backends have the same data
    """
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    
    if not _use_multi_backend or not isinstance(_storage, MultiBackendStorage):
        raise HTTPException(status_code=400, detail='multi-backend not enabled')
    
    try:
        # Get comparison
        comparison = _storage.compare_backends()
        
        # Migrate from KV to all other backends to ensure consistency
        migrate_result = _storage.migrate_data(source='kv', target='all')
        
        return {
            'status': 'ok',
            'action': 'synced all backends to KV store',
            'before': {
                'total_keys': comparison.get('total_keys', 0),
                'synced_keys': comparison.get('synced_keys', 0),
                'differences': len(comparison.get('differences', []))
            },
            'after': {
                'migrated_keys': migrate_result['migrated_keys'],
                'failed_keys': migrate_result['failed_keys']
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/migrate-users')
async def migrate_users():
    """Migrate users from MongoDB-style __users__ array to KV Store format."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    
    try:
        # Get current users from __users__ array
        users_data = _storage.get('__users__')
        
        if not users_data:
            return {
                'status': 'ok',
                'message': 'No users to migrate',
                'migrated_count': 0,
                'users': []
            }
        
        migrated_users = []
        
        # Convert each user to KV format: user:{name}
        for user in users_data:
            name = user.get('name', '').lower()
            if name:
                key = f"user:{name}"
                value = {
                    'name': user.get('name'),
                    'email': user.get('email', ''),
                    'id': user.get('id', '')
                }
                # Save to KV Store
                _storage.set(key, value)
                migrated_users.append({
                    'key': key,
                    'name': user.get('name'),
                    'email': user.get('email', '')
                })
        
        return {
            'status': 'ok',
            'message': f'Successfully migrated {len(migrated_users)} user(s)',
            'migrated_count': len(migrated_users),
            'users': migrated_users
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== MongoDB-style Endpoints ====================

def _get_users():
    """Get all users from storage."""
    if _storage is None:
        return []
    users_data = _storage.get('__users__')
    return users_data if users_data else []


def _save_users(users):
    """Save users to storage."""
    if _storage:
        _storage.set('__users__', users)


def _get_posts():
    """Get all posts from storage."""
    if _storage is None:
        return []
    posts_data = _storage.get('__posts__')
    return posts_data if posts_data else []


def _save_posts(posts):
    """Save posts to storage."""
    if _storage:
        _storage.set('__posts__', posts)


@app.get('/users/')
def list_users():
    """List all users."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    users = _get_users()
    return users


@app.post('/users/')
def create_user(user: UserCreate):
    """Create a new user."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    users = _get_users()
    user_id = str(uuid.uuid4())
    new_user = {
        'id': user_id,
        'name': user.name,
        'email': user.email
    }
    users.append(new_user)
    _save_users(users)
    return new_user


@app.get('/posts/')
def list_posts():
    """List all posts."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    posts = _get_posts()
    return posts


@app.post('/posts/')
def create_post(post: PostCreate):
    """Create a new post."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    posts = _get_posts()
    post_id = str(uuid.uuid4())
    new_post = {
        'id': post_id,
        'user_id': post.user_id,
        'user_name': post.user_name,
        'content': post.content,
        'comments': []
    }
    posts.append(new_post)
    _save_posts(posts)
    return new_post


@app.post('/posts/{post_id}/comments')
def add_comment(post_id: str, comment: CommentCreate):
    """Add a comment to a post."""
    if _storage is None:
        raise HTTPException(status_code=503, detail='storage not initialized')
    posts = _get_posts()
    
    # Find the post
    post = None
    for p in posts:
        if p['id'] == post_id:
            post = p
            break
    
    if post is None:
        raise HTTPException(status_code=404, detail='post not found')
    
    # Add comment
    new_comment = {
        'user_id': comment.user_id,
        'content': comment.content
    }
    post['comments'].append(new_comment)
    _save_posts(posts)
    
    return post


def init_storage(data_file, wal_file, use_multi_backend=False, mongo_uri=None, cassandra_hosts=None):
    """Initialize storage before starting uvicorn."""
    global _storage, _use_multi_backend
    with _storage_lock:
        if _storage is None:
            if use_multi_backend and MultiBackendStorage:
                # Multi-backend mode
                _storage = MultiBackendStorage(
                    data_file, wal_file,
                    mongo_uri=mongo_uri or "mongodb://localhost:27017",
                    cassandra_hosts=cassandra_hosts or ['127.0.0.1']
                )
                _use_multi_backend = True
                print("[INFO] Multi-backend storage initialized")
            else:
                # Single backend (KV only)
                _storage = Storage(data_file, wal_file)
                _use_multi_backend = False
                print("[INFO] Single-backend (KV) storage initialized")


def run_server(host, port, data_file, wal_file, role='secondary', primary_url=None,
               multi_backend=False, mongo_uri=None, cassandra_hosts=None):
    """Run the FastAPI server."""
    global _startup_args
    # Store args for the startup event to use
    _startup_args = {
        'data_file': data_file,
        'wal_file': wal_file,
        'use_multi_backend': multi_backend,
        'mongo_uri': mongo_uri,
        'cassandra_hosts': cassandra_hosts
    }
    app.state.role = role
    try:
        uvicorn.run(app, host=host, port=port, log_level='error')
    finally:
        global _storage
        if _storage:
            _storage.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=5000)
    parser.add_argument('--data', default='data/data.json')
    parser.add_argument('--wal', default='data/wal.log')
    parser.add_argument('--role', choices=['primary','secondary'], default='secondary')
    parser.add_argument('--primary', default=None)
    parser.add_argument('--multi-backend', action='store_true', 
                       help='Enable multi-backend mode (KV + MongoDB + Cassandra)')
    parser.add_argument('--mongo-uri', default='mongodb://admin:admin123@localhost:27017/?authSource=admin',
                       help='MongoDB connection URI')
    parser.add_argument('--cassandra-hosts', nargs='+', default=['127.0.0.1'],
                       help='Cassandra host IPs')
    args = parser.parse_args()
    
    run_server(args.host, args.port, args.data, args.wal, 
               role=args.role, primary_url=args.primary,
               multi_backend=args.multi_backend,
               mongo_uri=args.mongo_uri,
               cassandra_hosts=args.cassandra_hosts)
