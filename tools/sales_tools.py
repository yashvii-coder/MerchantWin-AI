
import uuid
import sqlite3

from contextlib import closing
from datetime import datetime

from database.db import (
    get_connection,
    get_merchant
)


# ==============================
# HELPER FUNCTIONS
# ==============================

def generate_id(prefix):
    return prefix + "-" + uuid.uuid4().hex[:10].upper()


def failure(message):
    return {
        "success": False,
        "error": message
    }


def check_consent(conn, lead_id):

    merchant = conn.execute("""
        SELECT * FROM merchants
        WHERE lead_id = ?
    """, (lead_id,)).fetchone()

    if not merchant:
        return "Merchant not found"

    if (
        not merchant["consent"]
        or merchant["status"] == "Do Not Contact"
    ):
        return "Merchant is marked Do Not Contact"

    return None


def write_log(
    conn,
    lead_id,
    action,
    details,
    result="Success"
):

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


# ==============================
# TOOL 1: AVAILABLE SLOTS
# ==============================

def get_available_slots(lead_id):

    with closing(get_connection()) as conn:

        error = check_consent(conn, lead_id)

        if error:
            return failure(error)

        rows = conn.execute("""
            SELECT slot_id, slot_time
            FROM demo_slots
            WHERE slot_id NOT IN (
                SELECT slot_id FROM meetings
            )
            AND slot_time > datetime('now', 'localtime')
            ORDER BY slot_time
            LIMIT 5
        """).fetchall()

        return {
            "success": True,
            "timezone": "Asia/Kolkata",
            "slots": [dict(row) for row in rows]
        }


# ==============================
# TOOL 2: BOOK MEETING
# ==============================

def book_meeting(
    lead_id,
    slot_id,
    product,
    confirmed=False
):

    if confirmed is not True:
        return failure(
            "Explicit merchant confirmation is required"
        )

    if product not in [
        "QR Code", "Soundbox", "POS Machine"
    ]:
        return failure("Invalid product")

    try:

        with closing(get_connection()) as conn:

            with conn:

                # Prevent simultaneous conflicting bookings
                conn.execute("BEGIN IMMEDIATE")

                error = check_consent(conn, lead_id)

                if error:
                    return failure(error)

                existing = conn.execute("""
                    SELECT meeting_id, slot_id, product
                    FROM meetings
                    WHERE lead_id = ?
                    AND status = 'Booked'
                """, (lead_id,)).fetchone()

                if existing:

                    if (
                        existing["slot_id"] == slot_id
                        and existing["product"] == product
                    ):

                        return {
                            "success": True,
                            "meeting_id": existing["meeting_id"],
                            "already_booked": True
                        }

                    return failure(
                        "Merchant already has a booked meeting"
                    )

                slot = conn.execute("""
                    SELECT slot_id, slot_time
                    FROM demo_slots
                    WHERE slot_id = ?
                    AND slot_time >
                        datetime('now', 'localtime')
                    AND slot_id NOT IN (
                        SELECT slot_id FROM meetings
                    )
                """, (slot_id,)).fetchone()

                if not slot:

                    write_log(
                        conn,
                        lead_id,
                        "Meeting Booking",
                        "Requested slot unavailable",
                        "Failed"
                    )

                    return failure(
                        "Slot unavailable. "
                        "Retrieve alternative slots."
                    )

                meeting_id = generate_id("MTG")

                conn.execute("""
                    INSERT INTO meetings (
                        meeting_id,
                        lead_id,
                        slot_id,
                        product,
                        status
                    )
                    VALUES (?, ?, ?, ?, 'Booked')
                """, (
                    meeting_id,
                    lead_id,
                    slot_id,
                    product
                ))

                conn.execute("""
                    UPDATE merchants
                    SET status = 'Meeting Booked',
                        next_action = 'Attend Product Demo'
                    WHERE lead_id = ?
                """, (lead_id,))

                write_log(
                    conn,
                    lead_id,
                    "Meeting Booking",
                    f"Meeting {meeting_id} booked"
                )

        return {
            "success": True,
            "meeting_id": meeting_id,
            "lead_id": lead_id,
            "slot_time": slot["slot_time"],
            "product": product,
            "simulated": True,
            "verification_required": True
        }

    except sqlite3.Error:

        return failure(
            "Database booking failed. "
            "Verify existing bookings before retrying."
        )


# ==============================
# TOOL 3: VERIFY BOOKING
# ==============================

def verify_booking(lead_id, meeting_id):

    with closing(get_connection()) as conn:

        with conn:

            meeting = conn.execute("""
                SELECT
                    m.meeting_id,
                    m.lead_id,
                    m.product,
                    m.status,
                    s.slot_time
                FROM meetings m
                JOIN demo_slots s
                    ON m.slot_id = s.slot_id
                WHERE m.meeting_id = ?
                AND m.lead_id = ?
                AND m.status = 'Booked'
            """, (
                meeting_id,
                lead_id
            )).fetchone()

            if not meeting:
                return failure(
                    "Booking could not be verified"
                )

            write_log(
                conn,
                lead_id,
                "Booking Verification",
                f"Meeting {meeting_id} verified"
            )

            return {
                "success": True,
                "verified": True,
                "simulated": True,
                "meeting": dict(meeting)
            }


