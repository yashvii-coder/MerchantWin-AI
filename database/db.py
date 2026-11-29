
import json
import sqlite3
import csv
import uuid

from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timedelta

from utils.config import get_config_value

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
configured_db_path = get_config_value("MERCHANTWIN_DB_PATH")
DB_PATH = Path(configured_db_path).expanduser() if configured_db_path else (
    BASE_DIR / "database" / "merchantwin.db"
)
if not DB_PATH.is_absolute():
    DB_PATH = BASE_DIR / DB_PATH
CSV_PATH = BASE_DIR / "data" / "leads.csv"


# ==============================
# DATABASE CONNECTION
# ==============================

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_connection():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ==============================
# CREATE DATABASE TABLES
# ==============================

def init_db():

    with db_connection() as conn:

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS merchants (
            lead_id TEXT PRIMARY KEY,
            owner_name TEXT NOT NULL,
            business_name TEXT NOT NULL,
            business_type TEXT,
            city TEXT,
            monthly_revenue REAL,
            daily_transactions INTEGER,
            payment_method TEXT,
            pain_point TEXT,
            interested_product TEXT,
            interest_level TEXT,
            preferred_language TEXT,
            lead_source TEXT,
            consent INTEGER NOT NULL DEFAULT 0
                CHECK(consent IN (0, 1)),
            status TEXT DEFAULT 'New',
            lead_score INTEGER
                CHECK(lead_score BETWEEN 0 AND 100),
            next_action TEXT DEFAULT 'Pending Analysis',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS conversations (
            conversation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id TEXT NOT NULL,
            summary TEXT,
            language TEXT,
            outcome TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id)
                REFERENCES merchants(lead_id)
        );

        CREATE TABLE IF NOT EXISTS demo_slots (
            slot_id TEXT PRIMARY KEY,
            slot_time TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS meetings (
            meeting_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            slot_id TEXT NOT NULL UNIQUE,
            product TEXT,
            status TEXT DEFAULT 'Booked',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id)
                REFERENCES merchants(lead_id),
            FOREIGN KEY (slot_id)
                REFERENCES demo_slots(slot_id)
        );

        CREATE TABLE IF NOT EXISTS followups (
            followup_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            followup_date TEXT NOT NULL,
            reason TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id)
                REFERENCES merchants(lead_id)
        );

        CREATE TABLE IF NOT EXISTS activity_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id TEXT,
            action TEXT NOT NULL,
            details TEXT,
            result TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id)
                REFERENCES merchants(lead_id)
        );

        CREATE TABLE IF NOT EXISTS lead_analyses (
            lead_id TEXT PRIMARY KEY,
            result_json TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id)
                REFERENCES merchants(lead_id)
        );

        CREATE TABLE IF NOT EXISTS escalations (
            escalation_id TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id)
                REFERENCES merchants(lead_id)
        );
        """)

    print("Database tables created successfully.")


# ==============================
# IMPORT CSV DATA
# ==============================

def import_merchants():

    if not CSV_PATH.exists():
        raise FileNotFoundError("leads.csv not found")

    with open(CSV_PATH, newline="", encoding="utf-8") as file:

        records = list(csv.DictReader(file))

    with db_connection() as conn:

        before = conn.execute(
            "SELECT COUNT(*) FROM merchants"
        ).fetchone()[0]

        for row in records:

            consent = int(
                row["consent"].strip().lower()
                in ("true", "1", "yes")
            )

            conn.execute("""
                INSERT INTO merchants (
                    lead_id,
                    owner_name,
                    business_name,
                    business_type,
                    city,
                    monthly_revenue,
                    daily_transactions,
                    payment_method,
                    pain_point,
                    interested_product,
                    interest_level,
                    preferred_language,
                    lead_source,
                    consent,
                    status,
                    lead_score,
                    next_action,
                    created_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                ON CONFLICT(lead_id) DO NOTHING
            """, (
                row["lead_id"],
                row["owner_name"],
                row["business_name"],
                row["business_type"],
                row["city"],
                float(row["monthly_revenue"]),
                int(row["daily_transactions"]),
                row["payment_method"],
                row["pain_point"],
                row["interested_product"],
                row["interest_level"],
                row["preferred_language"],
                row["lead_source"],
                consent,
                row["status"] if consent
                    else "Do Not Contact",
                None,
                row["next_action"] if consent
                    else "Do Not Contact",
                row["created_at"]
            ))

        after = conn.execute(
            "SELECT COUNT(*) FROM merchants"
        ).fetchone()[0]

    print(f"New merchants imported: {after - before}")
    print(f"Total merchants in database: {after}")


# ==============================
# RETRIEVE MERCHANTS
# ==============================

def get_all_merchants():

    with db_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM merchants
            ORDER BY created_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_merchant(lead_id):

    with db_connection() as conn:

        row = conn.execute("""
            SELECT * FROM merchants
            WHERE lead_id = ?
        """, (lead_id,)).fetchone()

    return dict(row) if row else None


# ==============================
# REGISTER NEW MERCHANT
# ==============================

def create_merchant(data):

    lead_id = "L-" + uuid.uuid4().hex[:12].upper()

    consent = int(
        str(data.get("consent", False)).lower()
        in ("true", "1", "yes")
    )

    status = "New" if consent else "Do Not Contact"

    with db_connection() as conn:

        conn.execute("""
            INSERT INTO merchants (
                lead_id,
                owner_name,
                business_name,
                business_type,
                city,
                monthly_revenue,
                daily_transactions,
                payment_method,
                pain_point,
                interested_product,
                interest_level,
                preferred_language,
                lead_source,
                consent,
                status,
                next_action
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            lead_id,
            data["owner_name"],
            data["business_name"],
            data.get("business_type"),
            data.get("city"),
            data.get("monthly_revenue"),
            data.get("daily_transactions"),
            data.get("payment_method"),
            data.get("pain_point"),
            data.get("interested_product"),
            data.get("interest_level", "Medium"),
            data.get("preferred_language", "Hindi"),
            "Website Enquiry",
            consent,
            status,
            "Pending Analysis" if consent
                else "Do Not Contact"
        ))

        conn.execute("""
            INSERT INTO activity_logs (
                lead_id, action, details, result
            )
            VALUES (?, ?, ?, ?)
        """, (
            lead_id,
            "Lead Created",
            "Merchant submitted enquiry",
            "Success"
        ))

    return lead_id


