
from utils.lead_scoring import calculate_lead_score


def test_high_priority_merchant():

    merchant = {
        "consent": True,
        "interest_level": "High",
        "daily_transactions": 150,
        "monthly_revenue": 500000,
        "pain_point": "Missed payment notifications",
        "interested_product": "Soundbox"
    }

    result = calculate_lead_score(merchant)

    assert result["score"] == 100
    assert result["priority"] == "High"


def test_no_consent():

    merchant = {
        "consent": False,
        "interest_level": "High"
    }

    result = calculate_lead_score(merchant)

    assert result["score"] == 0
    assert result["priority"] == "Blocked"


def test_low_priority_merchant():

    merchant = {
        "consent": True,
        "interest_level": "Low",
        "daily_transactions": 10,
        "monthly_revenue": 50000,
        "pain_point": "",
        "interested_product": "Undecided"
    }

    result = calculate_lead_score(merchant)

    assert result["score"] == 20
    assert result["priority"] == "Low"
