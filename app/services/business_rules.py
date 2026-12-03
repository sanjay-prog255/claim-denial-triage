from decimal import Decimal

from app.services.deadline_calculator import (
    calculate_deadline,
    is_deadline_expired
)


VALID_ACTIONS = {
    "CORRECT_AND_RESUBMIT",
    "APPEAL",
    "WRITE_OFF_REQUEST",
    "NO_ACTION"
}

APPROVAL_THRESHOLD = Decimal("500.00")


def determine_status(action, billed_amount):

    if action is None:
        return "NEEDS_REVIEW"

    if (
        action == "WRITE_OFF_REQUEST"
        and billed_amount > APPROVAL_THRESHOLD
    ):
        return "PENDING_APPROVAL"

    return "READY"


def needs_review(reason):

    return {
        "action": None,
        "deadline": None,
        "status": "NEEDS_REVIEW",
        "reason": reason
    }


def apply_business_rules(action, claim, payer, reason):

    amount = claim["billed_amount"]

    # Rule 1: Reject invalid monetary values
    if not amount.is_finite():
        return needs_review("Invalid billed amount.")

    # Rule 2: Negative amounts are credit adjustments
    if amount < 0:

        return {
            "action": "NO_ACTION",
            "deadline": None,
            "status": "READY",
            "reason": (
                "The negative billed amount represents "
                "a credit adjustment. No denial work is required."
            )
        }

    # Rule 3: Reject invalid recommendations
    if action not in VALID_ACTIONS:

        return needs_review(
            "Unable to determine a supported action. "
            "Refer the claim to a senior biller."
        )

    # Rule 4: Calculate the deadline
    try:

        deadline = calculate_deadline(
            action,
            claim,
            payer
        )

    except (ValueError, KeyError, TypeError, OverflowError):

        return needs_review(
            "Unable to calculate a reliable deadline."
        )

    # Rule 5: Convert expired actions into write-off requests
    if is_deadline_expired(deadline):

        reason = (
            f"The {action.lower().replace('_', ' ')} "
            f"deadline expired on {deadline.isoformat()}. "
            "Request a write-off."
        )

        action = "WRITE_OFF_REQUEST"
        deadline = None

    # Rule 6: Enforce approval requirements
    status = determine_status(action, amount)

    if status == "PENDING_APPROVAL":

        reason = (
            reason.rstrip(".")
            + "; revenue-cycle manager approval is required."
        )

    return {
        "action": action,
        "deadline": deadline.isoformat() if deadline else None,
        "status": status,
        "reason": reason
    }


if __name__ == "__main__":

    from datetime import date

    payer = {
        "payer_id": "PYR-101",
        "appeal_window_days": 180,
        "timely_filing_days": 180,
        "window_type": "calendar"
    }

    claim = {
        "dos": date(2026, 8, 1),
        "denial_date": date(2026, 10, 1),
        "billed_amount": Decimal("750.00")
    }

    test_cases = [
        ("APPEAL", "750.00"),
        ("WRITE_OFF_REQUEST", "750.00"),
        ("WRITE_OFF_REQUEST", "500.00"),
        ("WRITE_OFF_REQUEST", "500.01"),
        ("APPEAL", "-100.00"),
        ("APPROVED", "750.00"),
        (None, "750.00")
    ]

    for action, amount in test_cases:

        test_claim = dict(claim)
        test_claim["billed_amount"] = Decimal(amount)

        result = apply_business_rules(
            action,
            test_claim,
            payer,
            "Test recommendation."
        )

        print("Input action:", action)
        print("Billed amount:", amount)
        print("Result:", result)
        print("-" * 50)

    # Expired deadline test
    expired_claim = dict(claim)
    expired_claim["dos"] = date(2026, 1, 1)

    print("Expired deadline test:")

    print(
        apply_business_rules(
            "CORRECT_AND_RESUBMIT",
            expired_claim,
            payer,
            "Correct the claim."
        )
    )

    