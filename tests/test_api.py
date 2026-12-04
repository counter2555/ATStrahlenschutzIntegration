"""Tests for the API parsing."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.at_strahlenschutz.api import (
    StrahlenschutzResponseError,
    parse_current,
    parse_station,
)
from custom_components.at_strahlenschutz.const import level_for_value

from .conftest import load_fixture


def test_parse_current() -> None:
    snapshot = parse_current(load_fixture("current.json"))
    assert snapshot.timestamp == datetime.fromtimestamp(1796392800, tz=UTC)
    assert snapshot.stations["AT2002"].name == "Wien-Radetzkystrasse"
    assert snapshot.stations["AT2002"].value == 64
    assert snapshot.stations["AT9999"].value is None


def test_parse_station() -> None:
    details = parse_station(load_fixture("station_AT2002.json"))
    assert details.station_id == "AT2002"
    assert details.altitude == 161
    assert len(details.history) == 5
    assert list(details.history) == sorted(details.history)


def test_parse_invalid() -> None:
    with pytest.raises(StrahlenschutzResponseError):
        parse_current({"foo": "bar"})


@pytest.mark.parametrize(
    ("value", "level"),
    [(None, "offline"), (80, "normal"), (300, "elevated"), (1500, "warning"), (5000, "alarm")],
)
def test_levels(value, level) -> None:
    assert level_for_value(value) == level
