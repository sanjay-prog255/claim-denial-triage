from datetime import date
from app.config import KB_DIR


POLICY_DIR = KB_DIR / "payer_policies"


def select_policy(payer_id: str, dos: date):

    policy_file = None

    # Bluebonnet Health Plan
    if payer_id == "PYR-101":

        if dos >= date(2026, 7, 1):
            policy_file = "bluebonnet_health_plan_v2.md"

        elif dos >= date(2025, 1, 1):
            policy_file = "bluebonnet_health_plan_v1.md"

    # Gulf Coast Mutual Insurance
    elif payer_id == "PYR-102":

        if dos >= date(2026, 1, 1):
            policy_file = "gulf_coast_mutual_insurance.md"

    # Pinnacle Care Alliance
    elif payer_id == "PYR-103":

        if dos >= date(2025, 1, 1):
            policy_file = "pinnacle_care_alliance.md"

    if policy_file is None:
        return {
            "success": False,
            "error": "No applicable payer policy found"
        }

    policy_path = POLICY_DIR / policy_file

    if not policy_path.is_file():
        return {
            "success": False,
            "error": "Policy document missing"
        }

    try:
        return {
            "success": True,
            "filename": policy_file,
            "citation": f"kb/payer_policies/{policy_file}",
            "content": policy_path.read_text(encoding="utf-8")
        }

    except (OSError, UnicodeError):
        return {
            "success": False,
            "error": "Unable to read policy document"
        }


if __name__ == "__main__":

    test_cases = [
        ("PYR-101", date(2026, 6, 30)),
        ("PYR-101", date(2026, 7, 1)),
        ("PYR-102", date(2026, 8, 15)),
        ("PYR-103", date(2026, 8, 15)),
        ("UNKNOWN", date(2026, 8, 15)),
        ("PYR-102", date(2025, 12, 31))
    ]

    for payer_id, dos in test_cases:

        result = select_policy(payer_id, dos)

        print("Payer ID:", payer_id)
        print("Date of service:", dos)
        print("Success:", result["success"])

        if result["success"]:
            print("Policy:", result["filename"])
        else:
            print("Error:", result["error"])

        print("-" * 40)

        