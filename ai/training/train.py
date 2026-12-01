"""
JanSetu AI - Grievance Category Classification Training Script

Trains a TF-IDF + Logistic Regression pipeline on synthetic civic complaint data
to classify grievances into categories: roads_transport, water_supply, electricity,
sanitation, public_safety.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


def main():
    # Resolve paths relative to this script
    script_dir = Path(__file__).resolve().parent
    ai_dir = script_dir.parent
    dataset_path = ai_dir / "datasets" / "synthetic_complaints.csv"
    artifacts_dir = ai_dir / "artifacts"

    # Ensure artifacts directory exists
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    model_output_path = artifacts_dir / "category_model.joblib"
    metadata_output_path = artifacts_dir / "model_metadata.json"

    # ------------------------------------------------------------------
    # 1. Load dataset
    # ------------------------------------------------------------------
    print("=" * 60)
    print("JanSetu AI - Grievance Category Model Training")
    print("=" * 60)

    if not dataset_path.exists():
        print(f"ERROR: Dataset not found at {dataset_path}")
        sys.exit(1)

    df = pd.read_csv(dataset_path)
    print(f"\nDataset loaded: {len(df)} samples")
    print(f"Columns: {list(df.columns)}")
    print(f"\nCategory distribution:")
    print(df["category"].value_counts().to_string())
    print(f"\nPriority distribution:")
    print(df["priority"].value_counts().to_string())

    # Validate required columns
    required_cols = {"text", "category", "priority"}
    if not required_cols.issubset(set(df.columns)):
        missing = required_cols - set(df.columns)
        print(f"ERROR: Missing columns: {missing}")
        sys.exit(1)

    # Drop any rows with missing text or category
    df = df.dropna(subset=["text", "category"])
    print(f"\nAfter dropping NaN: {len(df)} samples")

    # ------------------------------------------------------------------
    # 2. Train/test split (80/20, stratified)
    # ------------------------------------------------------------------
    X = df["text"].astype(str).tolist()
    y = df["category"].astype(str).tolist()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"\nTrain set: {len(X_train)} samples")
    print(f"Test set:  {len(X_test)} samples")

    # ------------------------------------------------------------------
    # 3. Build sklearn pipeline
    # ------------------------------------------------------------------
    pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    max_features=5000,
                    ngram_range=(1, 2),
                    stop_words="english",
                    strip_accents="unicode",
                    lowercase=True,
                    sublinear_tf=True,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    solver="lbfgs",
                    random_state=42,
                    C=5.0,
                ),
            ),
        ]
    )

    # ------------------------------------------------------------------
    # 4. Train
    # ------------------------------------------------------------------
    print("\nTraining model...")
    pipeline.fit(X_train, y_train)
    print("Training complete.")

    # ------------------------------------------------------------------
    # 5. Evaluate
    # ------------------------------------------------------------------
    y_pred = pipeline.predict(X_test)
    report_str = classification_report(y_test, y_pred)
    report_dict = classification_report(y_test, y_pred, output_dict=True)

    print("\n" + "=" * 60)
    print("Classification Report (Test Set)")
    print("=" * 60)
    print(report_str)

    # Extract per-class F1 scores
    classes = sorted(list(pipeline.classes_))
    per_class_f1 = {}
    for cls in classes:
        if cls in report_dict:
            per_class_f1[cls] = round(report_dict[cls]["f1-score"], 4)
        else:
            per_class_f1[cls] = 0.0

    overall_accuracy = round(report_dict["accuracy"], 4)
    macro_f1 = round(report_dict["macro avg"]["f1-score"], 4)
    weighted_f1 = round(report_dict["weighted avg"]["f1-score"], 4)

    print(f"Overall Accuracy: {overall_accuracy}")
    print(f"Macro F1:         {macro_f1}")
    print(f"Weighted F1:      {weighted_f1}")

    # ------------------------------------------------------------------
    # 6. Save model
    # ------------------------------------------------------------------
    joblib.dump(pipeline, model_output_path)
    print(f"\nModel saved to: {model_output_path}")

    # Export lightweight pure-Python JSON artifact for serverless deployment (Vercel)
    vectorizer = pipeline.named_steps["tfidf"]
    classifier = pipeline.named_steps["classifier"]
    lite_artifact = {
        "model_version": "1.0.0",
        "classes": [str(c) for c in classifier.classes_],
        "vocabulary": {str(k): int(v) for k, v in vectorizer.vocabulary_.items()},
        "idf": [float(x) for x in vectorizer.idf_],
        "coef": [[float(w) for w in row] for row in classifier.coef_],
        "intercept": [float(b) for b in classifier.intercept_],
        "stop_words": sorted(list(vectorizer.get_stop_words() or [])),
        "ngram_range": list(vectorizer.ngram_range),
    }

    lite_path = artifacts_dir / "category_model_lite.json"
    with open(lite_path, "w", encoding="utf-8") as f:
        json.dump(lite_artifact, f, ensure_ascii=False)
    print(f"Lite JSON model saved to: {lite_path}")

    backend_ai_assets = ai_dir.parent / "backend" / "app" / "ai_assets"
    backend_ai_assets.mkdir(parents=True, exist_ok=True)
    backend_lite_path = backend_ai_assets / "category_model_lite.json"
    with open(backend_lite_path, "w", encoding="utf-8") as f:
        json.dump(lite_artifact, f, ensure_ascii=False)
    print(f"Backend bundled lite model saved to: {backend_lite_path}")

    # ------------------------------------------------------------------
    # 7. Save metadata
    # ------------------------------------------------------------------
    trained_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "model_version": "1.0.0",
        "trained_at": trained_at,
        "classes": classes,
        "metrics": {
            "per_class_f1": per_class_f1,
            "overall_accuracy": overall_accuracy,
            "macro_f1": macro_f1,
            "weighted_f1": weighted_f1,
        },
        "dataset": {
            "path": str(dataset_path.name),
            "total_samples": len(df),
            "train_samples": len(X_train),
            "test_samples": len(X_test),
        },
        "pipeline": {
            "vectorizer": "TfidfVectorizer(max_features=5000, ngram_range=(1,2))",
            "classifier": "LogisticRegression(max_iter=1000, class_weight='balanced')",
        },
    }

    with open(metadata_output_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"Metadata saved to: {metadata_output_path}")

    print("\n" + "=" * 60)
    print("Training pipeline complete!")
    print("=" * 60)

    return pipeline, metadata


if __name__ == "__main__":
    main()
