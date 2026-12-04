# Strahlenschutz Österreich (inoffiziell) – Home Assistant Integration

> [!IMPORTANT]
> **Inoffizielles Projekt.** Diese Integration ist kein Angebot des Bundesministeriums für
> Land- und Forstwirtschaft, Klima- und Umweltschutz, Regionen und Wasserwirtschaft (BMLUK)
> oder einer anderen Behörde und steht mit diesen in keiner Verbindung.
>
> **Kein Warnsystem.** Die Integration kann verspätete, fehlende oder falsche Werte anzeigen.
> Verlasse dich im Ernstfall nicht auf sie: Maßgeblich sind ausschließlich die Informationen
> und Anweisungen der Behörden (z. B. Radio, Fernsehen, AT-Alert).

Diese Custom Integration bringt die Messwerte des **österreichischen Strahlenfrühwarnsystems**
([Meldebild – mb.strahlenschutz.gv.at](https://mb.strahlenschutz.gv.at/)) nach Home Assistant.
Die Daten stammen vom BMLUK.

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

Die Stufen sind aus der Farbskala des Meldebilds abgeleitet und **keine offiziellen
Warnstufen** der Behörden.

Der natürliche Hintergrund liegt in Österreich je nach Ort typischerweise zwischen
etwa 60 und 200 nSv/h.

## Installation

### Marketplace (Home Assistant 2026.11 und neuer, empfohlen)

Seit Home Assistant 2026.11 ersetzt der eingebaute
[Marketplace](https://www.home-assistant.io/integrations/marketplace) HACS. Die Integration
steht (noch) nicht im Katalog und wird deshalb über einen Link hinzugefügt:

1. **Einstellungen → Marketplace** öffnen (nur für Administratoren) und beim ersten Mal den
   Hinweis zu Community-Inhalten akzeptieren.
2. Oben rechts **Add from link** wählen.
3. Als GitHub-Link `counter2555/ATStrahlenschutzIntegration` eintragen und **Add** wählen.
4. Falls noch nicht geschehen, **GitHub verbinden**. Für Repositories außerhalb des Katalogs
   ist das nötig. Home Assistant zeigt einen Code und einen Link zu GitHub; dort den Code
   eingeben und bestätigen. Die Verbindung gewährt keinen Zugriff auf private Repositories
   und keine Schreibrechte.
5. Das Repository in der Liste öffnen, **Install** wählen und die Version bestätigen.
6. Meist öffnet sich danach direkt die Einrichtung. Ist ein Neustart nötig, erinnert ein
   Hinweis unter **Einstellungen → System → Reparaturen** daran.

Updates erscheinen anschließend unter **Einstellungen → Updates**. Für Repositories, die über
einen Link hinzugefügt wurden, prüft der Marketplace etwa alle 48 Stunden.

Wer die Integration bereits über HACS installiert hatte, muss nichts tun: Beim Update auf
2026.11 übernimmt der Marketplace alle HACS-Installationen automatisch.

### HACS (Home Assistant vor 2026.11)

1. HACS öffnen → Menü (⋮) → **Benutzerdefinierte Repositories**
2. `https://github.com/counter2555/ATStrahlenschutzIntegration` mit Typ **Integration** hinzufügen
3. „Strahlenschutz Österreich“ herunterladen und Home Assistant neu starten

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

Die Daten stammen aus dem öffentlichen Meldebild des Strahlenfrühwarnsystems des BMLUK
(`https://mb.strahlenschutz.gv.at/api/current` bzw. `/api/<Messstellennummer>`).
Diese Schnittstelle ist nicht offiziell dokumentiert und kann sich jederzeit ändern.

Rücksicht auf den Betreiber:

- Die Integration fragt nur alle **15 Minuten** ab (die Werte werden stündlich veröffentlicht).
- Die Station-Details (Seehöhe) werden nur einmal beim Start geladen.
- Alle Anfragen tragen einen eindeutigen User-Agent
  (`ha-at-strahlenschutz/<Version> (+https://github.com/counter2555/ATStrahlenschutzIntegration)`),
  damit der Betreiber erkennen kann, woher sie kommen.

## Lizenz

Der **Code** dieser Integration steht unter der [MIT-Lizenz](LICENSE).

Die MIT-Lizenz gilt **nicht für die Messdaten**. Diese stammen vom österreichischen
Strahlenfrühwarnsystem (BMLUK); für sie gelten die Bedingungen des Betreibers. Die Integration
ruft die Daten nur ab und zeigt sie an, sie enthält oder verbreitet selbst keine Messdaten.
Namen, Logos und Marken von Behörden werden nicht verwendet.

Für Fehler oder Ausfälle der Daten oder der Integration wird keine Haftung übernommen
(siehe Lizenz).

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
```
