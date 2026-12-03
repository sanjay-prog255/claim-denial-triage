from datetime import date
from decimal import Decimal

import pytest

from app.services.business_rules import (
    apply_business_rules,
    determine_status,
    needs_review
)


@pytest.fixture
def sample_claim():

    return {
        "billed_amount": Decimal("750.00"),
        "dos": date(2026, 8, 1),
        "denial_date": date(2026, 9, 1)
    }


@pytest.fixture
def sample_payer():

    return {
        "payer_id": "TEST-101",
        "appeal_window_days": 90,
        "timely_filing_days": 180,
        "window_type": "calendar"
    }


def test_high_value_writeoff(sample_claim, sample_payer):

    result = apply_business_rules(
        "WRITE_OFF_REQUEST",
        sample_claim,
        sample_payer,
        "Request a write-off."
    )

    assert result["action"] == "WRITE_OFF_REQUEST"
    assert result["status"] == "PENDING_APPROVAL"
    assert result["deadline"] is None


def test_low_value_writeoff(sample_claim, sample_payer):

    sample_claim["billed_amount"] = Decimal("250.00")

    result = apply_business_rules(
        "WRITE_OFF_REQUEST",
        sample_claim,
        sample_payer,
        "Request a write-off."
    )

    assert result["status"] == "READY"


@pytest.mark.parametrize(
    "amount, expected_status",
    [
        ("499.99", "READY"),
        ("500.00", "READY"),
        ("500.01", "PENDING_APPROVAL")
    ]
)
def test_approval_threshold(amount, expected_status):

    status = determine_status(
        "WRITE_OFF_REQUEST",
        Decimal(amount)
    )

    assert status == expected_status


def test_negative_credit(sample_claim, sample_payer):

    sample_claim["billed_amount"] = Decimal("-100.00")

    result = apply_business_rules(
        "APPEAL",
        sample_claim,
        sample_payer,
        "Appeal the denial."
    )

    assert result["action"] == "NO_ACTION"
    assert result["status"] == "READY"
    assert result["deadline"] is None


def test_expired_appeal(sample_claim, sample_payer):

    sample_claim["denial_date"] = date(2026, 1, 1)

    result = apply_business_rules(
        "APPEAL",
        sample_claim,
        sample_payer,
        "Appeal the denial."
    )

    assert result["action"] == "WRITE_OFF_REQUEST"
    assert result["status"] == "PENDING_APPROVAL"
    assert result["deadline"] is None


def test_expired_correction(sample_claim, sample_payer):

    sample_claim["dos"] = date(2026, 1, 1)

    result = apply_business_rules(
        "CORRECT_AND_RESUBMIT",
        sample_claim,
        sample_payer,
        "Correct the claim."
    )

    assert result["action"] == "WRITE_OFF_REQUEST"
    assert result["deadline"] is None


def test_valid_appeal(sample_claim, sample_payer):

    result = apply_business_rules(
        "APPEAL",
        sample_claim,
        sample_payer,
        "Appeal with supporting documentation."
    )

    assert result["action"] == "APPEAL"
    assert result["status"] == "READY"
    assert result["deadline"] == "2026-11-30"


def test_valid_correction(sample_claim, sample_payer):

    result = apply_business_rules(
        "CORRECT_AND_RESUBMIT",
        sample_claim,
        sample_payer,
        "Correct the claim."
    )

    assert result["action"] == "CORRECT_AND_RESUBMIT"
    assert result["status"] == "READY"
    assert result["deadline"] == "2027-01-28"


def test_no_action(sample_claim, sample_payer):

    result = apply_business_rules(
        "NO_ACTION",
        sample_claim,
        sample_payer,
        "No further action required."
    )

    assert result["action"] == "NO_ACTION"
    assert result["status"] == "READY"
    assert result["deadline"] is None


def test_invalid_action(sample_claim, sample_payer):

    result = apply_business_rules(
        "APPROVED",
        sample_claim,
        sample_payer,
        "Approve automatically."
    )

    assert result["status"] == "NEEDS_REVIEW"
    assert result["action"] is None
    assert result["deadline"] is None


@pytest.mark.parametrize(
    "amount",
    ["NaN", "Infinity", "-Infinity"]
)
def test_invalid_numeric_amount(
    sample_claim,
    sample_payer,
    amount
):

    sample_claim["billed_amount"] = Decimal(amount)

    result = apply_business_rules(
        "APPEAL",
        sample_claim,
        sample_payer,
        "Appeal the denial."
    )

    assert result["status"] == "NEEDS_REVIEW"
    assert result["action"] is None


def test_needs_review_response():

    result = needs_review(
        "Insufficient evidence."
    )

    assert result["action"] is None
    assert result["deadline"] is None
    assert result["status"] == "NEEDS_REVIEW"
    assert result["reason"] == "Insufficient evidence."


def test_invalid_payer_deadline(sample_claim, sample_payer):

    sample_payer["window_type"] = "invalid"

    result = apply_business_rules(
        "APPEAL",
        sample_claim,
        sample_payer,
        "Appeal the denial."
    )

    assert result["status"] == "NEEDS_REVIEW"


    