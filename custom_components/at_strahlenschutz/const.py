"""Constants for the Strahlenschutz Österreich integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "at_strahlenschutz"

BASE_URL: Final = "https://mb.strahlenschutz.gv.at"
CURRENT_URL: Final = f"{BASE_URL}/api/current"
STATION_API_URL: Final = BASE_URL + "/api/{station_id}"
STATION_PAGE_URL: Final = BASE_URL + "/station/{station_id}"

ATTRIBUTION: Final = (
    "Daten: Strahlenfrühwarnsystem Österreich, Bundesministerium für Land- und "
    "Forstwirtschaft, Klima- und Umweltschutz, Regionen und Wasserwirtschaft (BMLUK). "
    "Inoffizielle Integration, kein Angebot des BMLUK."
)
MANUFACTURER: Final = "Strahlenfrühwarnsystem (Daten: BMLUK)"

REPOSITORY_URL: Final = "https://github.com/counter2555/ATStrahlenschutzIntegration"
USER_AGENT_TEMPLATE: Final = "ha-at-strahlenschutz/{version} (+" + REPOSITORY_URL + ")"

CONF_STATIONS: Final = "stations"
CONF_AUSTRIA_SUMMARY: Final = "austria_summary"

# Messwerte werden stündlich veröffentlicht. 15 Minuten halten die Last für den
# Betreiber gering und übernehmen neue Werte trotzdem zeitnah.
DEFAULT_SCAN_INTERVAL: Final = timedelta(minutes=15)

UNIT_NANOSIEVERT_PER_HOUR: Final = "nSv/h"

# Stufen in nSv/h, angelehnt an die Farbskala des Meldebilds.
LEVEL_NORMAL: Final = "normal"
LEVEL_ELEVATED: Final = "elevated"
LEVEL_WARNING: Final = "warning"
LEVEL_ALARM: Final = "alarm"
LEVEL_OFFLINE: Final = "offline"
LEVELS: Final = [LEVEL_NORMAL, LEVEL_ELEVATED, LEVEL_WARNING, LEVEL_ALARM, LEVEL_OFFLINE]

THRESHOLD_ELEVATED: Final = 300
THRESHOLD_WARNING: Final = 1000
THRESHOLD_ALARM: Final = 3000


def level_for_value(value: int | None) -> str:
    """Return the level for a dose rate value in nSv/h."""
    if value is None:
        return LEVEL_OFFLINE
    if value >= THRESHOLD_ALARM:
        return LEVEL_ALARM
    if value >= THRESHOLD_WARNING:
        return LEVEL_WARNING
    if value >= THRESHOLD_ELEVATED:
        return LEVEL_ELEVATED
    return LEVEL_NORMAL


SUMMARY_DEVICE_ID: Final = "austria"
