
import joblib
import numpy as np

models = {
    "Original baseline": "models/document_classifier_baseline.joblib",
    "Cleaned baseline": "models/document_classifier_cleaned.joblib",
}

for name, path in models.items():
    pipeline = joblib.load(path)

    vectorizer = pipeline.named_steps["tfidf"]
    classifier = pipeline.named_steps["classifier"]

    features = np.array(vectorizer.get_feature_names_out())
    coefficients = classifier.coef_[0]
    classes = classifier.classes_

    negative_indices = np.argsort(coefficients)[:15]
    positive_indices = np.argsort(coefficients)[-15:][::-1]

    print("\n" + "=" * 65)
    print(name)
    print("Negative coefficients indicate:", classes[0])
    print("Positive coefficients indicate:", classes[1])

    print("\nTOP FEATURES FOR", classes[0])
    for index in negative_indices:
        print(f"  {features[index]:35s} {coefficients[index]:.4f}")

    print("\nTOP FEATURES FOR", classes[1])
    for index in positive_indices:
        print(f"  {features[index]:35s} {coefficients[index]:.4f}")
