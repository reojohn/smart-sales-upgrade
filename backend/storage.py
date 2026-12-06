"""Versioned JSON storage. All read/modify/write operations share one OS lock."""
import copy
import json
import math
import re
import os
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

FILES = ("sales_data.json", "product_data.json", "product_sales.json", "data.json")
VERSION = 1
STATE = "smartsales_state.json"


class StorageError(Exception):
    pass


class InputError(Exception):
    pass


class ConflictError(InputError):
    pass


class MissingError(Exception):
    pass


def new_id():
    return str(uuid.uuid4())


def timestamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))
    except (OSError, ValueError, UnicodeError) as exc:
        raise StorageError(f"Cannot read valid JSON: {path.name}") from exc


def atomic_write(path, data):
    temp = None
    try:
        fd, temp = tempfile.mkstemp(prefix=".write-", suffix=".tmp", dir=path.parent)
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
        if os.name != "nt":
            try:
                dirfd = os.open(path.parent, os.O_RDONLY)
                try:
                    os.fsync(dirfd)
                finally:
                    os.close(dirfd)
            except OSError:
                pass
    except (OSError, ValueError, TypeError) as exc:
        raise StorageError(f"Cannot commit JSON: {path.name}") from exc
    finally:
        if temp is not None:
            try:
                os.unlink(temp)
            except FileNotFoundError:
                pass


@contextmanager
def file_lock(path, timeout=15):
    """OS-owned lock: released on process exit, including crashes."""
    try:
        handle = open(path, "a+b")
    except OSError as exc:
        raise StorageError("Cannot open storage lock") from exc
    acquired = False
    try:
        if os.fstat(handle.fileno()).st_size == 0:
            handle.write(b"0")
            handle.flush()
        deadline = time.monotonic() + timeout
        while not acquired:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
            except OSError:
                if time.monotonic() >= deadline:
                    raise StorageError("Storage is busy; retry shortly")
                time.sleep(.05)
        yield
    finally:
        try:
            if acquired:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def valid_number(value, integer=False):
    return (type(value) in (int, float) and 0 <= value <= 1_000_000_000_000
            and math.isfinite(value)
            and (not integer or int(value) == value))


def validate(state):
    if not isinstance(state, dict) or type(state.get("schema_version")) is not int or state.get("schema_version") != VERSION:
        raise StorageError("Unsupported storage schema")
    if type(state.get("revision")) is not int or state["revision"] < 0:
        raise StorageError("Invalid storage revision")
    data = state.get("data")
    if not isinstance(data, dict) or not all(k in data for k in FILES):
        raise StorageError("Missing storage collections")
    if not isinstance(data["data.json"], dict) or not isinstance(data["product_sales.json"], list):
        raise StorageError("Invalid legacy collection")
    for name, label, numbers in (
        ("sales_data.json", "month", (("sales", True),)),
        ("product_data.json", "product", (("last_sales", False), ("stock", True))),
    ):
        rows = data[name]
        if not isinstance(rows, list):
            raise StorageError(f"Invalid collection: {name}")
        ids = set()
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get(label), str) or not row[label].strip():
                raise StorageError(f"Invalid record: {name}")
            uid = row.get("id")
            if not isinstance(uid, str) or not uid or uid in ids:
                raise StorageError(f"Invalid or duplicate record ID: {name}")
            ids.add(uid)
            if any(not valid_number(row.get(key), whole) for key, whole in numbers):
                raise StorageError(f"Invalid numeric record: {name}")
            if name == "product_data.json" and "demand_history" in row:
                history = row["demand_history"]
                if not isinstance(history,list) or len(history)>1200:
                    raise StorageError("Invalid product demand history")
                periods=set()
                for item in history:
                    if not isinstance(item,dict):
                        raise StorageError("Invalid product demand record")
                    month=item.get("month")
                    if (not isinstance(month,str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",month)
                        or not 1900<=int(month[:4])<=9998 or month in periods
                        or not valid_number(item.get("units"),True)):
                        raise StorageError("Invalid or duplicate product demand record")
                    periods.add(month)

    from .ledger import validate_additions
    validate_additions(data)


class JsonStore:
    def __init__(self, directory, backup_dir=None, keep=30):
        self.directory = Path(directory).resolve()
        self.path = self.directory / STATE
        self.lock = self.directory / ".smartsales.lock"
        self.backups = Path(backup_dir).resolve() if backup_dir else self.directory / ".backups"
        self.keep = max(2, keep)

    def _snapshot(self, state, prefix="snapshot"):
        try:
            self.backups.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageError("Cannot create backup directory") from exc
        atomic_write(self.backups / f"{prefix}-{timestamp()}-{uuid.uuid4().hex[:8]}.json", state)

    def _prune(self):
        # Never remove migration or recovery snapshots.
        try:
            files = sorted(self.backups.glob("snapshot-*.json"), reverse=True)
            for path in files[self.keep:]:
                path.unlink()
        except OSError:
            pass  # Commit already completed; retention is best effort.

    def _load(self):
        if self.path.exists():
            state = read_json(self.path)
            validate(state)
            return state
        # Never silently recreate a missing state after migration.
        if self.backups.exists() and any(self.backups.glob("*.json")):
            raise StorageError("State missing; restore a verified backup explicitly")
        data = {name: read_json(self.directory / name) for name in FILES}
        for name in ("sales_data.json", "product_data.json"):
            if not isinstance(data[name], list):
                raise StorageError(f"Invalid legacy collection: {name}")
            for row in data[name]:
                if not isinstance(row, dict):
                    raise StorageError(f"Invalid legacy record: {name}")
                row.setdefault("id", new_id())
        state = {"schema_version": VERSION, "revision": 0, "data": data}
        validate(state)
        # Preserve a recoverable snapshot before creating the authoritative state.
        self._snapshot(state, "migration")
        atomic_write(self.path, state)
        return state

    def snapshot(self):
        with file_lock(self.lock):
            return copy.deepcopy(self._load())

    def read(self, name):
        if name not in FILES:
            raise StorageError("Unknown collection")
        return self.snapshot()["data"][name]

    def backup(self):
        with file_lock(self.lock):
            state = self._load()
            self._snapshot(state)
            self._prune()
            return state["revision"]

    def update(self, operation, expected_revision=None):
        """Operation receives all collections; exceptions leave state unchanged."""
        with file_lock(self.lock):
            old = self._load()
            if expected_revision is not None and (type(expected_revision) is not int or expected_revision != old["revision"]):
                raise ConflictError("Records changed since loading. Reload before saving.")
            state = copy.deepcopy(old)
            result = operation(state["data"])
            state["revision"] += 1
            validate(state)
            self._snapshot(old)
            atomic_write(self.path, state)
            self._prune()
            return result

    def restore(self, source):
        """Explicit restore only. Preserve the current state (even corrupt) first."""
        source = Path(source).resolve()
        with file_lock(self.lock):
            candidate = read_json(source)
            validate(candidate)
            self.backups.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                import shutil
                shutil.copy2(self.path, self.backups / f"pre-restore-{timestamp()}.raw")
                try:
                    current = read_json(self.path)
                    validate(current)
                    candidate["revision"] = max(current["revision"], candidate["revision"]) + 1
                except StorageError:
                    candidate["revision"] += 1
            else:
                candidate["revision"] += 1
            self._snapshot(candidate, "restored")
            atomic_write(self.path, candidate)
            return candidate["revision"]
