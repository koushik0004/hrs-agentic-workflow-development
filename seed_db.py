import csv
import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR))  # e.g. set DATA_DIR=./data if moved
DB_PATH = Path(os.getenv("CRM_DB_PATH", BASE_DIR / "crm.db"))
OPP_CSV = DATA_DIR / "opportunities.csv"
ACT_CSV = DATA_DIR / "activities.csv"


def init_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript("""
        DROP TABLE IF EXISTS idempotency_log;
        DROP TABLE IF EXISTS proposals;
        DROP TABLE IF EXISTS activities;
        DROP TABLE IF EXISTS opportunities;

        CREATE TABLE opportunities (
            id TEXT PRIMARY KEY,
            account TEXT NOT NULL,
            stage INTEGER NOT NULL,
            region TEXT NOT NULL,
            owner TEXT NOT NULL,
            amount_eur INTEGER NOT NULL,
            forecast TEXT NOT NULL CHECK (forecast IN ('Best', 'Mid', 'Worst')),
            close_date TEXT NOT NULL,
            last_customer_touch TEXT NOT NULL,
            next_step_due TEXT NOT NULL,
            record_version TEXT NOT NULL
        );

        CREATE TABLE activities (
            activity_id TEXT PRIMARY KEY,
            opportunity_id TEXT NOT NULL,
            date TEXT NOT NULL,
            type TEXT NOT NULL,
            source TEXT NOT NULL,
            content TEXT NOT NULL,
            FOREIGN KEY (opportunity_id) REFERENCES opportunities (id)
        );

        CREATE TABLE proposals (
            proposal_id TEXT PRIMARY KEY,
            opportunity_id TEXT NOT NULL,
            proposed_by TEXT NOT NULL,
            old_forecast TEXT NOT NULL,
            new_forecast TEXT NOT NULL CHECK (new_forecast IN ('Best', 'Mid', 'Worst')),
            record_version TEXT NOT NULL,
            evidence_ids TEXT NOT NULL,
            rationale TEXT,
            proposal_hash TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'approved', 'rejected', 'committed')),
            approved_by TEXT,
            approval_token TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (opportunity_id) REFERENCES opportunities (id)
        );

        CREATE TABLE idempotency_log (
            idempotency_key TEXT PRIMARY KEY,
            proposal_id TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('pending', 'committed', 'failed')),
            audit_reference TEXT,
            new_record_version TEXT,
            error_code INTEGER,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (proposal_id) REFERENCES proposals (proposal_id)
        );
    """)

def load_csv(conn: sqlite3.Connection, csv_path: Path, table: str) -> int:
    with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return 0
    cols = list(rows[0].keys())
    placeholders = ", ".join(["?"] * len(cols))
    col_names = ", ".join(cols)
    sql = f"INSERT INTO {table} ({col_names}) VALUES ({placeholders})"
    values = [tuple(row[c] for c in cols) for row in rows]
    conn.executemany(sql, values)
    return len(values)


def seed_database() -> None:
    if not OPP_CSV.exists() or not ACT_CSV.exists():
        raise FileNotFoundError("Ensure opportunities.csv and activities.csv are in the working directory.")
    with sqlite3.connect(DB_PATH) as conn:
        init_schema(conn)
        opp_count = load_csv(conn, OPP_CSV, "opportunities")
        act_count = load_csv(conn, ACT_CSV, "activities")
        conn.commit()
    print(f"Seeded {DB_PATH}: {opp_count} opportunities, {act_count} activities.")


if __name__ == "__main__":
    seed_database()