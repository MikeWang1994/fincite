import pytest

from fincite.clock import Clock, parse_date


def test_inclusive_bounds():
    clock = Clock("2024-06-30")
    assert clock.in_force("2024-06-30", "") is True
    assert clock.in_force("", "2024-06-30") is True


def test_not_yet_and_expired():
    clock = Clock("2024-06-30")
    assert clock.in_force("2024-07-01", "") is False
    assert clock.in_force("", "2024-06-29") is False


def test_missing_dates_unknown():
    clock = Clock("2024-06-30")
    assert clock.in_force("", "") is None


def test_illegal_date_raises():
    with pytest.raises(ValueError):
        parse_date("2024-13-01")
    with pytest.raises(ValueError):
        Clock("not-a-date")
