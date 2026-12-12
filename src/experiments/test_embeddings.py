import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "retrieval"))
import time
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

start = time.perf_counter()

model = SentenceTransformer(MODEL_NAME)

print("Model loading time:", round(time.perf_counter() - start, 2))
print("Device:", model.device)
print("Embedding dimensions:", model.get_sentence_embedding_dimension())
print("Maximum sequence length:", model.max_seq_length)

pairs = [
    ("Paracetamol", "Acetaminophen"),

    ("Drug shortage", "Medicine supply disruption"),

    ("Lack of Assurance of Sterility",
     "Microbial contamination concerns"),

    ("Drug recall",
     "Withdrawal of pharmaceutical products"),

    ("Paracetamol", "Insulin"),

    ("Drug shortage", "Football championship"),

    ("The company recalled Testosterone.",
     "The company did not recall Testosterone."),

    ("D-0232-2019", "D-0233-2019")
]

print("\nSEMANTIC SIMILARITY TEST")
print("=" * 70)

for text_a, text_b in pairs:

    embeddings = model.encode(
        [text_a, text_b],
        normalize_embeddings=True
    )

    similarity = float(embeddings[0] @ embeddings[1])

    print("\nText A:", text_a)
    print("Text B:", text_b)
    print(f"Cosine similarity: {similarity:.4f}")