# ==============================
# UPDATE AI ANALYSIS
# ==============================

def update_lead_analysis(
    lead_id,
    score,
    next_action,
    status="Qualified"
):

    if not isinstance(score, int) or not 0 <= score <= 100:
        raise ValueError("Score must be an integer from 0 to 100")

    with db_connection() as conn:

        cursor = conn.execute("""
            UPDATE merchants
            SET lead_score = ?,
                next_action = ?,
                status = ?
            WHERE lead_id = ?
              AND consent = 1
              AND status != 'Do Not Contact'
        """, (
            score,
            next_action,
            status,
            lead_id
        ))

        if cursor.rowcount == 0:
            return False

        conn.execute("""
            INSERT INTO activity_logs (
                lead_id, action, details, result
            )
            VALUES (?, ?, ?, ?)
        """, (
            lead_id,
            "Lead Analysis",
            f"Score: {score}; Next action: {next_action}",
            "Success"
        ))

    return True


def save_ai_analysis(lead_id, result):

    if not isinstance(result, dict):
        raise TypeError("Analysis result must be a dictionary")

    result_json = json.dumps(
        result,
        ensure_ascii=False
    )

    with db_connection() as conn:

        conn.execute("""
            INSERT INTO lead_analyses (
                lead_id,
                result_json,
                updated_at
            )
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(lead_id) DO UPDATE SET
                result_json = excluded.result_json,
                updated_at = CURRENT_TIMESTAMP
        """, (
            lead_id,
            result_json
        ))


def get_ai_analysis(lead_id):

    with db_connection() as conn:

        row = conn.execute("""
            SELECT result_json
            FROM lead_analyses
            WHERE lead_id = ?
        """, (lead_id,)).fetchone()

    if not row:
        return None

    return json.loads(row["result_json"])


# ==============================
# ACTIVITY LOGGING
# ==============================

def log_activity(
    lead_id,
    action,
    details,
    result="Success"
):

    with db_connection() as conn:

        conn.execute("""
            INSERT INTO activity_logs (
                lead_id, action, details, result
            )
            VALUES (?, ?, ?, ?)
        """, (
            lead_id,
            action,
            details,
            result
        ))


