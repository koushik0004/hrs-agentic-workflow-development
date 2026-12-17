# Enhance `seed_db.py` for Amendment-Only (Upsert) Seeding

Update `seed_db.py` so that running `make seed` (or `python seed_db.py`) multiple times is non-destructive and only inserts new rows or updates modified rows from `opportunities.csv` and `activities.csv`, preserving existing data in `proposals` and `idempotency_log`.

## Step-by-Step Instructions

1. **Make `init_schema(conn)` non-destructive**
   - In `seed_db.py`, remove all `DROP TABLE IF EXISTS ...;` statements from `init_schema()`.
   - Change `CREATE TABLE <name>` to `CREATE TABLE IF NOT EXISTS <name>` for `opportunities`, `activities`, `proposals`, and `idempotency_log`.
   - Keep `PRAGMA foreign_keys = ON;`.

2. **Convert `load_csv()` to an upsert (`INSERT ... ON CONFLICT DO UPDATE`)**
   - Update `load_csv(conn, csv_path, table, pk_col)` (or rename to `upsert_csv`) to accept the primary key column name (`"id"` for `opportunities`, `"activity_id"` for `activities`).
   - Build an `INSERT INTO {table} ({col_names}) VALUES ({placeholders}) ON CONFLICT({pk_col}) DO UPDATE SET ...` statement:
     - Set every non-PK column to `excluded.<col>`.
     - Add a `WHERE` clause on `DO UPDATE` comparing `{table}.{col} IS NOT excluded.{col}` (joined with `OR`) so unchanged rows are not rewritten.
   - Keep `opportunities` upserted before `activities` so foreign key constraints on `activities.opportunity_id` remain satisfied.

3. **Verify**
   - Run `make seed` on an existing database and confirm:
     - Existing `proposals` and `idempotency_log` rows are preserved.
     - Re-running `make seed` with unchanged CSVs succeeds without errors or duplicates.
     - Adding a new row or modifying an existing row in `opportunities.csv` / `activities.csv` and running `make seed` applies only the amendment, verifiable via `make inspect-db`.
