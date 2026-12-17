import math
import re
from dataclasses import dataclass
from typing import Iterable

CATEGORIES_LIST = [
    "Water Supply",
    "Roads",
    "Electricity",
    "Sanitation",
    "Drainage",
    "Public Safety",
    "Streetlights",
    "Other",
]

CATEGORY_DEPARTMENT_MAP: dict[str, str] = {
    "Water Supply": "Municipal Water Works",
    "Roads": "Public Works & Highways",
    "Electricity": "Urban Electrical Grid",
    "Sanitation": "Solid Waste & Public Health",
    "Drainage": "Stormwater & Drainage Cell",
    "Public Safety": "Civic Enforcement & Safety",
    "Streetlights": "Smart Streetlighting Division",
    "Other": "General Municipal Cell",
}

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Water Supply": [
        "water", "tap", "pipeline", "pipe", "drinking", "contaminated", "muddy",
        "tanker", "borewell", "valve", "leakage", "pressure", "turbidity", "chlorine",
    ],
    "Roads": [
        "road", "pothole", "cave-in", "footpath", "traffic", "bus", "zebra",
        "bridge", "asphalt", "accident", "speed breaker", "culvert", "crater",
    ],
    "Electricity": [
        "electric", "electrical", "power", "wire", "cable", "sparking", "transformer",
        "outage", "blackout", "voltage", "11kv", "feeder", "shock", "electrocution",
    ],
    "Sanitation": [
        "garbage", "waste", "trash", "bin", "compactor", "dump", "sweeping",
        "stink", "sanitation", "stray", "dengue", "mosquito", "fogging", "hygiene",
    ],
    "Drainage": [
        "drain", "drainage", "sewage", "flood", "flooding", "manhole",
        "overflow", "overflowing", "waterlogging", "gutter", "stormwater", "clogged",
    ],
    "Public Safety": [
        "safety", "unsafe", "cctv", "harassment", "theft", "illegal",
        "encroachment", "patrol", "emergency", "crime", "stray dog", "dumping",
    ],
    "Streetlights": [
        "streetlight", "streetlights", "street light", "led pole", "dark stretch",
        "flickering", "lamp post", "darkness", "bulb", "lighting",
    ],
    "Other": [
        "park", "library", "certificate", "tax", "noise", "permit", "civic", "office",
    ],
}

CRITICAL_SAFETY_SIGNALS = [
    "electrocution", "sparking", "live cable", "live wire", "11kv",
    "contamination", "contaminated", "illness", "hospital", "dengue",
    "fire", "collapse", "gas leak", "school", "children", "accident",
    "accidents", "life-threatening", "emergency", "immediate",
]

HIGH_IMPACT_SIGNALS = [
    "overflowing", "sewage", "pothole", "cave-in", "broken manhole",
    "unsafe", "flood", "flooding", "blocked", "elderly", "dark stretch",
    "illegal", "mosquito", "foul-smelling", "muddy", "shortage",
]

NEGATIVE_LEXICON = {
    "severe": 0.25, "foul": 0.24, "muddy": 0.22, "sparking": 0.30,
    "risk": 0.22, "danger": 0.28, "dangerous": 0.28, "broken": 0.20,
    "overflowing": 0.24, "uncollected": 0.20, "stink": 0.22, "unsafe": 0.26,
    "illness": 0.32, "sick": 0.28, "accident": 0.30, "accidents": 0.30,
    "worst": 0.26, "horrible": 0.26, "ignored": 0.25, "failed": 0.22,
    "urgent": 0.22, "immediately": 0.22, "scared": 0.26, "frustrated": 0.24,
    "contaminated": 0.32, "blocked": 0.18, "shortage": 0.18, "dark": 0.16,
    "electrocution": 0.35, "dengue": 0.32, "flooded": 0.24, "cracked": 0.18,
}

POSITIVE_LEXICON = {
    "thank": 0.28, "thanks": 0.28, "appreciate": 0.30, "appreciation": 0.30,
    "good": 0.20, "clean": 0.22, "punctual": 0.24, "helpful": 0.24,
    "fixed": 0.22, "resolved": 0.24, "great": 0.24, "spotless": 0.26,
    "requesting": 0.08, "happy": 0.24,
}

DURATION_REGEX = re.compile(
    r"\b(for\s+\d+\s+(?:day|days|week|weeks|month|months|hour|hours)|since\s+(?:yesterday|morning|last\s+week|\d+\s+(?:day|days|week|weeks)))\b",
    re.IGNORECASE,
)

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "been",
    "near", "since", "are", "was", "were", "into", "onto", "over", "very", "here",
    "there", "they", "their", "our", "please", "need", "needed",
}


@dataclass
class ExistingGrievanceSnippet:
    id: str
    title: str
    description: str
    ward_name: str
    category_name: str
    location: str
    status: str