def get_activity_logs():

    with db_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM activity_logs
            ORDER BY log_id DESC
        """).fetchall()

    return [dict(row) for row in rows]


# ==============================
# GENERATE DEMO SLOTS
# ==============================

def seed_demo_slots():

    with db_connection() as conn:

        for day in range(1, 4):

            date = datetime.now() + timedelta(days=day)

            for hour in [10, 11, 14, 15, 16]:

                slot_time = date.replace(
                    hour=hour,
                    minute=0,
                    second=0,
                    microsecond=0
                ).strftime("%Y-%m-%d %H:%M:%S")

                slot_id = (
                    "SLOT-" +
                    date.strftime("%Y%m%d") +
                    f"-{hour:02d}"
                )

                conn.execute("""
                    INSERT OR IGNORE INTO demo_slots (
                        slot_id, slot_time
                    )
                    VALUES (?, ?)
                """, (slot_id, slot_time))

    print("Simulated demo slots initialized.")


def get_meetings():

    with db_connection() as conn:

        rows = conn.execute("""
            SELECT
                m.meeting_id,
                m.lead_id,
                b.business_name,
                m.product,
                s.slot_time,
                m.status
            FROM meetings m
            JOIN merchants b
                ON m.lead_id = b.lead_id
            JOIN demo_slots s
                ON m.slot_id = s.slot_id
            ORDER BY s.slot_time
        """).fetchall()

    return [dict(row) for row in rows]


def get_available_demo_slots():

    with db_connection() as conn:

        rows = conn.execute("""
            SELECT slot_id, slot_time
            FROM demo_slots
            WHERE slot_id NOT IN (
                SELECT slot_id FROM meetings
            )
            AND slot_time > datetime('now', 'localtime')
            ORDER BY slot_time
        """).fetchall()

    return [dict(row) for row in rows]


def get_followups():

    with db_connection() as conn:

        rows = conn.execute("""
            SELECT
                f.followup_id,
                b.business_name,
                f.followup_date,
                f.reason,
                f.status
            FROM followups f
            JOIN merchants b
                ON f.lead_id = b.lead_id
            ORDER BY f.followup_date
        """).fetchall()

    return [dict(row) for row in rows]


def get_escalations():

    with db_connection() as conn:

        rows = conn.execute("""
            SELECT
                e.escalation_id,
                b.business_name,
                e.reason,
                e.status,
                e.created_at
            FROM escalations e
            JOIN merchants b
                ON e.lead_id = b.lead_id
            ORDER BY e.created_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


# ==============================
# DASHBOARD METRICS
# ==============================

def get_dashboard_stats():

    with db_connection() as conn:

        return {
            "total_merchants": conn.execute(
                "SELECT COUNT(*) FROM merchants"
            ).fetchone()[0],

            "qualified_leads": conn.execute("""
                SELECT COUNT(*) FROM merchants
                WHERE status = 'Qualified'
            """).fetchone()[0],

            "high_priority": conn.execute("""
                SELECT COUNT(*) FROM merchants
                WHERE lead_score >= 75
                AND consent = 1
            """).fetchone()[0],

            "meetings_booked": conn.execute("""
                SELECT COUNT(*) FROM meetings
                WHERE status = 'Booked'
            """).fetchone()[0],

            "pending_followups": conn.execute("""
                SELECT COUNT(*) FROM followups
                WHERE status = 'Pending'
            """).fetchone()[0],

            "pending_escalations": conn.execute("""
                SELECT COUNT(*) FROM escalations
                WHERE status = 'Pending'
            """).fetchone()[0]
        }


def initialize_database():
    init_db()

    with db_connection() as conn:
        merchant_count = conn.execute(
            "SELECT COUNT(*) FROM merchants"
        ).fetchone()[0]
        slot_count = conn.execute(
            "SELECT COUNT(*) FROM demo_slots"
        ).fetchone()[0]

    if merchant_count == 0:
        import_merchants()

    if slot_count == 0:
        seed_demo_slots()


# ==============================
# INITIALIZE PROJECT DATABASE
# ==============================

if __name__ == "__main__":

    initialize_database()

    print("\nDashboard statistics:")

    for key, value in get_dashboard_stats().items():
        print(f"{key}: {value}")

    print(f"\nDatabase location: {DB_PATH}")
    print("MerchantWin AI database is ready!")
