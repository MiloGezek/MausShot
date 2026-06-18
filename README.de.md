# MausShot

> Englische Version (Hauptdokument): [README.md](README.md)

Kleines Windows-Tool, das Screenshots über eine Maus-Daumentaste auslöst: Taste
halten, mit der Maus ein Rechteck aufziehen, fertig. Das Bild liegt anschließend
in der Zwischenablage und als PNG-Datei vor. Im Prinzip wie das
Windows-Snipping-Tool, nur ausgelöst über die Vor-/Zurück-Tasten der Maus statt
über eine Tastenkombination.

## Warum es das gibt

Meine Maus hat drei Daumentasten: Vor, Zurück und eine mittlere, die bei mir
nichts gemacht hat. Eigentlich wollte ich die mittlere Taste für Screenshots
nutzen. Beim Ausprobieren kam heraus: Diese Taste sendet im Auslieferungszustand
gar kein Signal an Windows (auch nicht auf HID-Ebene). Ohne passende
Hersteller-Software ist da nichts abzufangen.

Also löst MausShot über die ohnehin funktionierenden Vor-/Zurück-Tasten aus:
kurzes Tippen bleibt normale Navigation, langes Halten startet einen Screenshot.
So brauche ich keine Zusatztreiber und muss keine Taste fest umbelegen.

## Was es kann

- **Einzel-Screenshot:** Vor-Taste (X2) halten, Bereich aufziehen, ab in
  Zwischenablage und als PNG.
- **Sammel-Modus:** Zurück-Taste (X1) halten. Das Auswahlfenster bleibt offen,
  du ziehst nacheinander mehrere Bereiche auf (nummeriert, mit Zähler). Erneut
  halten oder Rechtsklick setzt alle untereinander zu einem Bild zusammen.
- **Navigation bleibt erhalten:** ein kurzer Tastendruck wird als echter Klick
  nachgesendet, Vor/Zurück funktionieren also weiter.
- **Mehrere Monitore und HiDPI:** Aufnahme über den gesamten virtuellen Desktop,
  pixelgenau.
- **Tray-Icon:** zeigt aktiv/pausiert, lässt sich umschalten; Ordner öffnen,
  beenden.
- **Zwischenablage und Datei:** jedes Ergebnis liegt sofort in der Zwischenablage
  und als Datei unter `Bilder\MausShot\`.
- **Autostart** optional einrichtbar.

## Was es bewusst nicht ist

- Kein Bild-Editor: keine Pfeile, Texte oder Unkenntlichmachung.
- Kein Cloud-Dienst: nichts wird hochgeladen, kein Konto, keine Telemetrie.
- Kein OCR, keine Scroll-Aufnahme, kein Video.
- Nicht plattformübergreifend: es nutzt Windows-APIs und läuft nur unter Windows.
- Kein Ersatz für ausgewachsene Werkzeuge wie ShareX. Eher ein fokussiertes
  Helferlein für genau diesen einen Handgriff.

## Screenshots

Folgen. Sinnvoll sind das Auswahl-Overlay und das Tray-Menü; Platz dafür ist
unter `docs/`.

## Voraussetzungen

- Windows 10 oder 11
- Python 3.10 oder neuer (entwickelt und getestet mit 3.13)
- Eine Maus mit Vor-/Zurück-Daumentasten, die als Standard-Maustasten **X1/X2**
  senden (das tun die meisten). Tasten, die ausschließlich über
  Hersteller-Software belegt werden und sonst nichts senden, kann MausShot nicht
  verwenden (siehe „Warum es das gibt").

## Installation

```powershell
git clone https://github.com/MiloGezek/MausShot.git
cd MausShot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Start und Nutzung

Starten:

```powershell
.\.venv\Scripts\python.exe mausshot.py
```

Oder per `start_mausshot.bat`. Das startet fensterlos, nur mit Tray-Icon.
Beenden über das Tray-Menü oder `stop_mausshot.bat`.

Bedienung:

| Aktion | Ergebnis |
|--------|----------|
| Vor-Taste (X2) ~0,4 s halten | Einzel-Screenshot: Rechteck aufziehen, ab in Zwischenablage und als Datei |
| Zurück-Taste (X1) ~0,4 s halten | Sammel-Modus: mehrere Ausschnitte; erneut halten oder Rechtsklick setzt alle zu einem Bild zusammen |
| Kurzer Tastendruck | normale Vor-/Zurück-Navigation |
| ESC oder Rechtsklick (Einzel) | Auswahl abbrechen |
| Tray-Icon Rechtsklick | Aktiv/Pausiert, Sprache, Ordner öffnen, Beenden |

