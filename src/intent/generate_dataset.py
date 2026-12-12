import csv
import random
from pathlib import Path
from collections import Counter

SEED = 42
rng = random.Random(SEED)

OUTPUT = Path("data/intent/queries.csv")

DRUGS = [
    "Sodium Chloride",
    "Dextrose",
    "Levothyroxine Sodium",
    "Methylprednisolone",
    "Acetaminophen",
    "Testosterone",
    "Lisdexamfetamine Dimesylate",
    "Bupivacaine",
    "Estradiol",
    "Lidocaine",
    "Fentanyl",
    "Morphine Sulfate",
    "Testosterone Cypionate",
    "Fentanyl Citrate",
    "Epinephrine",
    "Valsartan",
    "Bupivacaine Hydrochloride",
    "Lidocaine Hydrochloride",
    "Dextroamphetamine Sulfate",
    "Tadalafil",
]

COMPANIES = [
    "Aidapak Services",
    "Attix Pharmaceuticals",
    "King Bio",
    "The Compounding Pharmacy of America",
    "Main Street Family Pharmacy",
    "Pharmedium Services",
    "Cardinal Health",
    "Teva Pharmaceuticals USA",
    "Akorn",
    "Dr. Reddy's Laboratories",
    "Glenmark Pharmaceuticals",
]

RECALLS = [
    f"D-0001-{year}"
    for year in range(2015, 2028)
] + [
    "D-0002-2015",
    "D-0002-2016",
    "D-0232-2019",
]

YEARS = list(range(2015, 2027))

TOPICS = [
    "microbial contamination",
    "manufacturing problems",
    "medicine supply disruptions",
    "sterility concerns",
    "product quality defects",
    "pharmaceutical distribution",
    "packaging defects",
    "drug availability",
    "production interruptions",
    "medication safety",
]

COUNTRIES = [
    "Germany", "India", "France",
    "Spain", "Japan", "Italy",
]

SPORTS = [
    "football", "cricket", "tennis",
    "basketball", "hockey",
]

FOODS = [
    "pasta", "pizza", "rice",
    "soup", "bread",
]

LANGUAGES = [
    "German", "French", "Spanish",
    "Italian", "Japanese",
]

TEMPLATES = {

    "exact_lookup": [
        "Find recall {recall}",
        "Show me the record for {recall}",
        "Retrieve document {recall}",
        "Look up {recall}",
        "Open recall entry {recall}",
        "Display the FDA record {recall}",
        "Search for identifier {recall}",
        "Get the full details of {recall}",
        "Locate the notice numbered {recall}",
        "I need the document associated with {recall}",
        "Pull up {recall}",
        "Fetch recall number {recall}",
        "Return the entry identified as {recall}",
        "Can you find {recall}?",
        "Give me the original record for {recall}",
        "Where is the notice with reference {recall}?",
        "Access the enforcement record {recall}",
        "Bring up the information stored under {recall}",
        "Show the complete notice bearing ID {recall}",
        "FDA recall reference: {recall}",
    ],

    "semantic_search": [
        "Find information about {topic}",
        "Show documents discussing {topic}",
        "Search for evidence of {topic}",
        "What information is available on {topic}?",
        "Find reports related to {topic}",
        "I want to understand {topic}",
        "Give me relevant passages about {topic}",
        "Explore documents concerning {topic}",
        "Find material associated with {topic}",
        "What do the available sources say about {topic}?",
        "Identify documents covering {topic}",
        "Search the collection for discussions of {topic}",
        "Provide background information on {topic}",
        "Find regulatory material relevant to {topic}",
        "What evidence discusses {topic}?",
        "Help me investigate the general issue of {topic}",
        "Surface passages concerning {topic}",
        "Find documents with content similar to {topic}",
        "I am interested in reports about {topic}",
        "Look for descriptions of {topic}",
    ],

    "temporal_search": [
        "Show drug recalls from {year}",
        "Find shortage records published in {year}",
        "List FDA notices between {start} and {end}",
        "Retrieve recall documents dated {year}",
        "Search shortage updates after {year}",
        "Show regulatory records before {year}",
        "Find pharmaceutical notices issued during {year}",
        "List recall reports from {start} to {end}",
        "Show shortage documents for the period {start}-{end}",
        "Retrieve records available in {year}",
        "Find notices dated between {start} and {end}",
        "Search the recall archive for {year}",
        "Show documents about {drug} from {year}",
        "Find shortage reports concerning {drug} in {year}",
        "List pharmaceutical records published after {year}",
        "Retrieve notices concerning {drug} before {year}",
        "Filter recall records to the period {start}-{end}",
        "Which shortage notices were published during {year}?",
        "Show archived FDA entries from {year}",
        "Limit the search to documents dated {year}",
    ],

    "relationship_search": [
        "Which company recalled {drug}?",
        "Who manufactures {drug} according to the records?",
        "Which drugs were recalled by {company}?",
        "What was the reason for recall {recall}?",
        "Which company is responsible for {recall}?",
        "What drug is associated with {recall}?",
        "Identify the recalling firm for {drug}",
        "What products are linked to {company}?",
        "Which organization distributes {drug}?",
        "What is the recall classification of {recall}?",
        "Identify the drugs affected by {company} recalls",
        "What company is listed for shortages of {drug}?",
        "Who withdrew {drug} from the market?",
        "What caused the recall of {drug}?",
        "Which firm issued notice {recall}?",
        "What dosage is mentioned in {recall}?",
        "Which NDC identifiers are associated with {drug}?",
        "What therapeutic category contains {drug}?",
        "Identify the organization linked to {recall}",
        "Which pharmaceutical products are connected to {company}?",
    ],

    "multi_step": [
        "Find recalls of {drug} and check whether it is also listed in shortage records",
        "Which drugs recalled by {company} also appear in shortage notices?",
        "Identify the drug in {recall} and investigate its shortage status",
        "Find companies that recalled {drug} and check their other recalled products",
        "Compare recall reasons for {drug} with its shortage records",
        "Find {company} recalls and determine which affected drugs have shortage notices",
        "Trace the drug associated with {recall} across recall and shortage sources",
        "Identify manufacturers listed for {drug} and compare them with recalling firms",
        "Find recalls of {drug} and compare their reasons across different notices",
        "Determine the products affected by {company} recalls and investigate their availability",
        "Check whether the drug affected by {recall} appears in other recall notices",
        "Find shortage records for {drug} and investigate related product recalls",
        "Compare companies listed in {drug} shortage notices with firms recalling the same drug",
        "Identify the recalling firm in {recall} and investigate its other recalls",
        "Connect {drug} recall evidence with relevant shortage evidence",
        "Investigate {company} recalls and compare the affected drugs with shortage listings",
        "Find the product in {recall} and compare its recall reasons across other records",
        "Examine {drug} shortages and determine whether related recalls occurred",
        "Identify products recalled by {company} and compare their shortage statuses",
        "Trace the company and drug in {recall} and find related notices from other sources",
    ],

    "unsupported": [
        "Who won the latest {sport} championship?",
        "How do I cook {food}?",
        "What is the capital of {country}?",
        "Teach me to speak {language}",
        "Recommend a holiday destination in {country}",
        "Explain the rules of {sport}",
        "Give me a recipe for {food}",
        "What are the best universities in {country}?",
        "Translate this sentence into {language}",
        "How can I become better at {sport}?",
        "Find popular tourist attractions in {country}",
        "What ingredients do I need for {food}?",
        "Explain the grammar of {language}",
        "Tell me about the history of {sport}",
        "What is the population of {country}?",
        "Suggest a healthy version of {food}",
        "How long does it take to learn {language}?",
        "Who are the famous players in {sport}?",
        "Help me plan a vacation in {country}",
        "Recommend restaurants that serve {food}",
    ],
}


