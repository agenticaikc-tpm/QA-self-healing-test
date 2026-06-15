# app.py

from playwright.sync_api import sync_playwright

from tests.demoqa_test import execute_demoqa_test
from healing.retry_engine import get_report, reset_report


def main():

    # Reset the healing report for this run
    report = reset_report()

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        execute_demoqa_test(page)

        # Print the self-healing report
        get_report().print_report()

        input(
            "Press Enter to close browser..."
        )

        browser.close()


if __name__ == "__main__":
    main()