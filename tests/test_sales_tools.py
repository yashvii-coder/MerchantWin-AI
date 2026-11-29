
import pytest

from database import db

from tools.sales_tools import (
    get_available_slots,
    book_meeting,
    verify_booking,
    schedule_followup,
    escalate_to_human,
    mark_do_not_contact
)

from datetime import datetime, timedelta


@pytest.fixture(autouse=True)
def setup_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "test_merchantwin.db"
    )

    db.init_db()
    db.import_merchants()
    db.seed_demo_slots()


def test_available_slots():

    result = get_available_slots("L001")

    assert result["success"]
    assert len(result["slots"]) > 0


def test_meeting_booking():

    slots = get_available_slots("L001")

    slot_id = slots["slots"][0]["slot_id"]

    result = book_meeting(
        "L001",
        slot_id,
        "QR Code",
        confirmed=True
    )

    assert result["success"]

    verification = verify_booking(
        "L001",
        result["meeting_id"]
    )

    assert verification["verified"]

    merchant = db.get_merchant("L001")

    assert merchant["status"] == "Meeting Booked"


def test_duplicate_booking():

    slot_id = get_available_slots(
        "L001"
    )["slots"][0]["slot_id"]

    first = book_meeting(
        "L001",
        slot_id,
        "QR Code",
        confirmed=True
    )

    second = book_meeting(
        "L001",
        slot_id,
        "QR Code",
        confirmed=True
    )

    assert first["success"]
    assert second["already_booked"]

    assert (
        first["meeting_id"]
        == second["meeting_id"]
    )


def test_slot_conflict():

    slot_id = get_available_slots(
        "L001"
    )["slots"][0]["slot_id"]

    first = book_meeting(
        "L001",
        slot_id,
        "QR Code",
        confirmed=True
    )

    second = book_meeting(
        "L002",
        slot_id,
        "Soundbox",
        confirmed=True
    )

    assert first["success"]
    assert not second["success"]


def test_confirmation_required():

    slot_id = get_available_slots(
        "L001"
    )["slots"][0]["slot_id"]

    result = book_meeting(
        "L001",
        slot_id,
        "QR Code",
        confirmed=False
    )

    assert not result["success"]


def test_consent_protection():

    result = get_available_slots("L003")

    assert not result["success"]


def test_followup():

    future_date = (
        datetime.now() + timedelta(days=1)
    ).strftime("%Y-%m-%d %H:%M:%S")

    result = schedule_followup(
        "L001",
        future_date,
        "Merchant requested more time",
        confirmed=True
    )

    assert result["success"]


def test_escalation():

    result = escalate_to_human(
        "L001",
        "Merchant requested pricing details"
    )

    assert result["success"]


def test_opt_out():

    result = mark_do_not_contact("L001")

    assert result["success"]

    merchant = db.get_merchant("L001")

    assert merchant["consent"] == 0

    assert not get_available_slots(
        "L001"
    )["success"]
