"""
JanSetu AI - Grievance Prediction & Classification Module

Provides the GrievancePredictor class for real-time inference on civic complaint
text. Combines ML-based category prediction with rule-based priority assignment
and hazard detection.
"""

import json
import re
from pathlib import Path
from typing import Optional

import joblib


class GrievancePredictor:
    """
    Predicts grievance category, confidence, and priority from free-text
    civic complaint descriptions.

    Uses a trained TF-IDF + Logistic Regression sklearn pipeline for category
    classification, combined with a rule-based priority engine that detects
    hazardous keywords and assigns appropriate priority levels.
    """

    # Hazard phrases that ALWAYS flag critical priority + manual review
    HAZARD_PHRASES = [
        "exposed live wire",
        "gas leak",
        "building collapse",
        "structural damage",
        "chemical spill",
        "electrocution",
        "explosion",
        "flood emergency",
        "bridge collapse",
        "sinkhole",
        "toxic",
        "electrical fire",
    ]

    # Additional single-word hazard triggers (matched as whole words)
    HAZARD_WORDS = [
        "fire",
    ]

    # Keywords indicating high priority (but not necessarily critical)
    HIGH_PRIORITY_KEYWORDS = [
        "accident",
        "injury",
        "emergency",
        "danger",
        "unsafe",
        "dangerous",
        "casualties",
        "death",
        "fatal",
        "critical",
        "urgent",
        "life-threatening",
        "life threatening",
        "collapsed",
        "collapsing",
    ]

    # Keywords indicating medium priority
    MEDIUM_PRIORITY_KEYWORDS = [
        "broken",
        "damaged",
        "not working",
        "no supply",
        "no water",
        "power cut",
        "outage",
        "not collected",
        "uncollected",
        "overflow",
        "overflowing",
        "clogged",
        "blocked",
        "leaking",
        "flooded",
        "flooding",
        "stagnant",
        "contaminated",
        "irregular",
        "disrupted",
        "malfunctioning",
        "faulty",
        "defective",
        "cracked",
        "rusted",
        "corroded",
        "not functioning",
        "non-functional",
        "out of order",
        "infestation",
        "menacing",
        "open manhole",
    ]

    def __init__(self, model_path: str, metadata_path: str):
        """
        Initialize the predictor by loading the trained model and metadata.

        Args:
            model_path: Absolute or relative path to the .joblib model file.
            metadata_path: Absolute or relative path to the model_metadata.json file.
        """
        model_path = Path(model_path)
        metadata_path = Path(metadata_path)

        if not model_path.exists():
            raise FileNotFoundError(
                f"Model file not found: {model_path}. "
                "Run ai/training/train.py first to generate the model."
            )
        if not metadata_path.exists():
            raise FileNotFoundError(
                f"Metadata file not found: {metadata_path}. "
                "Run ai/training/train.py first to generate model metadata."
            )

        self.model = joblib.load(model_path)
        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        self.model_version = self.metadata.get("model_version", "unknown")
        self.classes = self.metadata.get("classes", [])

    def predict(self, text: str) -> dict:
        """
        Predict the category, confidence, and priority for a grievance text.

        Args:
            text: The raw complaint/grievance text from a citizen.

        Returns:
            dict with keys:
                - suggested_category (str): Predicted category name.
                - confidence (float): Probability score 0.0 - 1.0.
                - model_version (str): Version of the model used.
                - manual_review_required (bool): True if confidence < 0.60
                  or hazard detected.
                - suggested_priority (str): "low" | "medium" | "high" | "critical".
        """
        if not text or not text.strip():
            return {
                "suggested_category": "unknown",
                "confidence": 0.0,
                "model_version": self.model_version,
                "manual_review_required": True,
                "suggested_priority": "medium",
            }

        clean_text = text.strip()

        # --- ML Prediction ---
        probabilities = self.model.predict_proba([clean_text])[0]
        top_index = probabilities.argmax()
        confidence = float(probabilities[top_index])
        suggested_category = self.model.classes_[top_index]

        # --- Rule-based Priority Engine ---
        is_hazard = self._check_hazard(clean_text)
        suggested_priority = self._determine_priority(clean_text, is_hazard)

        # --- Manual Review Logic ---
        manual_review_required = confidence < 0.60 or is_hazard

        return {
            "suggested_category": suggested_category,
            "confidence": round(confidence, 4),
            "model_version": self.model_version,
            "manual_review_required": manual_review_required,
            "suggested_priority": suggested_priority,
        }

    def _check_hazard(self, text: str) -> bool:
        """
        Check if the text contains any hazard indicators that warrant
        critical priority and mandatory manual review.

        Args:
            text: Lowercased complaint text.

        Returns:
            True if hazard detected, False otherwise.
        """
        text_lower = text.lower()

        # Check multi-word hazard phrases
        for phrase in self.HAZARD_PHRASES:
            if phrase in text_lower:
                return True

        # Check single hazard words (whole-word match to avoid false positives)
        for word in self.HAZARD_WORDS:
            pattern = r"\b" + re.escape(word) + r"\b"
            if re.search(pattern, text_lower):
                return True

        return False

    def _determine_priority(self, text: str, is_hazard: bool) -> str:
        """
        Determine the priority level based on keyword analysis and hazard status.

        Priority hierarchy:
            1. Hazard detected → critical (overrides everything)
            2. High-priority keywords → high
            3. Medium-priority keywords → medium
            4. Default → low

        Args:
            text: The complaint text.
            is_hazard: Whether a hazard was detected.

        Returns:
            Priority string: "low", "medium", "high", or "critical".
        """
        if is_hazard:
            return "critical"

        text_lower = text.lower()

        # Check high priority keywords
        for keyword in self.HIGH_PRIORITY_KEYWORDS:
            if keyword in text_lower:
                return "high"

        # Check medium priority keywords
        for keyword in self.MEDIUM_PRIORITY_KEYWORDS:
            if keyword in text_lower:
                return "medium"

        return "low"

    @classmethod
    def load_default(cls) -> "GrievancePredictor":
        """
        Load the predictor using the default artifact paths.

        The default paths resolve relative to this file's location:
            ai/artifacts/category_model.joblib
            ai/artifacts/model_metadata.json

        Returns:
            A fully initialized GrievancePredictor instance.

        Raises:
            FileNotFoundError: If model artifacts have not been generated yet.
        """
        artifacts_dir = Path(__file__).resolve().parent.parent / "artifacts"
        model_path = artifacts_dir / "category_model.joblib"
        metadata_path = artifacts_dir / "model_metadata.json"
        return cls(str(model_path), str(metadata_path))


def demo():
    """Run a quick demo of the predictor on sample complaints."""
    predictor = GrievancePredictor.load_default()

    test_cases = [
        "Large pothole on MG Road near bus stop causing accidents",
        "No water supply in Sector 15 for 3 days",
        "Street light not working on Ring Road",
        "Garbage not collected for a week in Colony Block B",
        "Exposed live wire hanging near school playground",
        "Gas leak reported near residential complex",
        "Stray dogs menacing children near park",
        "Open manhole on highway without warning signs",
        "Sewage overflow in residential area",
        "Broken water pipeline flooding street",
    ]

    print("=" * 70)
    print("JanSetu AI - Grievance Predictor Demo")
    print("=" * 70)

    for text in test_cases:
        result = predictor.predict(text)
        review_flag = " ⚠ REVIEW" if result["manual_review_required"] else ""
        print(f"\n📝 \"{text}\"")
        print(f"   Category:  {result['suggested_category']}")
        print(f"   Priority:  {result['suggested_priority']}")
        print(f"   Confidence: {result['confidence']:.2%}{review_flag}")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    demo()
