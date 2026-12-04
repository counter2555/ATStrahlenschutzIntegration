# AGENTS.md

Guidance for AI coding agents (and humans) working on this repository.

## Project

Home Assistant custom integration `at_strahlenschutz` ("Strahlenschutz Österreich").
It polls the public Austrian radiation early warning system (Meldebild,
<https://mb.strahlenschutz.gv.at/>) and exposes the ambient dose equivalent rate
(nSv/h) of user-selected stations as sensors, plus optional Austria-wide summary
sensors. Distributed via the Home Assistant Marketplace (HA 2026.11+, "Add from link")
and HACS (older HA versions); both read `hacs.json`. User-facing docs (README) are
in German.

## Layout

```
custom_components/at_strahlenschutz/
  __init__.py       setup/unload, reload on options change, stale device cleanup
  api.py            aiohttp client + pure parsing functions (no HA imports)
  const.py          constants, URLs, level thresholds, level_for_value()
  coordinator.py    DataUpdateCoordinator (15 min); loads station altitude once;
                    async_create_client() sets the User-Agent
  config_flow.py    config flow + options flow (station multi-select)
  sensor.py         per-station dose rate sensor + summary sensors
  strings.json      source strings (English); keep translations/en.json identical
  translations/     en.json, de.json
  icons.json        entity icons
  manifest.json     integration manifest (bump "version" on releases, see Releases)
  brand/            icon.png (256 px) and icon@2x.png (512 px), neutral, read by Marketplace/HACS/HA
tests/              pytest-homeassistant-custom-component tests
tests/fixtures/     trimmed real API responses
hacs.json           metadata for the Marketplace and HACS (required by both)
.github/workflows/  hassfest, HACS validation, pytest
```

## Data source (unofficial, undocumented API)

- `GET /api/current` → `{"time": <unix>, "data": [{"nummer", "name", "koordinatenX",
  "koordinatenY", "messwert"}, ...]}`
- `GET /api/<nummer>` → `{"name", "nummer", "seehöhe", "data": {"<unix>": value, ...}}`
  (about 200 days of hourly history, roughly 100 KB per request)
- `messwert` is an int in nSv/h, or `"nv"`/`null` when the station is offline.
- `koordinatenX/Y` are **pixel positions on the site's map**, not lat/lon.
- Values are published hourly. Keep the poll interval at 15 minutes or more, and
  do not fetch `/api/<nummer>` on every update: it is only used once at setup.
- Every request must send the User-Agent
  `ha-at-strahlenschutz/<version> (+<repo url>)` so the operator (BMLUK) can identify
  and contact us. Always create clients via `async_create_client()`.

Since the API is undocumented, keep parsing defensive (`api.py`) and raise
`StrahlenschutzResponseError` on unexpected shapes rather than crashing.

## Conventions

- Follow current Home Assistant integration patterns: `entry.runtime_data`,
  `has_entity_name` + `translation_key`, `DataUpdateCoordinator` with
  `config_entry`, `async_get_clientsession`, no blocking I/O.
- Station selection is stored in `entry.options` (`stations`, `austria_summary`),
  `entry.data` stays empty. The integration is a single config entry
  (`single_config_entry: true`).
- Unique IDs: `<station_id>_dose_rate` and `austria_<key>`. **Never change them**:
  that would orphan users' entities and history.
- Every new user-visible string goes into `strings.json`, `translations/en.json`
  and `translations/de.json`. New entities need an entry in `icons.json`.
- `api.py` must not import from `homeassistant` so it stays testable on its own.
- Python 3.14 (current Home Assistant), line length 100, ruff rules `E,F,W,I,UP,B`.
  Code must stay compatible with Python 3.13 for older Home Assistant versions (see
  `hacs.json`); CI runs the tests on both.

## Testing

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check --select E,F,W,I,UP,B --line-length 100 custom_components tests
```

Tests mock HTTP via `aioclient_mock`. Tests must not hit the real website. When
the API shape changes, refresh the fixtures in `tests/fixtures/` from the live
endpoints and trim them to a few stations.

Entity IDs in tests are generated from English names (the test instance runs in
English), e.g. `sensor.messstelle_wien_radetzkystrasse_ambient_dose_rate`.

## Releases

Users only get an update when a GitHub release exists. Merging into `main` alone
does not reach them.

- Bump `version` in `manifest.json` only when files under `custom_components/` change.
  Changes to CI, tests or docs need no new version.
- Semantic versioning: patch for fixes, minor for new features (e.g. new sensors),
  major when users have to change something themselves.
- After the merge, create a GitHub release whose tag matches the version with a `v`
  prefix (`"version": "1.0.1"` → tag `v1.0.1`) on `main`. Release notes in German,
  aimed at users.
- The Marketplace and HACS offer the update based on that release. For repositories
  added via link, the Marketplace checks roughly every 48 hours.
- The version is part of the User-Agent, so the operator sees which client version
  sends requests. Keep it accurate.

### Release notice at the top of every pull request

Every PR description must **start** with a release notice, before anything else, so
the owner sees at a glance what to do after merging. Write it in German, as a GitHub
alert, in one of these two forms:

```markdown
> [!IMPORTANT]
> **Release nötig nach dem Merge:** Version `1.0.1` (Patch)
> 1. PR mergen.
> 2. Auf GitHub **Releases → Draft a new release** öffnen.
> 3. Tag `v1.0.1` auf `main` anlegen, Titel `v1.0.1`.
> 4. Release Notes für Nutzer eintragen (Vorschlag unten) und veröffentlichen.
```

```markdown
> [!NOTE]
> **Kein Release nötig:** Dieser PR ändert nichts unter `custom_components/`.
```

- Fill in the actual version and tag. They must match `version` in `manifest.json`.
- When a release is needed, include suggested German release notes for users further
  down in the description.
- If later commits change whether a release is needed, update the notice.

## Legal and wording

- This is an **unofficial** project. Data source: BMLUK (Strahlenfrühwarnsystem).
- The MIT license covers the code only, not the measurement data.
- Keep the "inoffiziell" and "kein Warnsystem" notices at the top of the README.

## Do not

- Use logos, the federal eagle or other branding of Austrian authorities, including
  in icons and brand images.
- Present the level thresholds as official authority warning levels. They are
  derived from the site's colour scale.
- Add dependencies to `manifest.json` `requirements` unless strictly necessary
  (aiohttp comes with Home Assistant).
- Commit virtualenvs, caches or secrets.
