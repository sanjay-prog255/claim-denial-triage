import pandas as pd
import pytest

from decimal import Decimal
from datetime import date

from app.tools.claim_lookup import lookup_claim


@pytest.fixture
def sample_claim():

    return {
        "line_id": "TEST-001",
        "claim_id": "TEST-CLAIM",
        "line_no": "1",
        "patient_id": "TEST-PATIENT",
        "payer_name": "Bluebonnet Health Plan",
        "dos": "2026-08-01",
        "cpt": "99213",
        "modifiers": "25;59",
        "icd10": "M54.5",
        "billed_amount": "$1,250.00",
        "carc": "197",
        "rarc": "",
        "denial_date": "2026-08-15",
        "status": "OPEN",
        "prior_resolution": "",
        "note": ""
    }


def mock_denials(monkeypatch, rows):

    monkeypatch.setattr(
        "app.tools.claim_lookup.load_denials",
        lambda: pd.DataFrame(rows)
    )


def test_valid_claim(monkeypatch, sample_claim):

    mock_denials(monkeypatch, [sample_claim])

    result = lookup_claim("TEST-001")

    assert result["success"] is True

    assert result["data"]["line_id"] == "TEST-001"

    assert result["data"]["billed_amount"] == Decimal(
        "1250.00"
    )

    assert result["data"]["dos"] == date(
        2026, 8, 1
    )

    assert result["data"]["modifiers"] == [
        "25", "59"
    ]


def test_invalid_claim_id(monkeypatch, sample_claim):

    mock_denials(monkeypatch, [sample_claim])

    result = lookup_claim("INVALID-ID")

    assert result["success"] is False

    assert result["error"] == "Claim line not found"


def test_identical_duplicates(monkeypatch, sample_claim):

    mock_denials(
        monkeypatch,
        [sample_claim, sample_claim.copy()]
    )

    result = lookup_claim("TEST-001")

    assert result["success"] is True


def test_conflicting_duplicates(monkeypatch, sample_claim):

    conflicting_claim = sample_claim.copy()

    conflicting_claim["billed_amount"] = "$200.00"

    mock_denials(
        monkeypatch,
        [sample_claim, conflicting_claim]
    )

    result = lookup_claim("TEST-001")

    assert result["success"] is False

    assert "Conflicting" in result["error"]


def test_invalid_amount(monkeypatch, sample_claim):

    sample_claim["billed_amount"] = "INVALID"

    mock_denials(monkeypatch, [sample_claim])

    result = lookup_claim("TEST-001")

    assert result["success"] is False


def test_invalid_date(monkeypatch, sample_claim):

    sample_claim["dos"] = "INVALID-DATE"

    mock_denials(monkeypatch, [sample_claim])

    result = lookup_claim("TEST-001")

    assert result["success"] is False


def test_whitespace_in_id(monkeypatch, sample_claim):

    mock_denials(monkeypatch, [sample_claim])

    result = lookup_claim("  TEST-001  ")

    assert result["success"] is True

    