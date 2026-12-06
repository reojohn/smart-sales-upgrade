# SmartSales Phase 2 — Backend & JSON Storage

## Apply safely
1. Stop both local server windows. Back up your whole working project, including `.git`, `.local-data`, `.local-backups` and any local environment files.
2. Extract this update into the existing project root (the folder containing `Start System.bat`). Merge/replace the listed backend files. Do not delete existing directories. No frontend files, launchers, dependency lists, seed JSON or environment secrets are included.
3. Double-click the existing `Start System.bat`. Its existing prepare step now initializes and backs up the Phase 2 JSON state. Do not start multiple launchers.
4. Check http://127.0.0.1:5000/api/health for `status: ok`, `storage_schema: 1`, and `storage_revision`.
5. Run the offline tests in Git Bash from the project root:
   ```
   ./.venv/Scripts/python.exe backend/phase2_test.py
   ./.venv/Scripts/python.exe backend/phase1_smoke_test.py
   ```
   Test writes are isolated to temporary directories.

## Data layout and migration
The authoritative state is `.local-data/smartsales_state.json`. It contains schema version, revision, and all four existing collections. The original `.local-data/*.json` legacy records are not rewritten. Phase 1 local data is preferred over checked-in seeds. Migration adds persistent UUIDs to active product and monthly sales records; legacy `product_sales.json` and `data.json` are preserved verbatim as collections. Existing missing dates and ambiguous sales units are not invented or corrected.
All state changes are serialized through a Windows/Linux OS lock and committed by atomic replacement. Backups of the previous state are made before each successful write attempt, plus startup backups. The latest 30 routine snapshots are retained; migration and restoration snapshots are not pruned. Backups live in `.local-data/.backups/`. Older Phase 1 backups are left alone.
Do not edit or delete the authoritative file or lock manually while the server is running. Do not copy Phase 2 state into public repositories. Backups on the same disk are not a substitute for off-device backups. OneDrive synchronization is not a distributed locking system; run only one machine against a local data directory.

## Maintenance
Stop servers first. From the project root:
```
./.venv/Scripts/python.exe backend/storage_admin.py status
./.venv/Scripts/python.exe backend/storage_admin.py backup
./.venv/Scripts/python.exe backend/storage_admin.py list
./.venv/Scripts/python.exe backend/storage_admin.py restore ".local-data/.backups/EXACT_FILENAME.json" --confirm
```
Restore validates the snapshot, preserves the previous raw state, and advances revision. Corrupted or missing migrated state is not silently reset. Restore is a deliberate rollback; newer changes may be lost. For recovery from a failed first migration, keep originals and use a validated migration snapshot.
Do not revert to Phase 1 without exporting Phase 2 changes; Phase 1 reads the legacy files, which no longer track new writes.

## Scope
- Flask routes retain all 22 route patterns and existing response fields; active record responses add IDs.
- Sales, stock, and product input validation; stock and legacy last_sales updates are one transaction.
- Old bulk sales replacement remains supported. Concurrent stale whole-list submissions can still overwrite newer changes; optimistic revision checking and frontend conflict handling are planned for Phase 4.
- No fabricated historical transactions. Full transaction history, stock movements, year/month chronology, sales-unit/revenue separation and forecasting accuracy are later phases. The old forecasting and chatbot algorithms remain.
- Legacy Express files remain on disk and must not be started against the migrated data. No deletion of the original repository, Git transfer, or production deployment.
- Storage targets a single host on a local filesystem, not distributed/multi-host storage.
- Python syntax, all 22 route patterns, original seed migration and 12 offline storage/service tests verified in the supplied environment. Flask runtime tests and Windows locking/launcher execution require local verification; Flask was not installed in the test environment.
