import pandas as pd
import pytest

from app.tools.payer_lookup import lookup_payer


@pytest.fixture
def sample_payers():

    return [
        {
            "payer_id": "TEST-101",
            "payer_name": "Example Health Plan",
            "aliases": "EHP|Example Health|EHP INC",
            "appeal_window_days": "180",
            "window_type": "calendar",
            "timely_filing_days": "180"
        },
        {
            "payer_id": "TEST-102",
            "payer_name": "Example Mutual Insurance",
            "aliases": "EMI|Example Mutual",
            "appeal_window_days": "45",
            "window_type": "business",
            "timely_filing_days": "365"
        }
    ]


def mock_payers(monkeypatch, rows):

    monkeypatch.setattr(
        "app.tools.payer_lookup.load_payers",
        lambda: pd.DataFrame(rows)
    )


def test_exact_payer_name(monkeypatch, sample_payers):

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("Example Health Plan")

    assert result["success"] is True
    assert result["data"]["payer_id"] == "TEST-101"


@pytest.mark.parametrize(
    "alias",
    ["EHP", "Example Health", "EHP INC"]
)
def test_payer_alias(monkeypatch, sample_payers, alias):

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer(alias)

    assert result["success"] is True
    assert result["data"]["payer_id"] == "TEST-101"


def test_case_insensitive(monkeypatch, sample_payers):

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("example health plan")

    assert result["success"] is True


def test_extra_whitespace(monkeypatch, sample_payers):

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("  Example   Health Plan  ")

    assert result["success"] is True


def test_unknown_payer(monkeypatch, sample_payers):

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("Unknown Insurance")

    assert result["success"] is False
    assert result["error"] == "Unknown payer"


def test_ambiguous_alias(monkeypatch, sample_payers):

    sample_payers[1]["aliases"] += "|EHP"

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("EHP")

    assert result["success"] is False
    assert result["error"] == "Ambiguous payer name"


def test_deadline_conversion(monkeypatch, sample_payers):

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("EMI")

    assert result["success"] is True
    assert result["data"]["appeal_window_days"] == 45
    assert result["data"]["timely_filing_days"] == 365
    assert result["data"]["window_type"] == "business"


def test_invalid_window_type(monkeypatch, sample_payers):

    sample_payers[0]["window_type"] = "invalid"

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("EHP")

    assert result["success"] is False


def test_invalid_deadline_window(monkeypatch, sample_payers):

    sample_payers[0]["appeal_window_days"] = "-10"

    mock_payers(monkeypatch, sample_payers)

    result = lookup_payer("EHP")

    assert result["success"] is False


    