
import json
from pathlib import Path

file_path = Path("data/raw/json/drug_recalls.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("Top-level keys:")
print(data.keys())

records = data.get("results", [])

print("\nTotal recall records:")
print(len(records))

if records:
    print("\nFirst recall record:")
    print(json.dumps(records[0], indent=4))
