import re
import numpy as np

from src.reasoning.answer_generator import normalize


def extract_evidence(
    query,
    documents,
    model,
    limit=3,
    threshold=0.45
):

    candidates = []
    seen = set()

    # Narrow entity-specific query constraint.

    entity_match = re.search(
        r"\bfind information about\s+(.+?)[?.!]*$",
        query,
        flags=re.IGNORECASE
    )

    target_entity = (
        normalize(entity_match.group(1))
        if entity_match
        else None
    )

    for document in documents:

        text = document.get("text") or ""

        sentences = re.split(
            r"(?<=[.!?])\s+|\n+",
            text
        )

        for sentence in sentences:

            sentence = sentence.strip()

            if not 40 <= len(sentence) <= 1500:
                continue

            key = normalize(sentence)

            if key in seen:
                continue

            if target_entity:

                if not re.search(
                    r"(?<!\w)"
                    + re.escape(target_entity)
                    + r"(?!\w)",
                    key
                ):
                    continue

            seen.add(key)

            candidates.append({
                "claim": sentence,
                "document_id": document["document_id"],
                "source_url": document.get("source_url"),
                "method": "semantic_extractive",
                "status": "source_reported"
            })

    if not candidates:
        return []

    query_vector = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )[0]

    sentence_vectors = model.encode(
        [item["claim"] for item in candidates],
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    scores = sentence_vectors @ query_vector

    ranking = np.argsort(-scores)

    selected = []

    for index in ranking:

        score = float(scores[index])

        if score < threshold:
            continue

        candidate = candidates[index].copy()

        candidate["semantic_similarity"] = score

        selected.append(candidate)

        if len(selected) >= limit:
            break

    return selected
