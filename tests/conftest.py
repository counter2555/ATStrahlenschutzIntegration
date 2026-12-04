"""Fixtures for the Strahlenschutz Österreich tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.at_strahlenschutz.const import CURRENT_URL, STATION_API_URL

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in all tests."""
    return


@pytest.fixture
def mock_api(aioclient_mock):
    """Mock the HTTP API."""
    aioclient_mock.get(CURRENT_URL, json=load_fixture("current.json"))
    aioclient_mock.get(
        STATION_API_URL.format(station_id="AT2002"),
        json=load_fixture("station_AT2002.json"),
    )
    aioclient_mock.get(
        STATION_API_URL.format(station_id="AT9999"), status=404
    )
    return aioclient_mock
