# healing/locator_healer.py

"""
Locator Healer — orchestrates the self-healing process.

When a selector fails, this module:
1. Parses the original selector to understand intent
2. Scans the page DOM for all candidate elements
3. Scores each candidate using the similarity engine
4. Returns the best alternative selector if confidence
   exceeds the threshold
"""

from healing.dom_parser import get_all_elements, parse_selector
from healing.similarity_engine import rank_candidates


# Minimum confidence to accept a healed selector
DEFAULT_THRESHOLD = 0.6


def heal_selector(page, original_selector, threshold=None):
    """
    Attempt to find an alternative selector for a broken one.

    Args:
        page: Playwright page object
        original_selector: the CSS/Playwright selector that failed
        threshold: minimum confidence score (0.0–1.0)

    Returns:
        dict with:
          - healed: bool
          - new_selector: str | None
          - confidence: float
          - strategy: str (description of how it was found)
          - original: str
        or None if no suitable alternative is found
    """
    if threshold is None:
        threshold = DEFAULT_THRESHOLD

    # Step 1: Understand what the test was looking for
    wanted = parse_selector(original_selector)

    print(
        f"    [HEALER] Analyzing failed selector: "
        f"{original_selector}"
    )
    print(
        f"    [HEALER] Parsed intent: "
        f"tag={wanted.get('tag')}, "
        f"id={wanted.get('id')}, "
        f"classes={wanted.get('classes')}, "
        f"attrs={wanted.get('attributes')}, "
        f"text={wanted.get('text')}"
    )

    # Step 2: Get all candidate elements from the page
    candidates = get_all_elements(page)
    print(
        f"    [HEALER] Found {len(candidates)} candidate "
        f"elements on page"
    )

    # Step 3: Score and rank candidates
    ranked = rank_candidates(wanted, candidates, min_score=0.3)

    if not ranked:
        print("    [HEALER] No candidates above minimum score")
        return {
            "healed": False,
            "new_selector": None,
            "confidence": 0.0,
            "strategy": "none",
            "original": original_selector,
        }

    # Log top candidates for debugging
    print("    [HEALER] Top candidates:")
    for score, cand in ranked[:5]:
        print(
            f"      {score:.2f}  "
            f"{cand['css_selector']}  "
            f"text=\"{cand['text'][:50]}\""
        )

    best_score, best_candidate = ranked[0]

    if best_score < threshold:
        print(
            f"    [HEALER] Best score {best_score:.2f} is below "
            f"threshold {threshold:.2f}"
        )
        return {
            "healed": False,
            "new_selector": None,
            "confidence": best_score,
            "strategy": "below_threshold",
            "original": original_selector,
        }

    # Step 4: Determine the best selector to use
    new_selector = _build_selector(best_candidate)

    # Verify the selector actually works
    try:
        locator = page.locator(new_selector)
        count = locator.count()
        if count == 0:
            # Fallback to XPath
            new_selector = best_candidate["xpath"]
            locator = page.locator(new_selector)
            count = locator.count()
        if count == 0:
            print(
                "    [HEALER] Generated selector doesn't "
                "match any element"
            )
            return {
                "healed": False,
                "new_selector": None,
                "confidence": best_score,
                "strategy": "selector_invalid",
                "original": original_selector,
            }
    except Exception:
        pass

    strategy = _describe_strategy(wanted, best_candidate)
    print(
        f"    [HEALER] HEALED! "
        f"{original_selector} -> {new_selector}  "
        f"(confidence: {best_score:.2f}, "
        f"strategy: {strategy})"
    )

    return {
        "healed": True,
        "new_selector": new_selector,
        "confidence": best_score,
        "strategy": strategy,
        "original": original_selector,
    }


def _build_selector(candidate):
    """
    Build the most reliable selector for a candidate element.
    Prefers ID > unique attributes > CSS selector > XPath.
    """
    # Prefer ID-based selector
    if candidate.get("id"):
        return f"#{candidate['id']}"

    # Prefer data-testid
    attrs = candidate.get("attributes", {})
    if attrs.get("data-testid"):
        return (
            f"[data-testid=\"{attrs['data-testid']}\"]"
        )

    # Prefer aria-label
    if attrs.get("aria-label"):
        tag = candidate.get("tag", "*")
        return (
            f"{tag}[aria-label=\"{attrs['aria-label']}\"]"
        )

    # Prefer name attribute for form elements
    if attrs.get("name"):
        tag = candidate.get("tag", "*")
        return f"{tag}[name=\"{attrs['name']}\"]"

    # Prefer for attribute on labels
    if attrs.get("for"):
        return f"label[for=\"{attrs['for']}\"]"

    # Use the generated CSS selector
    css = candidate.get("css_selector", "")
    if css and css != candidate.get("tag", ""):
        return css

    # Last resort: XPath
    return candidate.get("xpath", "")


def _describe_strategy(wanted, candidate):
    """Describe how the element was found for the report."""
    parts = []

    if wanted.get("id") and candidate.get("id"):
        if wanted["id"] != candidate["id"]:
            parts.append(
                f"id changed: {wanted['id']} -> "
                f"{candidate['id']}"
            )
        else:
            parts.append("id match")

    if wanted.get("tag") and candidate.get("tag"):
        if wanted["tag"] == candidate["tag"]:
            parts.append("same tag")
        else:
            parts.append(
                f"tag changed: {wanted['tag']} -> "
                f"{candidate['tag']}"
            )

    if wanted.get("attributes"):
        for attr, val in wanted["attributes"].items():
            cand_val = candidate.get(
                "attributes", {}
            ).get(attr)
            if cand_val and cand_val != val:
                parts.append(
                    f"attr '{attr}' changed: "
                    f"{val} -> {cand_val}"
                )

    if not parts:
        parts.append("similarity match")

    return "; ".join(parts)
