# tests/local_test.py

"""
Local test that runs against test_page.html.
Used to demonstrate self-healing by using BROKEN selectors
that don't match the page — the framework should heal them.
"""

import os
from healing.retry_engine import resilient_action, get_report


def execute_local_test(page):
    """
    Run tests against the local test page using
    DELIBERATELY BROKEN selectors to trigger healing.
    """

    # Navigate to local test page
    test_page_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__),
                     "..", "test_page.html")
    )
    page.goto(f"file:///{test_page_path}")
    results = []

    # ── 1. Text Box (BROKEN selectors) ─────────────────────
    print("\n[1/3] Text Box test (broken selectors)...")

    # These selectors are WRONG on purpose:
    #   #user_Name  instead of  #userName
    #   #user_Email instead of  #userEmail
    resilient_action(
        page, "#user_Name", "fill",
        value="Jane Doe",
    )
    resilient_action(
        page, "#user_Email", "fill",
        value="jane.doe@example.com",
    )
    resilient_action(
        page, "#currentAddress", "fill",
        value="123 Main Street",
    )
    resilient_action(
        page, "#permanentAddress", "fill",
        value="456 Oak Avenue",
    )
    resilient_action(page, "#submit", "click")

    output_text = resilient_action(
        page, "#output", "get_text"
    )
    name_ok = "Jane Doe" in output_text
    email_ok = "jane.doe@example.com" in output_text
    results.append(
        ("Text Box - Name displayed", name_ok)
    )
    results.append(
        ("Text Box - Email displayed", email_ok)
    )

    # ── 2. Check Box (BROKEN selector) ─────────────────────
    print("[2/3] Check Box test (broken selector)...")

    # Wrong selector: #home_Checkbox instead of #homeCheckbox
    resilient_action(
        page, "#home_Checkbox", "click",
    )

    result_text = resilient_action(
        page, "#checkbox-result", "get_text",
    )
    checkbox_ok = "Home" in result_text
    results.append(
        ("Check Box - Selection registered", checkbox_ok)
    )

    # ── 3. Radio Button (BROKEN selector) ──────────────────
    print("[3/3] Radio Button test (broken selector)...")

    # Wrong selector: #yes_Radio instead of #yesRadio
    resilient_action(
        page, "#yes_Radio", "click",
    )

    radio_text = resilient_action(
        page, "#radio-result", "get_text",
    )
    radio_ok = "Yes" in radio_text
    results.append(
        ("Radio Button - 'Yes' selected", radio_ok)
    )

    # ── Summary ────────────────────────────────────────────
    print("\n" + "=" * 50)
    print("Local Test Results (with broken selectors)")
    print("=" * 50)
    all_passed = True
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {status}  {name}")
        if not passed:
            all_passed = False
    print("=" * 50)
    print(
        "Overall: "
        + ("ALL PASSED" if all_passed else "SOME FAILED")
    )
    print("=" * 50 + "\n")

    return all_passed
