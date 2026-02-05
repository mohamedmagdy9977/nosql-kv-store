"""Multi-backend storage system - KV Store, MongoDB, and Cassandra."""
import json
import threading
import time
from typing import Any, Dict, List, Tuple, Optional
import os

try:
    from .storage import Storage
except ImportError:
    from storage import Storage

try:
    from pymongo import MongoClient
    from pymongo.errors import ServerSelectionTimeoutError
    MONGO_AVAILABLE = True
except ImportError:
    MONGO_AVAILABLE = False

try:
    from cassandra.cluster import Cluster
    from cassandra.util import uuid4
    CASSANDRA_AVAILABLE = True
except ImportError:
    CASSANDRA_AVAILABLE = False


class MultiBackendStorage:
    """Manages data across KV Store, MongoDB, and Cassandra."""
    
    def __init__(self, kv_data_file: str, kv_wal_file: str,
                 mongo_uri: str = "mongodb://admin:admin123@localhost:27017/?authSource=admin",
                 mongo_db: str = "nosql_db",
                 cassandra_hosts: List[str] = None,
                 cassandra_keyspace: str = "nosql_ks"):
        """
        Initialize multi-backend storage.
        
        Args:
            kv_data_file: Path to KV store data file
            kv_wal_file: Path to KV store WAL file
            mongo_uri: MongoDB connection URI
            mongo_db: MongoDB database name
            cassandra_hosts: List of Cassandra host IPs
            cassandra_keyspace: Cassandra keyspace name
        """
        self._lock = threading.RLock()
        
        # KV Store (always available)
        self.kv = Storage(kv_data_file, kv_wal_file)
        self.kv_available = True
        
        # MongoDB
        self.mongo_available = False
        self.mongo_client = None
        self.mongo_db = None
        if MONGO_AVAILABLE:
            try:
                self.mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
                self.mongo_client.admin.command('ping')
                self.mongo_db = self.mongo_client[mongo_db]
                self.mongo_available = True
                self._init_mongo()
            except Exception as e:
                print(f"[WARN] MongoDB unavailable: {e}")
                self.mongo_available = False
        
        # Cassandra
        self.cassandra_available = False
        self.cassandra_session = None
        if CASSANDRA_AVAILABLE:
            try:
                if cassandra_hosts is None:
                    cassandra_hosts = ['127.0.0.1']
                cluster = Cluster(cassandra_hosts, connect_timeout=2)
                self.cassandra_session = cluster.connect()
                self.cassandra_keyspace = cassandra_keyspace
                self.cassandra_available = True
                self._init_cassandra()
            except Exception as e:
                print(f"[WARN] Cassandra unavailable: {e}")
                self.cassandra_available = False
    
    def _init_mongo(self):
        """Initialize MongoDB collections."""
        if not self.mongo_available:
            return
        try:
            # Create collections if they don't exist
            if 'data' not in self.mongo_db.list_collection_names():
                self.mongo_db.create_collection('data')
            if 'metadata' not in self.mongo_db.list_collection_names():
                self.mongo_db.create_collection('metadata')
            print("[INFO] MongoDB initialized")
        except Exception as e:
            print(f"[ERROR] Failed to initialize MongoDB: {e}")
            self.mongo_available = False
    
    def _init_cassandra(self):
        """Initialize Cassandra keyspace and tables."""
        if not self.cassandra_available:
            return
        try:
            # Create keyspace
            self.cassandra_session.execute(f"""
                CREATE KEYSPACE IF NOT EXISTS {self.cassandra_keyspace}
                WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}}
            """)
            
            # Use keyspace
            self.cassandra_session.set_keyspace(self.cassandra_keyspace)
            
            # Create data table
            self.cassandra_session.execute(f"""
                CREATE TABLE IF NOT EXISTS {self.cassandra_keyspace}.kv_data (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP
                )
            """)
            
            # Create metadata table
            self.cassandra_session.execute(f"""
                CREATE TABLE IF NOT EXISTS {self.cassandra_keyspace}.metadata (
                    key TEXT PRIMARY KEY,
                    last_modified TIMESTAMP,
                    backend TEXT
                )
            """)
            
            print("[INFO] Cassandra initialized")
        except Exception as e:
            print(f"[ERROR] Failed to initialize Cassandra: {e}")
            self.cassandra_available = False
    
    def set(self, key: str, value: Any) -> bool:
        """Set key-value pair across all available backends."""
        with self._lock:
            # Convert value to JSON string for storage
            value_json = json.dumps(value) if not isinstance(value, str) else value
            timestamp = int(time.time() * 1000)
            
            results = {}
            
            # KV Store
            try:
                self.kv.set(key, value)
                results['kv'] = True
            except Exception as e:
                print(f"[ERROR] KV set failed: {e}")
                results['kv'] = False
            
            # MongoDB
            if self.mongo_available:
                try:
                    self.mongo_db.data.update_one(
                        {'_id': key},
                        {'$set': {'value': value, 'updated_at': timestamp}},
                        upsert=True
                    )
                    results['mongo'] = True
                except Exception as e:
                    print(f"[ERROR] MongoDB set failed: {e}")
                    results['mongo'] = False
            
            # Cassandra
            if self.cassandra_available:
                try:
                    self.cassandra_session.execute(
                        f"""
                        INSERT INTO {self.cassandra_keyspace}.kv_data 
                        (key, value, updated_at) VALUES (%s, %s, %s)
                        """,
                        [key, value_json, timestamp]
                    )
                    results['cassandra'] = True
                except Exception as e:
                    print(f"[ERROR] Cassandra set failed: {e}")
                    results['cassandra'] = False
            
            # Return True if at least KV store succeeded
            return results.get('kv', False)
    
    def get(self, key: str) -> Any:
        """Get value from primary backend (KV Store), with fallback."""
        with self._lock:
            # Try KV first
            if self.kv_available:
                value = self.kv.get(key)
                if value is not None:
                    return value
            
            # Fallback to MongoDB
            if self.mongo_available:
                try:
                    doc = self.mongo_db.data.find_one({'_id': key})
                    if doc:
                        return doc.get('value')
                except Exception as e:
                    print(f"[WARN] MongoDB get failed: {e}")
            
            # Fallback to Cassandra
            if self.cassandra_available:
                try:
                    result = self.cassandra_session.execute(
                        f"SELECT value FROM {self.cassandra_keyspace}.kv_data WHERE key = %s",
                        [key]
                    )
                    rows = result.all()
                    if rows:
                        value_str = rows[0].value
                        return json.loads(value_str)
                except Exception as e:
                    print(f"[WARN] Cassandra get failed: {e}")
            
            return None
    
    def delete(self, key: str) -> bool:
        """Delete key from all available backends."""
        with self._lock:
            results = {}
            
            # KV Store
            try:
                self.kv.delete(key)
                results['kv'] = True
            except Exception as e:
                print(f"[ERROR] KV delete failed: {e}")
                results['kv'] = False
            
            # MongoDB
            if self.mongo_available:
                try:
                    self.mongo_db.data.delete_one({'_id': key})
                    results['mongo'] = True
                except Exception as e:
                    print(f"[ERROR] MongoDB delete failed: {e}")
                    results['mongo'] = False
            
            # Cassandra
            if self.cassandra_available:
                try:
                    self.cassandra_session.execute(
                        f"DELETE FROM {self.cassandra_keyspace}.kv_data WHERE key = %s",
                        [key]
                    )
                    results['cassandra'] = True
                except Exception as e:
                    print(f"[ERROR] Cassandra delete failed: {e}")
                    results['cassandra'] = False
            
            return results.get('kv', False)
    
    def bulk_set(self, items: List[Tuple[str, Any]]) -> bool:
        """Bulk set multiple key-value pairs."""
        with self._lock:
            success = True
            for key, value in items:
                if not self.set(key, value):
                    success = False
            return success
    
    def get_all_keys(self) -> Dict[str, List[str]]:
        """Get all keys from each backend."""
        keys = {
            'kv': [],
            'mongo': [],
            'cassandra': []
        }
        
        with self._lock:
            # KV Store keys
            try:
                # Get all keys by scanning storage (limited functionality)
                # For simplicity, we'll return empty for KV
                keys['kv'] = []
            except Exception as e:
                print(f"[WARN] KV list failed: {e}")
            
            # MongoDB keys
            if self.mongo_available:
                try:
                    docs = self.mongo_db.data.find({}, {'_id': 1})
                    keys['mongo'] = [doc['_id'] for doc in docs]
                except Exception as e:
                    print(f"[WARN] MongoDB list failed: {e}")
            
            # Cassandra keys
            if self.cassandra_available:
                try:
                    result = self.cassandra_session.execute(
                        f"SELECT key FROM {self.cassandra_keyspace}.kv_data"
                    )
                    keys['cassandra'] = [row.key for row in result]
                except Exception as e:
                    print(f"[WARN] Cassandra list failed: {e}")
        
        return keys
    
    def compare_backends(self) -> Dict[str, Any]:
        """Compare data across all backends."""
        with self._lock:
            comparison = {
                'kv': {},
                'mongo': {},
                'cassandra': {},
                'differences': [],
                'total_keys': 0,
                'synced_keys': 0
            }
            
            # Get all keys from all backends
            all_keys = self.get_all_keys()
            all_keys_set = set()
            
            for backend_keys in all_keys.values():
                all_keys_set.update(backend_keys)
            
            comparison['total_keys'] = len(all_keys_set)
            synced = 0
            
            # Compare each key
            for key in all_keys_set:
                values = {}
                
                # Get from KV
                try:
                    values['kv'] = self.kv.get(key)
                except:
                    values['kv'] = None
                
                # Get from MongoDB
                if self.mongo_available:
                    try:
                        doc = self.mongo_db.data.find_one({'_id': key})
                        values['mongo'] = doc.get('value') if doc else None
                    except:
                        values['mongo'] = None
                
                # Get from Cassandra
                if self.cassandra_available:
                    try:
                        result = self.cassandra_session.execute(
                            f"SELECT value FROM {self.cassandra_keyspace}.kv_data WHERE key = %s",
                            [key]
                        )
                        rows = result.all()
                        values['cassandra'] = json.loads(rows[0].value) if rows else None
                    except:
                        values['cassandra'] = None
                
                # Check if all values match
                unique_values = set(str(v) for v in values.values() if v is not None)
                
                if len(unique_values) == 1:
                    synced += 1
                else:
                    comparison['differences'].append({
                        'key': key,
                        'values': values
                    })
            
            comparison['synced_keys'] = synced
            comparison['kv'] = all_keys['kv']
            comparison['mongo'] = all_keys['mongo']
            comparison['cassandra'] = all_keys['cassandra']
            
            return comparison
    
    def migrate_data(self, source: str = 'kv', target: str = 'all') -> Dict[str, Any]:
        """Migrate data from source backend to target(s)."""
        with self._lock:
            result = {
                'source': source,
                'target': target,
                'migrated_keys': 0,
                'failed_keys': 0,
                'errors': []
            }
            
            # Get all keys from source
            source_keys = []
            
            if source == 'kv':
                # For KV, we need to track keys differently
                # Get from comparison
                comparison = self.compare_backends()
                source_keys = list(set().union(*comparison.values()))
            elif source == 'mongo' and self.mongo_available:
                docs = self.mongo_db.data.find({}, {'_id': 1})
                source_keys = [doc['_id'] for doc in docs]
            elif source == 'cassandra' and self.cassandra_available:
                result = self.cassandra_session.execute(
                    f"SELECT key FROM {self.cassandra_keyspace}.kv_data"
                )
                source_keys = [row.key for row in result]
            
            # Migrate each key
            for key in source_keys:
                try:
                    value = None
                    
                    # Get value from source
                    if source == 'kv':
                        value = self.kv.get(key)
                    elif source == 'mongo' and self.mongo_available:
                        doc = self.mongo_db.data.find_one({'_id': key})
                        value = doc.get('value') if doc else None
                    elif source == 'cassandra' and self.cassandra_available:
                        rows = self.cassandra_session.execute(
                            f"SELECT value FROM {self.cassandra_keyspace}.kv_data WHERE key = %s",
                            [key]
                        ).all()
                        value = json.loads(rows[0].value) if rows else None
                    
                    if value is not None:
                        # Write to target(s)
                        if target == 'all' or target == 'kv':
                            self.kv.set(key, value)
                        if (target == 'all' or target == 'mongo') and self.mongo_available:
                            self.mongo_db.data.update_one(
                                {'_id': key},
                                {'$set': {'value': value}},
                                upsert=True
                            )
                        if (target == 'all' or target == 'cassandra') and self.cassandra_available:
                            self.cassandra_session.execute(
                                f"""
                                INSERT INTO {self.cassandra_keyspace}.kv_data 
                                (key, value, updated_at) VALUES (%s, %s, %s)
                                """,
                                [key, json.dumps(value), int(time.time() * 1000)]
                            )
                        
                        result['migrated_keys'] += 1
                except Exception as e:
                    result['failed_keys'] += 1
                    result['errors'].append({'key': key, 'error': str(e)})
            
            return result
    
    def close(self):
        """Close all connections."""
        try:
            self.kv.close()
        except:
            pass
        
        try:
            if self.mongo_client:
                self.mongo_client.close()
        except:
            pass
        
        try:
            if self.cassandra_session:
                self.cassandra_session.cluster.shutdown()
        except:
            pass
