import re
from datetime import date, timedelta

from app.config import AS_OF_DATE
from app.retrieval.policy_selector import select_policy


def extract_holidays(policy_content):
    holidays = set()

    for line in policy_content.splitlines():

        match = re.match(
            r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|",
            line.strip()
        )

        if match:
            holidays.add(date.fromisoformat(match.group(1)))

    return holidays


def add_business_days(start_date, days, holidays):
    current_date = start_date
    counted_days = 0

    while counted_days < days:

        current_date += timedelta(days=1)

        # Skip Saturdays and Sundays
        if current_date.weekday() >= 5:
            continue

        # Skip payer-specific holidays
        if current_date in holidays:
            continue

        counted_days += 1

    return current_date


def calculate_deadline(action, claim, payer):

    if action in {"NO_ACTION", "WRITE_OFF_REQUEST"}:
        return None

    if action == "CORRECT_AND_RESUBMIT":

        return claim["dos"] + timedelta(
            days=payer["timely_filing_days"]
        )

    if action == "APPEAL":

        days = payer["appeal_window_days"]

        if payer["window_type"] == "calendar":

            return claim["denial_date"] + timedelta(days=days)

        if payer["window_type"] == "business":

            policy = select_policy(
                payer["payer_id"],
                claim["dos"]
            )

            if not policy["success"]:
                raise ValueError(policy["error"])

            holidays = extract_holidays(policy["content"])

            if not holidays:
                raise ValueError("Plan holiday calendar missing")

            return add_business_days(
                claim["denial_date"],
                days,
                holidays
            )

        raise ValueError("Invalid appeal window type")

    raise ValueError("Unknown action")


def is_deadline_expired(deadline):

    if deadline is None:
        return False

    return deadline < AS_OF_DATE


if __name__ == "__main__":

    claim = {
        "dos": date(2026, 8, 1),
        "denial_date": date(2026, 10, 1)
    }

    bluebonnet = {
        "payer_id": "PYR-101",
        "appeal_window_days": 180,
        "timely_filing_days": 180,
        "window_type": "calendar"
    }

    gulf_coast = {
        "payer_id": "PYR-102",
        "appeal_window_days": 45,
        "timely_filing_days": 365,
        "window_type": "business"
    }

    print("As-of date:", AS_OF_DATE)

    print(
        "Bluebonnet appeal:",
        calculate_deadline("APPEAL", claim, bluebonnet)
    )

    print(
        "Bluebonnet corrected claim:",
        calculate_deadline(
            "CORRECT_AND_RESUBMIT", claim, bluebonnet
        )
    )

    print(
        "Gulf Coast appeal:",
        calculate_deadline("APPEAL", claim, gulf_coast)
    )

    print(
        "Write-off deadline:",
        calculate_deadline("WRITE_OFF_REQUEST", claim, bluebonnet)
    )

    print(
        "Expired deadline:",
        is_deadline_expired(date(2026, 10, 29))
    )

    print(
        "Same-day deadline expired:",
        is_deadline_expired(date(2026, 10, 30))
    )

    print(
        "Future deadline expired:",
        is_deadline_expired(date(2026, 11, 1))
    )

    