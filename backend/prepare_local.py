"""Initialize Phase 1 local data, then migrate and back up Phase 2 state."""
from pathlib import Path
import os
import shutil
import sys
import tempfile

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(ROOT))
from backend.storage import JsonStore, FILES, STATE, read_json, StorageError

LOCAL = ROOT / ".local-data"
BACKUPS = ROOT / ".local-backups"


def prepare():
    LOCAL.mkdir(exist_ok=True)
    BACKUPS.mkdir(exist_ok=True)
    original = BACKUPS / "original-seed"
    original.mkdir(exist_ok=True)
    # Keep existing Phase 1 data. Never overwrite user records from the seed.
    if not (LOCAL / STATE).exists() and not any((LOCAL / ".backups").glob("*.json")):
        present = [name for name in FILES if (LOCAL / name).exists()]
        if present and len(present) != len(FILES):
            raise StorageError("Partial Phase 1 data found; restore missing files before migration.")
        for name in FILES:
            source = BASE / name
            read_json(source)
            if not (original / name).exists():
                shutil.copy2(source, original / name)
            target = LOCAL / name
            if not target.exists():
                fd, temp = tempfile.mkstemp(dir=LOCAL)
                try:
                    with os.fdopen(fd, "wb") as out:
                        out.write(source.read_bytes())
                        out.flush()
                        os.fsync(out.fileno())
                    os.replace(temp, target)
                finally:
                    if os.path.exists(temp):
                        os.unlink(temp)
    store = JsonStore(LOCAL)
    revision = store.backup()
    print("Local data ready:", LOCAL / STATE)
    print("Startup backup:", store.backups, "revision", revision)


if __name__ == "__main__":
    try:
        prepare()
    except (StorageError, OSError) as exc:
        print("Storage preparation failed:", exc)
        raise SystemExit(1)
