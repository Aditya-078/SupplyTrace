
import json
from pathlib import Path
from collections import Counter

file_path = Path("data/raw/json/drug_recalls.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

records = data.get("results", [])

print("TOTAL RECORDS:", len(records))

# Check identifier uniqueness
for field in ["event_id", "recall_number"]:
    values = [str(r.get(field, "")).strip() for r in records]
    counts = Counter(values)

    duplicates = [(key, count) for key, count in counts.items()
                  if key and count > 1]

    print(f"\n{field}")
    print("Unique values:", len(set(v for v in values if v)))
    print("Missing values:", sum(not v for v in values))
    print("Repeated identifiers:", len(duplicates))
    print("Examples:", duplicates[:5])

# Check important fields
fields = [
    "status",
    "classification",
    "recalling_firm",
    "reason_for_recall",
    "product_description",
    "recall_initiation_date",
    "report_date",
    "code_info"
]

print("\nMISSING VALUE ANALYSIS")

for field in fields:
    missing = sum(
        not str(record.get(field, "")).strip()
        for record in records
    )
    print(f"{field}: {missing} missing")

# Check recall classifications
print("\nCLASSIFICATION DISTRIBUTION")
print(Counter(r.get("classification", "Missing") for r in records))

# Check recall statuses
print("\nSTATUS DISTRIBUTION")
print(Counter(r.get("status", "Missing") for r in records))
