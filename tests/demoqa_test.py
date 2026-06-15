# tests/demoqa_test.py

"""
DemoQA automated test using Playwright with self-healing.
Exercises the Elements page on https://demoqa.com:
  - Text Box form fill & submit
  - Check Box toggle
  - Radio Button selection

All interactions use resilient_action() so that broken
selectors are automatically healed.
"""

from playwright.sync_api import Page

from agents.failure_analysis_agent import FailureAnalysisAgent
from healing.retry_engine import resilient_action

agent = FailureAnalysisAgent()


def execute_demoqa_test(page: Page):
    """Run a set of DemoQA UI tests with self-healing."""
    try:
        base_url = "https://demoqa.com"
        results = []

        # ── 1. Text Box ─────────────────────────────────────────
        print("\n[1/3] Text Box test ...")
        page.goto(f"{base_url}/text-box")

        resilient_action(page, "#userName", "fill",
                         value="Jane Doe")
        resilient_action(page, "#userEmail", "fill",
                         value="jane.doe@example.com")
        resilient_action(page, "#currentAddress", "fill",
                         value="123 Main Street")
        resilient_action(page, "#permanentAddress", "fill",
                     value="456 Oak Avenue")
        resilient_action(page, "#submit", "click")

    # Verify the output area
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

    # ── 2. Check Box ───────────────────────────────────────
        print("[2/3] Check Box test ...")
        page.goto(
            f"{base_url}/checkbox",
            wait_until="domcontentloaded",
        )

        resilient_action(
            page,
            "span.rc-tree-checkbox[aria-label='Select Home']",
            "click",
            timeout=10000,
        )

        result_text = resilient_action(
            page, "#result", "get_text"
        )
        checkbox_ok = result_text != ""
        results.append(
            ("Check Box - Selection registered", checkbox_ok)
        )

    # ── 3. Radio Button ────────────────────────────────────
        print("[3/3] Radio Button test ...")
        page.goto(f"{base_url}/radio-button")

        resilient_action(
            page, "label[for='yesRadio']", "click"
        )

        radio_text = resilient_action(
            page, ".mt-4", "get_text"
        )
        radio_ok = "Yes" in radio_text
        results.append(
            ("Radio Button - 'Yes' selected", radio_ok)
        )

    # ── Summary ────────────────────────────────────────────
        print("\n" + "=" * 50)
        print("DemoQA Test Results")
        print("=" * 100)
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

    except Exception as e:

        analysis = agent.analyze(
            "First Name Field",
            str(e)
        )

        result = resilient_action(
            page,
            "#firstNameBroken",
            "fill",
            value="John"
        )

        return result