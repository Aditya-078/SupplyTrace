
import sqlite3
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


DB_PATH = Path("data/processed/supplytrace.db")
MODEL_PATH = Path("models/document_classifier_baseline.joblib")

# Load only the two classes with enough training examples.
connection = sqlite3.connect(DB_PATH)

rows = connection.execute("""
    SELECT text, source_type
    FROM documents
    WHERE source_type IN ('drug_recall', 'drug_shortage')
      AND text IS NOT NULL
      AND LENGTH(TRIM(text)) > 0
      AND duplicate_of IS NULL
""").fetchall()

connection.close()

texts = [row[0] for row in rows]
labels = [row[1] for row in rows]

print("Documents loaded:", len(texts))
print("Class distribution:")
for label in sorted(set(labels)):
    print(f"  {label}: {labels.count(label)}")

# Stratified splitting preserves class proportions.
X_train, X_test, y_train, y_test = train_test_split(
    texts,
    labels,
    test_size=0.20,
    random_state=42,
    stratify=labels,
)

# TF-IDF converts text into numerical features.
# Logistic Regression learns the class boundaries.
pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        max_features=20000,
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
    )),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42,
    )),
])

print("\nTraining classifier...")
pipeline.fit(X_train, y_train)

predictions = pipeline.predict(X_test)

print("\nCLASSIFICATION REPORT")
print(classification_report(
    y_test,
    predictions,
    digits=4,
    zero_division=0,
))

classes = pipeline.named_steps["classifier"].classes_
print("CONFUSION MATRIX")
print("Class order:", list(classes))
print(confusion_matrix(y_test, predictions, labels=classes))

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(pipeline, MODEL_PATH)

print("\nSaved model:", MODEL_PATH)
