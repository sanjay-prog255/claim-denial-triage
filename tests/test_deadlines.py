from datetime import date

import pytest

from app.services.deadline_calculator import (
    calculate_deadline,
    add_business_days,
    extract_holidays,
    is_deadline_expired
)


@pytest.fixture
def sample_claim():

    return {
        "dos": date(2026, 8, 1),
        "denial_date": date(2026, 9, 1)
    }


@pytest.fixture
def calendar_payer():

    return {
        "payer_id": "TEST-101",
        "appeal_window_days": 90,
        "timely_filing_days": 180,
        "window_type": "calendar"
    }


def test_calendar_appeal(sample_claim, calendar_payer):

    deadline = calculate_deadline(
        "APPEAL",
        sample_claim,
        calendar_payer
    )

    assert deadline == date(2026, 11, 30)


def test_corrected_claim_deadline(
    sample_claim,
    calendar_payer
):

    deadline = calculate_deadline(
        "CORRECT_AND_RESUBMIT",
        sample_claim,
        calendar_payer
    )

    assert deadline == date(2027, 1, 28)


def test_business_days_skip_weekend():

    deadline = add_business_days(
        date(2026, 10, 30),
        1,
        set()
    )

    assert deadline == date(2026, 11, 2)


def test_business_days_skip_holiday():

    holidays = {
        date(2026, 11, 2)
    }

    deadline = add_business_days(
        date(2026, 10, 30),
        1,
        holidays
    )

    assert deadline == date(2026, 11, 3)


def test_multiple_business_days():

    holidays = {
        date(2026, 11, 2)
    }

    deadline = add_business_days(
        date(2026, 10, 30),
        5,
        holidays
    )

    assert deadline == date(2026, 11, 9)


def test_extract_holidays():

    policy = """
| Date | Holiday |
|---|---|
| 2026-11-26 | Example Holiday |
| 2026-12-25 | Example Holiday |
"""

    holidays = extract_holidays(policy)

    assert holidays == {
        date(2026, 11, 26),
        date(2026, 12, 25)
    }


def test_business_appeal(monkeypatch, sample_claim):

    payer = {
        "payer_id": "TEST-102",
        "appeal_window_days": 5,
        "timely_filing_days": 365,
        "window_type": "business"
    }

    monkeypatch.setattr(
        "app.services.deadline_calculator.select_policy",
        lambda *args: {
            "success": True,
            "content": "| 2026-09-07 | Example Holiday |"
        }
    )

    deadline = calculate_deadline(
        "APPEAL",
        sample_claim,
        payer
    )

    assert deadline == date(2026, 9, 9)


@pytest.mark.parametrize(
    "action",
    ["NO_ACTION", "WRITE_OFF_REQUEST"]
)
def test_no_deadline(
    sample_claim,
    calendar_payer,
    action
):

    deadline = calculate_deadline(
        action,
        sample_claim,
        calendar_payer
    )

    assert deadline is None


def test_expired_deadline():

    assert is_deadline_expired(
        date(2026, 10, 29)
    ) is True


def test_deadline_on_as_of_date():

    assert is_deadline_expired(
        date(2026, 10, 30)
    ) is False


def test_future_deadline():

    assert is_deadline_expired(
        date(2026, 10, 31)
    ) is False


def test_null_deadline():

    assert is_deadline_expired(None) is False


def test_invalid_action(sample_claim, calendar_payer):

    with pytest.raises(ValueError):

        calculate_deadline(
            "INVALID_ACTION",
            sample_claim,
            calendar_payer
        )


def test_missing_holiday_calendar(
    monkeypatch,
    sample_claim
):

    payer = {
        "payer_id": "TEST-102",
        "appeal_window_days": 45,
        "timely_filing_days": 365,
        "window_type": "business"
    }

    monkeypatch.setattr(
        "app.services.deadline_calculator.select_policy",
        lambda *args: {
            "success": True,
            "content": "No holiday calendar available"
        }
    )

    with pytest.raises(ValueError):

        calculate_deadline(
            "APPEAL",
            sample_claim,
            payer
        )

        