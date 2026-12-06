"""Archive the local sample workspace; next demo startup creates new sample data."""
from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.storage import JsonStore, STATE, read_json
from backend.demo import prepare_demo

def main():
    directory=Path(__file__).resolve().parent.parent/".demo-data"
    if sys.argv[1:]!=["--confirm"]:
        print("Close both SmartSales servers first. Run with --confirm to archive local demo data.")
        return 2
    if not directory.exists():
        print("No local demo exists.");return 0
    if directory.is_symlink() or read_json(directory/STATE).get("synthetic") is not True:
        raise RuntimeError("Refusing to archive non-demo records.")
    archive=directory.parent/(".demo-archive-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    directory.rename(archive)
    prepare_demo(directory)
    print("Demo reset. Previous demo preserved in",archive)
    return 0
if __name__=="__main__":raise SystemExit(main())