def normalize_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]{3,}", text.lower())
    return {w for w in words if w not in STOP_WORDS}


def compute_text_similarity(text_a: str, text_b: str) -> float:
    tokens_a = normalize_tokens(text_a)
    tokens_b = normalize_tokens(text_b)
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    jaccard = intersection / union if union else 0.0
    cosine = intersection / math.sqrt(len(tokens_a) * len(tokens_b))
    return round((0.45 * jaccard + 0.55 * cosine) * 100, 1)


def generate_action_recommendations(
    category: str, urgency: str, ward_name: str, matched_keywords: list[str]
) -> list[str]:
    recs: list[str] = []
    short_ward = ward_name.split("—")[0].strip() if "—" in ward_name else ward_name

    if urgency == "Critical":
        recs.append(f"Dispatch rapid-response field unit to {short_ward} within 2-4 hours and notify Ward Nodal Officer.")
    elif urgency == "High":
        recs.append(f"Schedule field inspection in {short_ward} within 12 hours and update citizen status tracker.")

    if category == "Water Supply":
        recs.append("Collect water quality sample for turbidity/chlorine check and arrange interim tanker supply if contamination is confirmed.")
    elif category == "Electricity":
        recs.append("Isolate feeder line immediately if sparking/exposed conductor is reported and deploy certified lineman crew.")
    elif category == "Drainage":
        recs.append("Deploy jetting/desilting crew to clear blocked culvert and inspect adjacent manholes for structural damage.")
    elif category == "Roads":
        recs.append("Place reflective safety barricades around hazard immediately and schedule cold-mix asphalt patching.")
    elif category == "Sanitation":
        recs.append("Dispatch compactor/collection vehicle for immediate clearance and schedule vector-control sanitization if waste > 48h.")
    elif category == "Streetlights":
        recs.append("Inspect feeder timer/relay box and replace faulty LED luminaires along pedestrian corridor.")
    elif category == "Public Safety":
        recs.append("Coordinate evening municipal enforcement patrol and verify CCTV/lighting operational coverage.")
    else:
        recs.append("Assign to General Municipal Cell for citizen callback and cross-department verification.")

    if "school" in matched_keywords or "children" in matched_keywords:
        recs.append("High-sensitivity school-zone protocol: prioritize perimeter cordoning before school commute hours.")

    return recs[:3]


