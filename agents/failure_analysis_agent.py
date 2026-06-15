import csv
import os
from datetime import datetime


class FailureAnalysisAgent:

    def __init__(self):

        self.output_file = "reports/failure_analysis.csv"

        os.makedirs("reports", exist_ok=True)

    def categorize_failure(self, error_message):

        error_message = str(error_message).lower()

        if "locator" in error_message:
            return "Locator Issue"

        elif "timeout" in error_message:
            return "Environment Issue"

        elif "assert" in error_message:
            return "Functional Defect"

        elif "500" in error_message:
            return "Backend Issue"

        elif "network" in error_message:
            return "Infrastructure Issue"

        else:
            return "Unknown"

    def generate_root_cause(self, category):

        mapping = {
            "Locator Issue":
                "Element locator changed or removed",

            "Environment Issue":
                "Application response timeout",

            "Functional Defect":
                "Application functionality mismatch",

            "Backend Issue":
                "Backend service failure",

            "Infrastructure Issue":
                "Network connectivity issue",

            "Unknown":
                "Manual investigation required"
        }

        return mapping.get(
            category,
            "Manual investigation required"
        )

    def analyze(
        self,
        test_name,
        error_message
    ):

        category = self.categorize_failure(
            error_message
        )

        root_cause = self.generate_root_cause(
            category
        )

        severity = self.get_severity(category)

        analysis = {
            "timestamp":
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
            "test_name":
                test_name,
            "error":
                error_message,
            "category":
                category,
            "root_cause":
                root_cause,
            "severity":
                severity
        }

        self.save_analysis(
            analysis
        )

        return analysis

    def save_analysis(
        self,
        analysis
    ):

        file_exists = os.path.exists(
            self.output_file
        )

        with open(
            self.output_file,
            "a",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            if not file_exists:

                writer.writerow([
                    "Timestamp",
                    "Test Name",
                    "Error",
                    "Category",
                    "Root Cause",
                    "Severity"
                ])

            writer.writerow([
                analysis["timestamp"],
                analysis["test_name"],
                analysis["error"],
                analysis["category"],
                analysis["root_cause"],
                analysis["severity"]
            ])

    def get_severity(self, category):

        mapping = {
            "Locator Issue": "Medium",
            "Functional Defect": "High",
            "Backend Issue": "Critical",
            "Environment Issue": "Medium",
            "Infrastructure Issue": "High",
            "Unknown": "Low"
        }

        return mapping.get(category, "Low")

    def get_confidence(self, category):

        mapping = {
            "Locator Issue": 95,
            "Timeout": 80,
            "Backend Issue": 90,
            "Unknown": 50
        }

        return mapping.get(category, 50)


    def generate_recommendation(self, category, root_cause, severity):

        if category == "Locator Issue":
            return ("Update the locator strategy. Try using "
                    "ID, aria-label, or text content.")

        elif category == "Environment Issue":
            return "Check application server status and logs."

        elif category == "Functional Defect":
            return "Report the bug to development team."

        elif category == "Backend Issue":
            return "Check backend API status and error logs."

        elif category == "Infrastructure Issue":
            return "Check network connectivity and firewall rules."

        else:
            return "Manual investigation required."