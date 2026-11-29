
def calculate_lead_score(merchant):

    if not merchant.get("consent"):
        return {
            "score": 0,
            "priority": "Blocked",
            "reasons": ["Merchant has not provided consent"]
        }

    score = 0
    reasons = []

    # 1. Merchant interest: 40 points
    interest = merchant.get("interest_level")

    interest_scores = {
        "High": 40,
        "Medium": 25,
        "Low": 10
    }

    points = interest_scores.get(interest, 0)
    score += points

    reasons.append(
        f"Interest level: {interest} (+{points})"
    )

    # 2. Daily transactions: 25 points
    transactions = merchant.get(
        "daily_transactions"
    ) or 0

    if transactions >= 150:
        points = 25
    elif transactions >= 75:
        points = 20
    elif transactions >= 30:
        points = 15
    else:
        points = 5

    score += points

    reasons.append(
        f"Daily transactions: {transactions} (+{points})"
    )

    # 3. Monthly revenue: 15 points
    revenue = merchant.get(
        "monthly_revenue"
    ) or 0

    if revenue >= 500000:
        points = 15
    elif revenue >= 200000:
        points = 10
    else:
        points = 5

    score += points

    reasons.append(
        f"Business revenue (+{points})"
    )

    # 4. Identified payment problem: 10 points
    if str(merchant.get("pain_point") or "").strip():
        score += 10
        reasons.append("Identified payment problem (+10)")

    # 5. Product interest: 10 points
    product = merchant.get("interested_product")

    if product in ["QR Code", "Soundbox", "POS Machine"]:
        score += 10
        reasons.append("Specific product interest (+10)")

    # Assign priority
    if score >= 75:
        priority = "High"
    elif score >= 50:
        priority = "Medium"
    else:
        priority = "Low"

    return {
        "score": score,
        "priority": priority,
        "reasons": reasons
    }
