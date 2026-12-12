
import sqlite3
import time

from sklearn.feature_extraction.text import TfidfVectorizer


DB_PATH = "data/processed/supplytrace.db"
THRESHOLD = 0.95
BATCH_SIZE = 256


def detect_near_duplicates():

    start = time.perf_counter()

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS near_duplicates (
                document_id_1 TEXT NOT NULL,
                document_id_2 TEXT NOT NULL,
                similarity REAL NOT NULL,
                source_type TEXT NOT NULL,
                detected_at TEXT DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (document_id_1, document_id_2),

                FOREIGN KEY (document_id_1)
                    REFERENCES documents(document_id),

                FOREIGN KEY (document_id_2)
                    REFERENCES documents(document_id)
            )
        """)

        source_types = conn.execute("""
            SELECT DISTINCT source_type
            FROM documents
            WHERE duplicate_of IS NULL
        """).fetchall()

        conn.execute("DELETE FROM near_duplicates")

        total_pairs = 0

        for (source_type,) in source_types:

            rows = conn.execute("""
                SELECT document_id, text
                FROM documents
                WHERE source_type = ?
                AND duplicate_of IS NULL
                AND text IS NOT NULL
                AND TRIM(text) != ''
                ORDER BY document_id
            """, (source_type,)).fetchall()

            print("\nSource type:", source_type)
            print("Documents:", len(rows))

            if len(rows) < 2:
                print("Skipped: insufficient documents")
                continue

            ids = [row[0] for row in rows]
            texts = [row[1] for row in rows]

            vectorizer = TfidfVectorizer(
            lowercase=True,
            token_pattern=r"(?u)\b\w+(?:[.-]\w+)*\b",
            ngram_range=(1, 2),
            sublinear_tf=True,
            norm="l2"
           )
            matrix = vectorizer.fit_transform(texts)

            source_pairs = 0

            for offset in range(0, len(rows), BATCH_SIZE):

                batch = matrix[offset:offset + BATCH_SIZE]

                similarities = (batch @ matrix.T).tocsr()

                similarities.data[
                    similarities.data < THRESHOLD
                ] = 0

                similarities.eliminate_zeros()

                matches = similarities.tocoo()

                pairs = []

                for i, j, score in zip(
                    matches.row,
                    matches.col,
                    matches.data
                ):

                    first = offset + int(i)
                    second = int(j)

                    # Ignore self-matches and repeated pairs.
                    if first >= second:
                        continue

                    pairs.append((
                        ids[first],
                        ids[second],
                        min(float(score), 1.0),
                        source_type
                    ))

                conn.executemany("""
                    INSERT INTO near_duplicates (
                        document_id_1,
                        document_id_2,
                        similarity,
                        source_type
                    )
                    VALUES (?, ?, ?, ?)
                """, pairs)

                source_pairs += len(pairs)

            total_pairs += source_pairs

            print("Candidate pairs:", source_pairs)

        conn.commit()

        print("\nTOP 5 NEAR-DUPLICATE CANDIDATES")
        print("=" * 60)

        examples = conn.execute("""
            SELECT
                n.similarity,
                d1.title,
                d2.title
            FROM near_duplicates n
            JOIN documents d1
                ON n.document_id_1 = d1.document_id
            JOIN documents d2
                ON n.document_id_2 = d2.document_id
            ORDER BY n.similarity DESC
            LIMIT 5
        """).fetchall()

        for score, title1, title2 in examples:

            print(f"\nSimilarity: {score:.4f}")
            print("Document 1:", title1[:180])
            print("Document 2:", title2[:180])

    elapsed = time.perf_counter() - start

    print("\nSUMMARY")
    print("=" * 60)
    print("Similarity threshold:", THRESHOLD)
    print("Total candidate pairs:", total_pairs)
    print(f"Processing time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    detect_near_duplicates()
