from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path


class LiteGrievancePredictor:
    """
    Zero-dependency pure-Python TF-IDF + Logistic Regression predictor.
    Loads the exported JSON parameters from scikit-learn training so inference
    runs identically in lightweight serverless environments (e.g. Vercel)
    without needing numpy, scipy, pandas, or scikit-learn.
    """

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

    HAZARD_WORDS = ["fire"]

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

    _TOKEN_RE = re.compile(r"(?u)\b\w\w+\b")

    def __init__(self, model_json_path: str | Path):
        with open(model_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.model_version: str = data.get("model_version", "1.0.0")
        self.classes: list[str] = data["classes"]
        self.vocabulary: dict[str, int] = data["vocabulary"]
        self.idf: list[float] = data["idf"]
        self.coef: list[list[float]] = data["coef"]
        self.intercept: list[float] = data["intercept"]
        self.stop_words: set[str] = set(data.get("stop_words", []))

    @staticmethod
    def _strip_accents(text: str) -> str:
        nfkd = unicodedata.normalize("NFKD", text)
        return "".join(ch for ch in nfkd if not unicodedata.combining(ch))

    def _tokenize(self, text: str) -> list[str]:
        normalized = self._strip_accents(text.lower())
        tokens = [t for t in self._TOKEN_RE.findall(normalized) if t not in self.stop_words]
        ngrams = list(tokens)
        for i in range(len(tokens) - 1):
            ngrams.append(f"{tokens[i]} {tokens[i + 1]}")
        return ngrams

    def _tfidf_vector(self, text: str) -> dict[int, float]:
        counts = Counter(self._tokenize(text))
        weights: dict[int, float] = {}
        norm_sq = 0.0

        for term, tf in counts.items():
            idx = self.vocabulary.get(term)
            if idx is None:
                continue
            # sublinear_tf=True -> 1 + log(tf)
            tf_val = 1.0 + math.log(tf)
            val = tf_val * self.idf[idx]
            weights[idx] = val
            norm_sq += val * val

        if norm_sq > 0.0:
            inv_norm = 1.0 / math.sqrt(norm_sq)
            for idx in weights:
                weights[idx] *= inv_norm

        return weights

    def _predict_proba(self, text: str) -> list[float]:
        vec = self._tfidf_vector(text)
        logits: list[float] = []
        for cls_idx in range(len(self.classes)):
            row = self.coef[cls_idx]
            score = self.intercept[cls_idx]
            for feat_idx, val in vec.items():
                score += val * row[feat_idx]
            logits.append(score)

        max_logit = max(logits)
        exps = [math.exp(x - max_logit) for x in logits]
        total = sum(exps)
        return [e / total for e in exps]

    def _check_hazard(self, text: str) -> bool:
        text_lower = text.lower()
        for phrase in self.HAZARD_PHRASES:
            if phrase in text_lower:
                return True
        for word in self.HAZARD_WORDS:
            if re.search(r"\b" + re.escape(word) + r"\b", text_lower):
                return True
        return False

    def _determine_priority(self, text: str, is_hazard: bool) -> str:
        if is_hazard:
            return "critical"
        text_lower = text.lower()
        for kw in self.HIGH_PRIORITY_KEYWORDS:
            if kw in text_lower:
                return "high"
        for kw in self.MEDIUM_PRIORITY_KEYWORDS:
            if kw in text_lower:
                return "medium"
        return "low"

    def predict(self, text: str) -> dict:
        if not text or not text.strip():
            return {
                "suggested_category": "other",
                "confidence": 0.0,
                "model_version": self.model_version,
                "manual_review_required": True,
                "suggested_priority": "medium",
            }

        clean_text = text.strip()
        probs = self._predict_proba(clean_text)
        top_idx = max(range(len(probs)), key=lambda i: probs[i])
        confidence = float(probs[top_idx])
        suggested_category = self.classes[top_idx]

        is_hazard = self._check_hazard(clean_text)
        suggested_priority = self._determine_priority(clean_text, is_hazard)
        manual_review_required = confidence < 0.60 or is_hazard

        return {
            "suggested_category": suggested_category,
            "confidence": round(confidence, 4),
            "model_version": self.model_version,
            "manual_review_required": manual_review_required,
            "suggested_priority": suggested_priority,
        }

    @classmethod
    def load_default(cls) -> "LiteGrievancePredictor":
        app_dir = Path(__file__).resolve().parents[1]
        bundled_path = app_dir / "ai_assets" / "category_model_lite.json"
        if bundled_path.exists():
            return cls(bundled_path)

        repo_lite_path = app_dir.parent.parent / "ai" / "artifacts" / "category_model_lite.json"
        if repo_lite_path.exists():
            return cls(repo_lite_path)

        raise FileNotFoundError("Lite AI model artifact category_model_lite.json not found.")
