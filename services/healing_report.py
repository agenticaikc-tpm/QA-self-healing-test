# services/healing_report.py

"""
Healing Report — collects and displays self-healing events.

Tracks every healing attempt during a test run and prints
a formatted summary showing what was healed, how, and
with what confidence.
"""


class HealingReport:
    """Collects healing events and generates a summary."""

    def __init__(self):
        self.events = []

    def add_event(
        self,
        original_selector,
        action,
        healed,
        new_selector,
        confidence,
        strategy,
    ):
        """Record a healing event."""
        self.events.append({
            "original": original_selector,
            "action": action,
            "healed": healed,
            "new_selector": new_selector,
            "confidence": confidence,
            "strategy": strategy,
        })

    @property
    def total_attempts(self):
        return len(self.events)

    @property
    def total_healed(self):
        return sum(1 for e in self.events if e["healed"])

    @property
    def total_failed(self):
        return sum(
            1 for e in self.events if not e["healed"]
        )

    def print_report(self):
        """Print a formatted healing report."""
        print("\n" + "=" * 60)
        print("  SELF-HEALING REPORT")
        print("=" * 60)

        if not self.events:
            print(
                "  No healing was needed - "
                "all selectors worked!"
            )
            print("=" * 60 + "\n")
            return

        print(
            f"  Total healing attempts: "
            f"{self.total_attempts}"
        )
        print(
            f"  Successfully healed:    "
            f"{self.total_healed}"
        )
        print(
            f"  Failed to heal:         "
            f"{self.total_failed}"
        )
        print("-" * 60)

        for i, event in enumerate(self.events, 1):
            status = (
                "[HEALED]" if event["healed"]
                else "[FAILED]"
            )
            print(f"\n  {status} Healing Event #{i}")
            print(
                f"    Action:     {event['action']}"
            )
            print(
                f"    Original:   {event['original']}"
            )
            if event["healed"]:
                print(
                    f"    Healed to:  "
                    f"{event['new_selector']}"
                )
            print(
                f"    Confidence: "
                f"{event['confidence']:.0%}"
            )
            print(
                f"    Strategy:   {event['strategy']}"
            )

        print("\n" + "=" * 60 + "\n")
