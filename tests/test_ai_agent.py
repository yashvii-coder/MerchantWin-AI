
import json

from agent.sales_agent import analyze_merchant
from database.db import get_merchant


def main():
    print("=" * 50)
    print("MERCHANTWIN AI - INTELLIGENCE TEST")
    print("=" * 50)

    lead_id = "L001"

    print("\nMerchant before analysis:")

    merchant = get_merchant(lead_id)

    print(json.dumps(
        merchant,
        indent=2,
        ensure_ascii=False
    ))

    print("\nAnalyzing merchant using Gemini...\n")

    result = analyze_merchant(lead_id)

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False
    ))

    print("\nMerchant after analysis:")

    print(json.dumps(
        get_merchant(lead_id),
        indent=2,
        ensure_ascii=False
    ))

    print("\nTesting consent protection...")

    blocked_result = analyze_merchant("L003")

    print(json.dumps(
        blocked_result,
        indent=2,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
