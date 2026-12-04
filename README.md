# Strahlenschutz Österreich – Home Assistant Integration

Diese Custom Integration bringt die Messwerte des **österreichischen Strahlenfrühwarnsystems**
([Meldebild – mb.strahlenschutz.gv.at](https://mb.strahlenschutz.gv.at/)) nach Home Assistant.

Das Strahlenfrühwarnsystem misst an über 100 Stationen in ganz Österreich laufend die
**Ortsdosisleistung** (Gamma-Umgebungsstrahlung) in Nanosievert pro Stunde (nSv/h).
Die Werte werden stündlich veröffentlicht.

## Funktionen

- Auswahl beliebig vieler Messstellen direkt in der Benutzeroberfläche (kein YAML nötig)
- Pro Messstelle ein Sensor **Ortsdosisleistung** in nSv/h (mit Langzeitstatistik)
  - Attribute: Messstellennummer, Name, Seehöhe, Messzeitpunkt, Stufe
  - Messstellen, die „offline“ (`nv`) melden, werden als *nicht verfügbar* angezeigt
- Optional ein Gerät **Strahlenfrühwarnsystem Österreich** mit Übersichtssensoren:
  - Höchste Ortsdosisleistung (inkl. Name der Messstelle)
  - Mittlere Ortsdosisleistung
  - Niedrigste Ortsdosisleistung (standardmäßig deaktiviert)
  - Höchste Stufe (`normal`, `elevated`, `warning`, `alarm`, `offline`)
  - Anzahl der Messstellen online / Liste der Messstellen offline
  - Zeitpunkt der letzten Messung
- Messstellen können nachträglich über **Konfigurieren** geändert werden

### Stufen

Die Stufen orientieren sich an der Farbskala des Meldebilds:

| Stufe      | Ortsdosisleistung     |
|------------|-----------------------|
| `normal`   | unter 300 nSv/h       |
| `elevated` | ab 300 nSv/h          |
| `warning`  | ab 1 000 nSv/h        |
| `alarm`    | ab 3 000 nSv/h        |
| `offline`  | kein Messwert         |

Der natürliche Hintergrund liegt in Österreich je nach Ort typischerweise zwischen
etwa 60 und 200 nSv/h.

> **Hinweis:** Diese Integration ist kein offizielles Produkt des Bundesministeriums
> und ersetzt keine behördlichen Warnungen. Maßgeblich sind die Informationen der Behörden.

## Installation

### HACS (empfohlen)

1. HACS öffnen → **Integrationen** → Menü (⋮) → **Benutzerdefinierte Repositories**
2. `https://github.com/counter2555/ATStrahlenschutzIntegration` mit Kategorie **Integration** hinzufügen
3. „Strahlenschutz Österreich“ installieren und Home Assistant neu starten

### Manuell

Den Ordner `custom_components/at_strahlenschutz` in das Verzeichnis
`config/custom_components/` der Home Assistant Installation kopieren und neu starten.

## Einrichtung

**Einstellungen → Geräte & Dienste → Integration hinzufügen → „Strahlenschutz Österreich“**,
dann die gewünschten Messstellen auswählen.

## Beispiel-Automation

```yaml
automation:
  - alias: "Strahlenwarnung"
    triggers:
      - trigger: state
        entity_id: sensor.strahlenfruhwarnsystem_osterreich_hochste_stufe
        to: ["elevated", "warning", "alarm"]
    actions:
      - action: notify.notify
        data:
          title: "Erhöhte Strahlung in Österreich"
          message: >
            {{ state_attr(trigger.entity_id, 'station_name') }}:
            {{ states('sensor.strahlenfruhwarnsystem_osterreich_hochste_ortsdosisleistung') }} nSv/h
```

(Die Entity-IDs hängen von der Sprache bei der Einrichtung ab – bitte in Home Assistant nachsehen.)

## Datenquelle

Die Daten stammen aus dem öffentlichen Meldebild des Strahlenfrühwarnsystems
(`https://mb.strahlenschutz.gv.at/api/current` bzw. `/api/<Messstellennummer>`).
Die Integration fragt alle 10 Minuten ab.

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
```
