
from extract_entities import nlp


VERB_MAPPING = {
    "manufacture": "MANUFACTURES",
    "distribute": "DISTRIBUTES",
    "recall": "RECALLS_DRUG",
}


UNCERTAIN_MODALS = {
    "may",
    "might",
    "could",
    "would",
    "should",
    "can",
    "must",
    "will",
    "shall",
}


def normalize_text(text):

    return " ".join(text.casefold().split())


def find_entity(doc, token, expected_label):

    # Method 1: Direct entity match.
    for entity in doc.ents:

        if (
            entity.start <= token.i < entity.end
            and entity.label_ == expected_label
        ):
            return entity

    # Method 2: Resolve entities within the dependency subtree.
    subtree_indices = {
        child.i for child in token.subtree
    }

    candidates = []

    for entity in doc.ents:

        if entity.label_ != expected_label:
            continue

        entity_indices = set(
            range(entity.start, entity.end)
        )

        if entity_indices.issubset(subtree_indices):
            candidates.append(entity)

    # Conservative fallback: accept only an unambiguous match.
    if len(candidates) == 1:
        return candidates[0]

    return None


def is_uncertain_or_negated(verb):

    for child in verb.children:

        # Negation
        if child.dep_ == "neg":
            return True

        # Modal verbs
        if child.lower_ in UNCERTAIN_MODALS:
            return True

    return False


def extract_dependency_relationships(
    document_id,
    document_text
):

    doc = nlp(document_text)

    relationships = []
    seen = set()

    for sentence in doc.sents:

        for verb in sentence:

            lemma = verb.lemma_.lower()

            if verb.pos_ != "VERB":
                continue

            if lemma not in VERB_MAPPING:
                continue

            if is_uncertain_or_negated(verb):
                continue

            # Conservative baseline:
            # only independent root predicates.
            if verb.dep_ != "ROOT":
                continue

            predicate = VERB_MAPPING[lemma]

            subjects = []
            objects = []

            # Active voice
            for child in verb.children:

                if child.dep_ == "nsubj":
                    subjects.append(child)

                elif child.dep_ in ("dobj", "obj"):
                    objects.append(child)

            # Passive voice
            passive_subjects = [
                child
                for child in verb.children
                if child.dep_ == "nsubjpass"
            ]

            if passive_subjects:

                objects = passive_subjects
                subjects = []

                for child in verb.children:

                    if child.dep_ == "agent":

                        for agent in child.children:

                            if agent.dep_ == "pobj":
                                subjects.append(agent)

            # Resolve grammatical tokens to full entities
            for subject_token in subjects:

                subject = find_entity(
                    doc,
                    subject_token,
                    "ORG"
                )

                if subject is None:
                    continue

                for object_token in objects:

                    obj = find_entity(
                        doc,
                        object_token,
                        "DRUG"
                    )

                    if obj is None:
                        continue

                    subject_normalized = normalize_text(
                        subject.text
                    )

                    object_normalized = normalize_text(
                        obj.text
                    )

                    key = (
                        subject_normalized,
                        predicate,
                        object_normalized,
                    )

                    if key in seen:
                        continue

                    seen.add(key)

                    evidence_start = sentence.start_char
                    evidence_end = sentence.end_char

                    evidence_text = document_text[
                        evidence_start:evidence_end
                    ]

                    relationships.append({

                        "document_id": document_id,

                        "subject_text": subject.text,
                        "subject_type": "ORG",
                        "subject_normalized":
                            subject_normalized,

                        "predicate": predicate,

                        "object_text": obj.text,
                        "object_type": "DRUG",
                        "object_normalized":
                            object_normalized,

                        "evidence_text": evidence_text,
                        "evidence_start": evidence_start,
                        "evidence_end": evidence_end,
                        "evidence_field": None,

                        "extraction_method": "dependency",

                    })

    return relationships


if __name__ == "__main__":

    sentences = [

        "Pfizer manufactures Lipitor.",

        "Qualgen recalled Testosterone.",

        "Hospira distributes Sodium Acetate Injection.",

        "Breckenridge Pharmaceutical recalled Propranolol Hydrochloride.",

        "Lipitor is manufactured by Pfizer.",

        "Pfizer does not manufacture Testosterone.",

        "Hospira may distribute Sodium Acetate Injection.",

        "Testosterone was recalled by Qualgen.",

        "Qualgen may recall Testosterone.",

        "Qualgen did not recall Testosterone.",

    ]

    print("DEPENDENCY RELATIONSHIP EXTRACTION")
    print("=" * 70)

    total = 0

    for i, sentence in enumerate(sentences, start=1):

        relationships = extract_dependency_relationships(
            f"test-{i}",
            sentence
        )

        print("\nSentence:", sentence)

        if not relationships:

            print("No relationship extracted.")

        for relationship in relationships:

            print(
                relationship["subject_text"],
                f"--[{relationship['predicate']}]-->",
                relationship["object_text"]
            )

            total += 1

    print("\nSentences tested:", len(sentences))
    print("Total relationships:", total)
