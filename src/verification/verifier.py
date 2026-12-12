import re


def normalize(text):
    return " ".join(text.casefold().split())


def split_sentences(text):

    return [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+|\n+",
            text
        )
        if sentence.strip()
    ]


class ClaimVerifier:

    def __init__(self, nli_engine, threshold=0.80):

        self.nli = nli_engine
        self.threshold = threshold

    def verify(self, claim, evidence):

        result = {
            "claim": claim,
            "status": "insufficient_evidence",
            "checks": [],
            "supporting_sources": [],
            "contradicting_sources": []
        }

        if not claim.strip() or not evidence:
            return result

        for item in evidence:

            premise = item.get("text") or ""

            if not premise.strip():
                continue

            sentences = split_sentences(premise)

            # Preserve the full context as well.
            passages = list(dict.fromkeys(
                [premise] + sentences
            ))

            exact_match = any(
                normalize(sentence) == normalize(claim)
                for sentence in sentences
            )

            for passage in passages:

                if normalize(passage) == normalize(claim):

                    label = "entailment"
                    confidence = None
                    method = "exact_match"

                else:

                    prediction = self.nli.predict(
                        passage,
                        claim
                    )

                    label = prediction["label"]
                    confidence = prediction["confidence"]
                    method = "nli"

                check = {
                    "document_id": item.get("document_id"),
                    "source_url": item.get("source_url"),
                    "label": label,
                    "confidence": confidence,
                    "method": method,
                    "evidence": passage
                }

                result["checks"].append(check)

                accepted = (
                    method == "exact_match"
                    or (
                        confidence is not None
                        and confidence >= self.threshold
                    )
                )

                if not accepted:
                    continue

                if label == "entailment":

                    result["supporting_sources"].append(
                        check
                    )

                elif label == "contradiction":

                    result["contradicting_sources"].append(
                        check
                    )

        supported = bool(
            result["supporting_sources"]
        )

        contradicted = bool(
            result["contradicting_sources"]
        )

        if supported and contradicted:
            result["status"] = "conflicting_evidence"

        elif supported:
            result["status"] = "supported"

        elif contradicted:
            result["status"] = "contradicted"

        elif result["checks"]:
            result["status"] = "unverified"

        return result
