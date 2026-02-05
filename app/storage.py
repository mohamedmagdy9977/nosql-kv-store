import os
import json
import threading
import time

class WriteAheadLog:
    def __init__(self, wal_path):
        self.wal_path = wal_path
        self._lock = threading.Lock()
        dir_path = os.path.dirname(wal_path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        self._file = open(wal_path, "a+", buffering=1)

    def append(self, record):
        line = json.dumps(record) + "\n"
        with self._lock:
            self._file.write(line)
            self._file.flush()
            os.fsync(self._file.fileno())

    def read_all(self):
        self._file.flush()
        with open(self.wal_path, "r") as f:
            for line in f:
                line=line.strip()
                if not line:
                    continue
                yield json.loads(line)

    def close(self):
        try:
            self._file.close()
        except Exception:
            pass

class Storage:
    """Simple key-value storage with WAL and periodic snapshotting.
    Guarantees durability by fsyncing WAL on every write and snapshotting in background.
    """
    def __init__(self, data_file, wal_file, snapshot_interval=5):
        self._data_file = data_file
        self._wal_file = wal_file
        self._data = {}
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._snapshot_interval = snapshot_interval
        dir_path = os.path.dirname(data_file)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        self._wal = WriteAheadLog(self._wal_file)
        self._load()
        self._snap_thread = threading.Thread(target=self._snapshot_loop, daemon=True)
        self._snap_thread.start()

    def _load(self):
        # Load snapshot
        if os.path.exists(self._data_file):
            with open(self._data_file, "r") as f:
                try:
                    self._data = json.load(f)
                except Exception:
                    self._data = {}
        # Apply WAL
        if os.path.exists(self._wal_file):
            for rec in WriteAheadLog(self._wal_file).read_all():
                self._apply_record(rec)

    def _apply_record(self, rec):
        op = rec.get("op")
        key = rec.get("key")
        if op == "set":
            self._data[key] = rec.get("value")
        elif op == "delete":
            if key in self._data:
                del self._data[key]

    def get(self, key):
        with self._lock:
            return self._data.get(key)

    def set(self, key, value):
        rec = {"op":"set","key":key,"value":value,"ts":time.time()}
        with self._lock:
            self._wal.append(rec)
            self._apply_record(rec)

    def delete(self, key):
        rec = {"op":"delete","key":key,"ts":time.time()}
        with self._lock:
            self._wal.append(rec)
            self._apply_record(rec)

    def bulk_set(self, items):
        # items: iterable of (key, value)
        with self._lock:
            for k,v in items:
                rec = {"op":"set","key":k,"value":v,"ts":time.time()}
                self._wal.append(rec)
                self._apply_record(rec)

    def snapshot(self):
        tmp = self._data_file + ".tmp"
        with self._lock:
            with open(tmp, "w") as f:
                json.dump(self._data, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self._data_file)
            # truncate WAL
            self._wal.close()
            open(self._wal_file, "w").close()
            self._wal = WriteAheadLog(self._wal_file)

    def _snapshot_loop(self):
        while not self._stop.wait(self._snapshot_interval):
            try:
                self.snapshot()
            except Exception:
                pass

    def close(self):
        self._stop.set()
        self._snap_thread.join(timeout=2)
        try:
            self.snapshot()
        except Exception:
            pass
        self._wal.close()