Während des Ziehens zeigt eine kleine Einblendung Größe und Position des
Ausschnitts an; nach dem Speichern erscheint kurz eine Bestätigung.

### Autostart

Für einen automatischen Start bei der Anmeldung eine Verknüpfung auf
`pythonw.exe` mit dem Argument `mausshot.py` in den Autostart-Ordner legen
(`shell:startup`). `pythonw.exe` (statt `python.exe`) sorgt dafür, dass kein
Konsolenfenster aufgeht. Es läuft immer nur eine Instanz gleichzeitig.

## Konfiguration

Die Einstellungen stehen oben in `mausshot.py` im Block `EINSTELLUNGEN`:

| Konstante | Bedeutung |
|-----------|-----------|
| `SINGLE_BUTTON` | Taste für Einzel-Screenshot: `"x2"`=Vor, `"x1"`=Zurück, `None`=aus |
| `BATCH_BUTTON` | Taste für Sammel-Modus: `"x1"`=Zurück, `"x2"`=Vor, `None`=aus |
| `LONG_PRESS_MS` | Haltedauer in ms, ab der ausgelöst wird (Standard 400) |
| `SAVE_DIR` | Zielordner der Screenshots |
| `DIM` | Abdunklung des eingefrorenen Bildes (0.0 bis 1.0) |
| `COMBINE_GAP` | Abstand (px) zwischen Bildern im kombinierten Sammel-Bild |
| `LANGUAGE` | Oberflächensprache: `"de"` oder `"en"` (auch zur Laufzeit im Tray umschaltbar) |

Eine separate Konfigurationsdatei gibt es bewusst nicht. Für ein Tool dieser
Größe sind ein paar Konstanten im Skript übersichtlicher.

Die Oberfläche startet in der Sprache aus `LANGUAGE` und lässt sich jederzeit
über das Tray-Menü umschalten (Sprache / Language).

## Beispiele

- **Schnell etwas in einen Chat einfügen:** Vor-Taste halten, Ausschnitt ziehen,
  im Chat Strg+V.
- **Mehrere Stellen zusammenfassen:** Zurück-Taste halten, nacheinander drei
  Bereiche aufziehen, Zurück-Taste erneut halten. Ergebnis ist ein Bild mit allen
  drei Bereichen untereinander, direkt in der Zwischenablage.

## Diagnose-Werkzeuge (optional)

Unter `tools/` liegen zwei kleine Skripte, mit denen sich prüfen lässt, welche
Signale eine Maustaste überhaupt sendet:

- `tools/detect_button.py`: zeigt Maus- und Tastatur-Ereignisse (über `pynput`).
- `tools/detect_raw.py`: liest rohe HID-/Raw-Input-Reports (über `ctypes`).

Praktisch, wenn eine Taste „nichts macht" und man wissen will, ob sie ein
Standard-Signal, einen Tastencode oder tatsächlich gar nichts sendet.

## Bekannte Einschränkungen

- Nur Windows.
- Funktioniert nur mit Tasten, die als X1/X2 senden. Tasten, die ausschließlich
  über Hersteller-Software belegt werden, sendet die Maus sonst nicht, und die
  kann MausShot nicht abfangen.
- Das Auswahl-Overlay dunkelt über ein Stipple-Muster ab (kein echter
  Alpha-Schleier); funktional, optisch etwas grob.
- Unter Windows 11 landet das Tray-Icon anfangs oft im Überlauf hinter dem
  Pfeil `^`.
- Keine automatisierten Tests für die GUI- und Hook-Teile (siehe unten).

## Tests

Für die reinen Hilfsfunktionen gibt es ein paar Unit-Tests:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Die GUI- und Maus-Hook-Teile (Overlay, globaler Hook, Zwischenablage) lassen
sich nicht sinnvoll automatisiert testen und werden von Hand geprüft.

## Roadmap

Nichts davon ist versprochen, eher eine Liste, was als Nächstes sinnvoll wäre:

- Ausschnitte wahlweise nebeneinander statt untereinander zusammensetzen
- Schnellaufnahme ohne Auswahl (ganzer Bildschirm oder aktives Fenster)
- Optionale Konfigurationsdatei statt Konstanten im Skript
- Eigenständige `.exe` (PyInstaller), damit kein Python nötig ist

## Mitwirken

Siehe [CONTRIBUTING.md](CONTRIBUTING.md). Fehler und Ideen gern über die
GitHub-Issues.

## Lizenz

MIT, siehe [LICENSE](LICENSE).

## Kontakt

Fragen, Fehler, Ideen: am besten als Issue im GitHub-Repository.
