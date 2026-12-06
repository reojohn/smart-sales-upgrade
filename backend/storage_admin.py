"""Offline maintenance tool. Stop both servers before using it."""
import argparse
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.storage import JsonStore, StorageError

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / ".local-data")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("status")
    sub.add_parser("list")
    sub.add_parser("backup")
    restore = sub.add_parser("restore")
    restore.add_argument("snapshot", type=Path)
    restore.add_argument("--confirm", action="store_true", required=True)
    args = parser.parse_args()
    store = JsonStore(args.data_dir)
    try:
        if args.action == "list":
            for file in sorted(store.backups.glob("*.json"), reverse=True):
                print(file)
        elif args.action == "status":
            state = store.snapshot()
            print("Schema:", state["schema_version"], "Revision:", state["revision"])
            for name, data in state["data"].items():
                print(name, len(data), "entries")
        elif args.action == "backup":
            print("Backup created, revision", store.backup())
        elif args.action == "restore":
            print("Restored revision", store.restore(args.snapshot))
    except (StorageError, OSError) as exc:
        print("Storage operation failed:", exc, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
