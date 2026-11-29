
import random
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

random.seed(42)

first_names = [
    "Rajesh", "Amit", "Priya", "Neha", "Suresh",
    "Rahul", "Anjali", "Vikram", "Pooja", "Rohit",
    "Manoj", "Sneha", "Kiran", "Deepak", "Riya"
]

last_names = [
    "Sharma", "Gupta", "Patel", "Singh", "Shah",
    "Verma", "Mehta", "Joshi", "Yadav", "Jain"
]

business_types = {
    "Retail Store": [
        "General Store", "Supermart", "Daily Needs"
    ],
    "Restaurant": [
        "Kitchen", "Restaurant", "Food Corner"
    ],
    "Cafe": [
        "Cafe", "Coffee House", "Bistro"
    ],
    "Pharmacy": [
        "Medical Store", "Pharmacy", "Healthcare"
    ],
    "Salon": [
        "Salon", "Beauty Studio", "Makeover"
    ],
    "Clothing Store": [
        "Fashion", "Garments", "Collection"
    ],
    "Electronics Store": [
        "Electronics", "Digital World", "Mobile Store"
    ],
    "Grocery Store": [
        "Grocery", "Fresh Mart", "Provision Store"
    ],
    "Bakery": [
        "Bakery", "Cake House", "Sweet Treats"
    ]
}

cities = [
    "Mumbai", "Thane", "Pune", "Delhi",
    "Bengaluru", "Ahmedabad", "Surat",
    "Hyderabad", "Jaipur", "Nagpur"
]

pain_points = {
    "Missed payment notifications": "Soundbox",
    "Difficulty confirming UPI payments": "Soundbox",
    "Need to accept digital payments": "QR Code",
    "Customers prefer cashless payments": "QR Code",
    "Need to accept card payments": "POS Machine",
    "High volume of card transactions": "POS Machine",
    "Unsure which payment solution to use": "Undecided"
}

payment_methods = [
    "Cash Only",
    "Cash and UPI",
    "UPI",
    "Cash and Card",
    "Cash, UPI and Card"
]

lead_sources = [
    "Website Enquiry",
    "Referral",
    "Marketing Campaign",
    "CSV Import"
]

languages = ["English", "Hindi", "Hinglish"]

records = []

for i in range(1, 101):

    first_name = random.choice(first_names)
    last_name = random.choice(last_names)

    business_type = random.choice(
        list(business_types.keys())
    )

    business_name = (
        f"{last_name} "
        f"{random.choice(business_types[business_type])}"
    )

    pain_point = random.choice(
        list(pain_points.keys())
    )

    consent = random.choices(
        [True, False],
        weights=[90, 10]
    )[0]

    record = {
        "lead_id": f"L{i:03d}",
        "owner_name": f"{first_name} {last_name}",
        "business_name": business_name,
        "business_type": business_type,
        "city": random.choice(cities),
        "monthly_revenue": random.randrange(
            50000, 1500001, 10000
        ),
        "daily_transactions": random.randint(10, 300),
        "payment_method": random.choice(payment_methods),
        "pain_point": pain_point,
        "interested_product": pain_points[pain_point],
        "interest_level": random.choices(
            ["High", "Medium", "Low"],
            weights=[35, 40, 25]
        )[0],
        "preferred_language": random.choice(languages),
        "lead_source": random.choice(lead_sources),
        "consent": consent,
        "status": "New" if consent else "Do Not Contact",
        "lead_score": None,
        "next_action": "Pending Analysis" if consent
                       else "Do Not Contact",
        "created_at": (
            datetime.now() -
            timedelta(days=random.randint(0, 30))
        ).strftime("%Y-%m-%d %H:%M:%S")
    }

    records.append(record)

df = pd.DataFrame(records)

output_path = Path(__file__).resolve().parent / "leads.csv"

df.to_csv(output_path, index=False)

print("Merchant dataset generated successfully!")
print(f"Total merchants: {len(df)}")
print(f"Total columns: {len(df.columns)}")
print(f"File saved at: {output_path}")

print("\nSample merchant records:")
print(df.head())