# ==============================
# TOOL 4: SCHEDULE FOLLOW-UP
# ==============================

def schedule_followup(
    lead_id,
    followup_date,
    reason,
    confirmed=False
):

    if confirmed is not True:
        return failure(
            "Merchant confirmation is required"
        )

    try:

        date = datetime.strptime(
            followup_date,
            "%Y-%m-%d %H:%M:%S"
        )

        if date <= datetime.now():
            return failure(
                "Follow-up must be in the future"
            )

    except ValueError:

        return failure(
            "Use YYYY-MM-DD HH:MM:SS format"
        )

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            error = check_consent(conn, lead_id)

            if error:
                return failure(error)

            existing = conn.execute("""
                SELECT followup_id
                FROM followups
                WHERE lead_id = ?
                AND followup_date = ?
                AND status = 'Pending'
            """, (
                lead_id,
                followup_date
            )).fetchone()

            if existing:

                return {
                    "success": True,
                    "followup_id": existing["followup_id"],
                    "already_scheduled": True
                }

            followup_id = generate_id("FUP")

            conn.execute("""
                INSERT INTO followups (
                    followup_id,
                    lead_id,
                    followup_date,
                    reason
                )
                VALUES (?, ?, ?, ?)
            """, (
                followup_id,
                lead_id,
                followup_date,
                reason
            ))

            conn.execute("""
                UPDATE merchants
                SET status = 'Follow-up Scheduled',
                    next_action = 'Complete Follow-up'
                WHERE lead_id = ?
                AND status != 'Meeting Booked'
            """, (lead_id,))

            write_log(
                conn,
                lead_id,
                "Follow-up Scheduled",
                reason
            )

    return {
        "success": True,
        "followup_id": followup_id,
        "followup_date": followup_date
    }


# ==============================
# TOOL 5: HUMAN ESCALATION
# ==============================

def escalate_to_human(lead_id, reason):

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            error = check_consent(conn, lead_id)

            if error:
                return failure(error)

            existing = conn.execute("""
                SELECT escalation_id
                FROM escalations
                WHERE lead_id = ?
                AND reason = ?
                AND status = 'Pending'
            """, (lead_id, reason)).fetchone()

            if existing:

                return {
                    "success": True,
                    "escalation_id": existing["escalation_id"],
                    "already_escalated": True
                }

            escalation_id = generate_id("ESC")

            conn.execute("""
                INSERT INTO escalations (
                    escalation_id,
                    lead_id,
                    reason
                )
                VALUES (?, ?, ?)
            """, (
                escalation_id,
                lead_id,
                reason
            ))

            conn.execute("""
                UPDATE merchants
                SET status = 'Review Required',
                    next_action = 'Human Review'
                WHERE lead_id = ?
                AND status != 'Meeting Booked'
            """, (lead_id,))

            write_log(
                conn,
                lead_id,
                "Human Escalation",
                reason
            )

    return {
        "success": True,
        "escalation_id": escalation_id,
        "message": "Human review task created"
    }


# ==============================
# TOOL 6: DO NOT CONTACT
# ==============================

def mark_do_not_contact(lead_id):

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            cursor = conn.execute("""
                UPDATE merchants
                SET consent = 0,
                    status = 'Do Not Contact',
                    next_action = 'Do Not Contact'
                WHERE lead_id = ?
            """, (lead_id,))

            if cursor.rowcount == 0:
                return failure("Merchant not found")

            conn.execute("""
                UPDATE followups
                SET status = 'Cancelled'
                WHERE lead_id = ?
                AND status = 'Pending'
            """, (lead_id,))

            write_log(
                conn,
                lead_id,
                "Consent Revoked",
                "Merchant requested no further outreach"
            )

    return {
        "success": True,
        "message": "Future outreach blocked"
    }


# ==============================
# TOOL 7: SAVE CONVERSATION
# ==============================

def save_conversation(
    lead_id,
    summary,
    language,
    outcome
):

    with closing(get_connection()) as conn:

        with conn:

            error = check_consent(conn, lead_id)

            if error:
                return failure(error)

            cursor = conn.execute("""
                INSERT INTO conversations (
                    lead_id,
                    summary,
                    language,
                    outcome
                )
                VALUES (?, ?, ?, ?)
            """, (
                lead_id,
                summary,
                language,
                outcome
            ))

            conversation_id = cursor.lastrowid

            write_log(
                conn,
                lead_id,
                "Conversation Saved",
                outcome
            )

    return {
        "success": True,
        "conversation_id": conversation_id
    }
