# healing/retry_engine.py

"""
Retry Engine — wraps Playwright actions with self-healing.

Provides `resilient_action()` as the main API for tests.
On failure, it invokes the Locator Healer to find an
alternative selector and retries the action.
"""

from healing.locator_healer import heal_selector
from services.healing_report import HealingReport


# Global report instance (shared across a test run)
_report = HealingReport()


def get_report():
    """Get the current healing report instance."""
    return _report


def reset_report():
    """Reset the healing report for a new test run."""
    global _report
    _report = HealingReport()
    return _report


def resilient_action(
    page, selector, action, value=None,
    timeout=5000, threshold=0.6,
):
    """
    Execute a Playwright action with self-healing fallback.

    Args:
        page: Playwright page object
        selector: CSS selector for the target element
        action: one of 'click', 'fill', 'check', 'select',
                'wait_for', 'inner_text', 'get_text'
        value: value for fill/select actions
        timeout: ms to wait before considering selector broken
        threshold: minimum confidence for healing

    Returns:
        The result of the action (e.g., text for inner_text)
        or None for void actions like click/fill.
    """
    # First, try the original selector
    try:
        result = _execute_action(
            page, selector, action, value, timeout
        )
        return result
    except Exception as original_error:
        print(
            f"\n  [HEAL] Selector failed: {selector}"
        )
        print(
            f"  [HEAL] Error: "
            f"{type(original_error).__name__}: "
            f"{str(original_error)[:100]}"
        )
        print(f"  [HEAL] Attempting self-healing...")

    # Selector failed — try to heal
    healing_result = heal_selector(
        page, selector, threshold=threshold
    )

    if not healing_result["healed"]:
        print(
            f"  [HEAL] Could not heal selector: "
            f"{selector}"
        )
        _report.add_event(
            original_selector=selector,
            action=action,
            healed=False,
            new_selector=None,
            confidence=healing_result["confidence"],
            strategy=healing_result["strategy"],
        )
        raise RuntimeError(
            f"Self-healing failed for selector "
            f"'{selector}'. Best confidence: "
            f"{healing_result['confidence']:.2f}"
        )

    new_selector = healing_result["new_selector"]
    confidence = healing_result["confidence"]
    strategy = healing_result["strategy"]

    # Log the healing event
    _report.add_event(
        original_selector=selector,
        action=action,
        healed=True,
        new_selector=new_selector,
        confidence=confidence,
        strategy=strategy,
    )

    # Retry with healed selector
    try:
        result = _execute_action(
            page, new_selector, action, value, timeout
        )
        print(
            f"  [HEAL] Action succeeded with healed "
            f"selector!\n"
        )
        return result
    except Exception as retry_error:
        print(
            f"  [HEAL] Healed selector also failed: "
            f"{retry_error}"
        )
        raise RuntimeError(
            f"Self-healing found '{new_selector}' "
            f"(confidence: {confidence:.2f}) but the "
            f"action still failed: {retry_error}"
        )


def _execute_action(
    page, selector, action, value=None, timeout=5000
):
    """Execute a single Playwright action."""
    locator = page.locator(selector)

    if action == "click":
        locator.click(timeout=timeout)
        return None

    elif action == "fill":
        locator.fill(value, timeout=timeout)
        return None

    elif action == "check":
        locator.check(timeout=timeout)
        return None

    elif action == "select":
        locator.select_option(value, timeout=timeout)
        return None

    elif action == "wait_for":
        locator.wait_for(
            state="visible", timeout=timeout
        )
        return None

    elif action == "inner_text":
        locator.wait_for(
            state="visible", timeout=timeout
        )
        return locator.inner_text()

    elif action == "get_text":
        locator.wait_for(
            state="visible", timeout=timeout
        )
        return locator.inner_text()

    else:
        raise ValueError(f"Unknown action: {action}")