def generate_values():
    start = rng.randint(2015, 2024)
    end = rng.randint(start + 1, 2026)

    return {
        "drug": rng.choice(DRUGS),
        "company": rng.choice(COMPANIES),
        "recall": rng.choice(RECALLS),
        "year": rng.choice(YEARS),
        "start": start,
        "end": end,
        "topic": rng.choice(TOPICS),
        "country": rng.choice(COUNTRIES),
        "sport": rng.choice(SPORTS),
        "food": rng.choice(FOODS),
        "language": rng.choice(LANGUAGES),
    }


def generate_dataset():
    rows = []
    seen = set()

    for intent, templates in TEMPLATES.items():

        assert len(templates) == 20

        template_indices = list(range(20))
        rng.shuffle(template_indices)

        for position, template_index in enumerate(template_indices):

            if position < 14:
                split = "train"
            elif position < 17:
                split = "validation"
            else:
                split = "test"

            template = templates[template_index]
            template_id = f"{intent}_{template_index:02d}"

            generated = 0
            attempts = 0

            while generated < 5:

                attempts += 1

                if attempts > 1000:
                    raise RuntimeError(
                        f"Insufficient unique variations: {template_id}"
                    )

                query = template.format(**generate_values())
                normalized = query.strip().casefold()

                if normalized in seen:
                    continue

                seen.add(normalized)

                rows.append({
                    "query": query,
                    "intent": intent,
                    "template_id": template_id,
                    "split": split,
                })

                generated += 1

    rng.shuffle(rows)

    return rows


def main():
    rows = generate_dataset()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open(
        "w", encoding="utf-8", newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query",
                "intent",
                "template_id",
                "split",
            ],
        )

        writer.writeheader()
        writer.writerows(rows)

    print("Dataset saved:", OUTPUT)
    print("Total queries:", len(rows))

    print("\nIntent distribution:")
    for intent, count in sorted(
        Counter(row["intent"] for row in rows).items()
    ):
        print(intent, ":", count)

    print("\nSplit distribution:")
    for split, count in sorted(
        Counter(row["split"] for row in rows).items()
    ):
        print(split, ":", count)

    print("\nUnique templates:",
          len({row["template_id"] for row in rows}))


if __name__ == "__main__":
    main()