def analyze_grievance_text(
    title: str,
    description: str,
    ward_name: str = "Ward 12 — Katpadi Junction",
    explicit_category: str | None = None,
    existing_items: Iterable[ExistingGrievanceSnippet] = (),
) -> dict:
    """
    Explainable local NLP baseline (`CivicPulse-NLP-Baseline-v1`).
    Combines lexicon matching, safety/duration signal extraction, 4-class sentiment scoring,
    additive priority factor attribution, action recommendations, and similarity duplicate checks.
    """
    combined = f"{title} {description}".strip()
    lower = combined.lower()

    # 1. Category classification
    category_scores: dict[str, int] = {}
    matched_by_cat: dict[str, list[str]] = {}
    for cat, kws in CATEGORY_KEYWORDS.items():
        hits: list[str] = []
        score = 0
        for kw in kws:
            if kw in lower:
                score += 2 if " " in kw else 1
                hits.append(kw)
        category_scores[cat] = score
        matched_by_cat[cat] = hits

    sorted_cats = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
    best_cat, best_score = sorted_cats[0]
    if best_score == 0:
        best_cat = "Other"

    if explicit_category and explicit_category != "Auto-Detect" and explicit_category in CATEGORIES_LIST:
        predicted_category = explicit_category
        category_confidence = 99
        cat_evidence = [f"User selected '{explicit_category}'"]
    else:
        predicted_category = best_cat
        category_confidence = min(97, max(68, 72 + best_score * 6))
        cat_evidence = matched_by_cat.get(predicted_category, []) or ["general civic pattern"]

    # 2. Sentiment analysis (Positive, Neutral, Negative, Distressed)
    neg_weight = 0.0
    pos_weight = 0.0
    neg_hits: list[str] = []
    pos_hits: list[str] = []

    for word, w in NEGATIVE_LEXICON.items():
        if word in lower:
            neg_weight += w
            neg_hits.append(word)
    for word, w in POSITIVE_LEXICON.items():
        if word in lower:
            pos_weight += w
            pos_hits.append(word)

    exclamations = min(3, combined.count("!"))
    raw_sentiment = pos_weight - neg_weight - (exclamations * 0.07)
    raw_sentiment = round(max(-0.98, min(0.95, raw_sentiment)), 2)

    if raw_sentiment <= -0.68:
        sentiment = "Distressed"
        emotion_tone = "Alarmed & Distressed"
    elif raw_sentiment <= -0.22:
        sentiment = "Negative"
        emotion_tone = "Frustrated & Concerned"
    elif raw_sentiment >= 0.25:
        sentiment = "Positive"
        emotion_tone = "Appreciative & Constructive"
    else:
        sentiment = "Neutral"
        emotion_tone = "Informational / Neutral"

    # 3. Urgency & Priority Score (0 - 100) with transparent factor attribution
    safety_hits = [s for s in CRITICAL_SAFETY_SIGNALS if s in lower]
    high_hits = [h for h in HIGH_IMPACT_SIGNALS if h in lower]
    duration_matches = DURATION_REGEX.findall(combined)

    base_score = 32
    safety_points = min(38, len(safety_hits) * 14)
    impact_points = min(18, len(high_hits) * 7)
    duration_points = 8 if duration_matches else 0
    sentiment_points = round(max(0.0, -raw_sentiment) * 18) if sentiment != "Positive" else -14

    priority_score = max(12, min(99, base_score + safety_points + impact_points + duration_points + sentiment_points))

    if priority_score >= 82 or len(safety_hits) >= 2:
        urgency = "Critical"
        sla_hours = 4
    elif priority_score >= 65:
        urgency = "High"
        sla_hours = 12
    elif priority_score >= 42:
        urgency = "Medium"
        sla_hours = 24
    else:
        urgency = "Low"
        sla_hours = 72

    explainability_signals = [
        {
            "factor": "Category Classification",
            "contribution": f"{predicted_category} ({category_confidence}% confidence)",
            "evidence": ", ".join(cat_evidence[:4]),
            "weight": best_score,
        },
        {
            "factor": "Safety & Health Risk",
            "contribution": f"+{safety_points} priority pts",
            "evidence": ", ".join(safety_hits[:4]) if safety_hits else "No immediate life-safety trigger",
            "weight": safety_points,
        },
        {
            "factor": "Civic Disruption & Duration",
            "contribution": f"+{impact_points + duration_points} priority pts",
            "evidence": ", ".join((high_hits + duration_matches)[:4]) if (high_hits or duration_matches) else "Standard service impact",
            "weight": impact_points + duration_points,
        },
        {
            "factor": "Sentiment Intensity",
            "contribution": f"{'+' if sentiment_points >= 0 else ''}{sentiment_points} priority pts ({sentiment})",
            "evidence": ", ".join((neg_hits or pos_hits)[:4]) if (neg_hits or pos_hits) else "Neutral phrasing",
            "weight": sentiment_points,
        },
    ]

    all_keywords = list(dict.fromkeys(cat_evidence + safety_hits + high_hits))[:6]
    if not all_keywords:
        all_keywords = list(normalize_tokens(combined))[:4] or ["civic", "municipal"]

    department = CATEGORY_DEPARTMENT_MAP.get(predicted_category, "General Municipal Cell")
    recommendations = generate_action_recommendations(
        predicted_category, urgency, ward_name, all_keywords
    )

    reasoning = (
        f"Classified as {predicted_category} ({category_confidence}% confidence) via signals [{', '.join(cat_evidence[:3])}]. "
        f"Sentiment evaluated as {sentiment} ({raw_sentiment:+.2f}). "
        f"Priority {priority_score}/100 ({urgency}) driven by base ({base_score}) + safety ({safety_points}) + disruption/duration ({impact_points + duration_points}) + sentiment ({sentiment_points:+d})."
    )

    # 4. Duplicate candidate detection (never auto-deletes or merges)
    duplicates: list[dict] = []
    for item in existing_items:
        if item.ward_name != ward_name and item.category_name != predicted_category:
            continue
        sim = compute_text_similarity(combined, f"{item.title} {item.description}")
        if item.ward_name == ward_name and item.category_name == predicted_category:
            sim = min(99.0, round(sim + 12.0, 1))
        if sim >= 34.0:
            duplicates.append(
                {
                    "grievance_id": item.id,
                    "title": item.title,
                    "ward": item.ward_name,
                    "category": item.category_name,
                    "status": item.status,
                    "similarity_pct": sim,
                }
            )
    duplicates.sort(key=lambda d: d["similarity_pct"], reverse=True)

    return {
        "predicted_category": predicted_category,
        "category_confidence": category_confidence,
        "sentiment": sentiment,
        "sentiment_score": raw_sentiment,
        "emotion_tone": emotion_tone,
        "urgency": urgency,
        "priority_score": priority_score,
        "keywords": all_keywords,
        "explainability_signals": explainability_signals,
        "action_recommendations": recommendations,
        "recommended_department": department,
        "estimated_sla_hours": sla_hours,
        "reasoning": reasoning,
        "potential_duplicates": duplicates[:4],
        "model_version": "CivicPulse-NLP-Baseline-v1 (Explainable Lexicon & Similarity Engine)",
    }
