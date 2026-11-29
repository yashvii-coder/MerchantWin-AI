from database import db


def test_fresh_database_is_initialized_without_overwriting_existing_data(
    tmp_path,
    monkeypatch
):
    database_path = tmp_path / "nested" / "merchantwin.db"
    monkeypatch.setattr(db, "DB_PATH", database_path)

    db.initialize_database()

    assert database_path.is_file()
    assert db.get_all_merchants()
    assert db.get_available_demo_slots()

    with db.db_connection() as conn:
        conn.execute(
            "UPDATE merchants SET business_name = ? WHERE lead_id = ?",
            ("Preserved Merchant", "L001")
        )

    db.initialize_database()

    assert db.get_merchant("L001")["business_name"] == "Preserved Merchant"
