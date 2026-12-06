"""Offline storage and business-service regression tests (standard library only)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.storage import JsonStore, FILES, StorageError, InputError, MissingError, STATE
from backend.services import BusinessService

class Phase2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        seeds = [[{"month":"January","sales":100}], [{"product":"Test","last_sales":50,"stock":20}], [{"product":"Legacy","stock":5}], {"products":[]}]
        for name, data in zip(FILES,seeds):
            (self.dir/name).write_text(json.dumps(data),encoding="utf-8")
        self.store = JsonStore(self.dir)
        self.service = BusinessService(self.store)

    def test_migration_preserves_all_records_and_stable_ids(self):
        original = {n:(self.dir/n).read_bytes() for n in FILES}
        state = self.store.snapshot()
        self.assertEqual(state["schema_version"],1)
        self.assertEqual(state,JsonStore(self.dir).snapshot())
        for n in FILES:
            self.assertEqual((self.dir/n).read_bytes(),original[n])
            self.assertEqual(len(state["data"][n]),len(json.loads(original[n])))
        self.assertEqual(state["data"][FILES[0]][0]["sales"],100)

    def test_sale_and_restock(self):
        row,total = self.service.sell({"product":"TEST","sold_quantity":2,"cost_per_unit":"12.35"})
        self.assertEqual((row["stock"],row["last_sales"],total),(18,74.7,24.7))
        self.service.restock("Test",3)
        self.assertEqual(self.store.read(FILES[1])[0]["stock"],21)

    def test_invalid_sale_rolls_back(self):
        old=self.store.snapshot()
        for qty in [21, -1, 1.5, True, "NaN"]:
            with self.assertRaises(InputError):
                self.service.sell({"product":"Test","sold_quantity":qty,"cost_per_unit":2})
        self.assertEqual(self.store.snapshot(),old)

    def test_failed_multi_collection_update_rolls_back(self):
        old=self.store.snapshot()
        def fail(data):
            data[FILES[0]].clear()
            data[FILES[1]].clear()
            raise InputError("simulated")
        with self.assertRaises(InputError):
            self.store.update(fail)
        self.assertEqual(self.store.snapshot(),old)

    def test_failed_commit_preserves_data(self):
        old=self.store.snapshot()
        from backend import storage
        real=storage.atomic_write
        def fail(path,data):
            if path.name==STATE:
                raise StorageError("simulated failure")
            real(path,data)
        with patch.object(storage,"atomic_write",side_effect=fail):
            with self.assertRaises(StorageError):
                self.service.restock("Test",1)
        self.assertEqual(self.store.snapshot(),old)

    def test_sales_crud_and_ids(self):
        uid=self.store.read(FILES[0])[0]["id"]
        self.service.add_sale({"month":"February","sales":"250"})
        self.service.replace_sales({"data":[{"month":"January","sales":110},{"month":"February","sales":260}]})
        self.assertEqual(self.store.read(FILES[0])[0]["id"],uid)
        self.service.delete_sale({"month":"February"})
        self.assertEqual(len(self.store.read(FILES[0])),1)

    def test_bulk_invalid_record_does_not_write(self):
        old=self.store.snapshot()
        for rows in [[{"month":"Jan","sales":10},None],[{"month":"Jan","sales":-1}]]:
            with self.assertRaises(InputError):
                self.service.replace_sales({"data":rows})
        self.assertEqual(self.store.snapshot(),old)

    def test_product_crud(self):
        row,created=self.service.upsert_product({"product":"New","last_sales":2,"stock":4})
        self.assertTrue(created)
        updated,created=self.service.upsert_product({"product":"new","last_sales":3,"stock":5})
        self.assertFalse(created)
        self.assertEqual(row["id"],updated["id"])
        self.service.delete_product({"product":"NEW"})
        with self.assertRaises(MissingError):
            self.service.delete_product({"product":"New"})

    def test_corruption_fails_closed_and_restore(self):
        old=self.store.snapshot()
        self.store.backup()
        backup=next(self.store.backups.glob("snapshot-*.json"))
        (self.dir/STATE).write_text("{broken",encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.snapshot()
        self.store.restore(backup)
        self.assertEqual(self.store.snapshot()["data"],old["data"])
        self.assertTrue(list(self.store.backups.glob("pre-restore-*.raw")))

    def test_missing_state_not_reseeded(self):
        self.store.snapshot()
        (self.dir/STATE).unlink()
        with self.assertRaises(StorageError):
            self.store.snapshot()

    def test_concurrent_process_restock(self):
        self.store.snapshot()
        code="from backend.storage import JsonStore; from backend.services import BusinessService; import sys; s=BusinessService(JsonStore(sys.argv[1])); [s.restock('Test',1) for _ in range(8)]"
        processes=[subprocess.Popen([sys.executable,"-c",code,str(self.dir)],cwd=ROOT) for _ in range(4)]
        for proc in processes:
            self.assertEqual(proc.wait(timeout=30),0)
        self.assertEqual(self.store.read(FILES[1])[0]["stock"],52)
        self.assertEqual(self.store.snapshot()["revision"],32)
        self.assertLessEqual(len(list(self.store.backups.glob("snapshot-*.json"))),30)

    def test_concurrent_sales_cannot_oversell(self):
        self.store.snapshot()
        code="""from backend.storage import JsonStore, InputError
from backend.services import BusinessService
import sys
try:
    BusinessService(JsonStore(sys.argv[1])).sell({'product':'Test','sold_quantity':15,'cost_per_unit':2})
except InputError:
    sys.exit(3)
"""
        procs=[subprocess.Popen([sys.executable,"-c",code,str(self.dir)],cwd=ROOT) for _ in range(2)]
        self.assertEqual(sorted(x.wait(timeout=30) for x in procs),[0,3])
        self.assertEqual(self.store.read(FILES[1])[0]["stock"],5)
        self.assertEqual(self.store.read(FILES[1])[0]["last_sales"],80)

if __name__=="__main__":
    unittest.main(verbosity=2)
