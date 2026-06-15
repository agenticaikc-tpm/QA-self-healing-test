# healing/similarity_engine.py

"""
Similarity Engine — scores and ranks candidate elements
against the original selector's intent.

Uses a multi-signal approach:
  - ID similarity
  - Class overlap
  - Attribute matching
  - Text similarity
  - Tag match
"""

from difflib import SequenceMatcher


def similarity(a, b):
    """Compute string similarity between two strings (0.0–1.0)."""
    if not a or not b:
        return 0.0
    return SequenceMatcher(
        None,
        a.lower(),
        b.lower()
    ).ratio()


def rank_candidates(wanted, candidates, min_score=0.3):
    """
    Score each candidate element against the parsed selector
    intent and return them ranked by score (highest first).

    Args:
        wanted: dict from parse_selector() with keys:
                tag, id, classes, attributes, text
        candidates: list of candidate dicts from get_all_elements()
        min_score: discard candidates below this score

    Returns:
        list of (score, candidate) tuples, sorted descending
    """
    scored = []

    for candidate in candidates:
        score = _compute_score(wanted, candidate)
        if score >= min_score:
            scored.append((score, candidate))

    # Sort by score descending
    scored.sort(key=lambda x: x[0], reverse=True)

    return scored


def _compute_score(wanted, candidate):
    """
    Compute a similarity score between the wanted selector
    properties and a candidate element.

    Weights:
      - ID match:        40%
      - Attributes:      25%
      - Classes:         15%
      - Tag match:       10%
      - Text similarity: 10%
    """
    scores = []
    weights = []

    # --- ID similarity (weight: 40) ---
    if wanted.get("id"):
        id_score = 0.0
        if candidate.get("id"):
            id_score = similarity(
                wanted["id"], candidate["id"]
            )
        scores.append(id_score)
        weights.append(40)

    # --- Attribute matching (weight: 25) ---
    if wanted.get("attributes"):
        attr_scores = []
        for attr, val in wanted["attributes"].items():
            cand_attrs = candidate.get("attributes", {})
            if attr in cand_attrs:
                attr_scores.append(
                    similarity(val, cand_attrs[attr])
                )
            else:
                # Check if value appears in any attribute
                best = 0.0
                for cv in cand_attrs.values():
                    s = similarity(val, cv)
                    if s > best:
                        best = s
                attr_scores.append(best * 0.7)

        if attr_scores:
            avg_attr = sum(attr_scores) / len(attr_scores)
            scores.append(avg_attr)
            weights.append(25)

    # --- Class overlap (weight: 30) ---
    # Uses fuzzy matching so near-miss classes like
    # mt-3 vs mt-4 still score highly
    if wanted.get("classes"):
        cand_classes = candidate.get("classes", [])
        if cand_classes:
            # For each wanted class, find the best fuzzy
            # match among candidate classes
            class_scores = []
            for wc in wanted["classes"]:
                best = max(
                    similarity(wc, cc)
                    for cc in cand_classes
                )
                class_scores.append(best)
            class_score = (
                sum(class_scores) / len(class_scores)
            )
            scores.append(class_score)
        else:
            scores.append(0.0)
        weights.append(30)

    # --- Tag match (weight: 10) ---
    if wanted.get("tag"):
        tag_score = (
            1.0 if wanted["tag"] == candidate.get("tag")
            else 0.0
        )
        scores.append(tag_score)
        weights.append(10)

    # --- Text similarity (weight: 10) ---
    if wanted.get("text"):
        text_score = similarity(
            wanted["text"],
            candidate.get("text", "")
        )
        scores.append(text_score)
        weights.append(10)

    # Compute weighted average
    if not scores:
        # No specific signals — use a fuzzy fallback
        # Compare the original selector string with the
        # candidate's CSS selector
        return 0.0

    total_weight = sum(weights)
    weighted_sum = sum(
        s * w for s, w in zip(scores, weights)
    )

    return weighted_sum / total_weight