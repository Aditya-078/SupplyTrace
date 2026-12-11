
import json
from pathlib import Path

file_path = Path("data/raw/json/drug_shortages.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("Top-level keys:")
print(data.keys())

print("\nTotal records:")
print(len(data.get("results", [])))

print("\nFirst record:")
print(json.dumps(data["results"][0], indent=4))
