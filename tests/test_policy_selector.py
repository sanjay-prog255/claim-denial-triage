from datetime import date

import pytest

from app.retrieval.policy_selector import select_policy


@pytest.fixture
def mock_policy_directory(tmp_path, monkeypatch):

    filenames = [
        "bluebonnet_health_plan_v1.md",
        "bluebonnet_health_plan_v2.md",
        "gulf_coast_mutual_insurance.md",
        "pinnacle_care_alliance.md"
    ]

    for filename in filenames:

        path = tmp_path / filename

        path.write_text(
            "# Synthetic Test Policy",
            encoding="utf-8"
        )

    monkeypatch.setattr(
        "app.retrieval.policy_selector.POLICY_DIR",
        tmp_path
    )

    return tmp_path


def test_bluebonnet_v1(mock_policy_directory):

    result = select_policy(
        "PYR-101",
        date(2026, 6, 30)
    )

    assert result["success"] is True

    assert result["filename"] == (
        "bluebonnet_health_plan_v1.md"
    )


def test_bluebonnet_v2(mock_policy_directory):

    result = select_policy(
        "PYR-101",
        date(2026, 7, 1)
    )

    assert result["success"] is True

    assert result["filename"] == (
        "bluebonnet_health_plan_v2.md"
    )


def test_bluebonnet_future_date(mock_policy_directory):

    result = select_policy(
        "PYR-101",
        date(2026, 10, 30)
    )

    assert result["success"] is True

    assert result["filename"] == (
        "bluebonnet_health_plan_v2.md"
    )


def test_gulf_coast_policy(mock_policy_directory):

    result = select_policy(
        "PYR-102",
        date(2026, 8, 1)
    )

    assert result["success"] is True

    assert result["filename"] == (
        "gulf_coast_mutual_insurance.md"
    )


def test_pinnacle_policy(mock_policy_directory):

    result = select_policy(
        "PYR-103",
        date(2026, 8, 1)
    )

    assert result["success"] is True

    assert result["filename"] == (
        "pinnacle_care_alliance.md"
    )


def test_unknown_payer(mock_policy_directory):

    result = select_policy(
        "UNKNOWN",
        date(2026, 8, 1)
    )

    assert result["success"] is False


def test_before_effective_date(mock_policy_directory):

    result = select_policy(
        "PYR-101",
        date(2024, 12, 31)
    )

    assert result["success"] is False


def test_missing_policy_file(mock_policy_directory):

    path = (
        mock_policy_directory
        / "bluebonnet_health_plan_v2.md"
    )

    path.unlink()

    result = select_policy(
        "PYR-101",
        date(2026, 8, 1)
    )

    assert result["success"] is False

    assert result["error"] == "Policy document missing"


def test_policy_citation(mock_policy_directory):

    result = select_policy(
        "PYR-101",
        date(2026, 8, 1)
    )

    assert result["citation"] == (
        "kb/payer_policies/"
        "bluebonnet_health_plan_v2.md"
    )


def test_policy_content(mock_policy_directory):

    result = select_policy(
        "PYR-101",
        date(2026, 8, 1)
    )

    assert result["content"] == "# Synthetic Test Policy"

    