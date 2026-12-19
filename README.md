# ArchiMate Model-as-Code – Proof of Concept

Dieses Repository ist eine Beispielimplementierung (PoC) für eine **ArchiMate-3.2-Architekturdokumentation als Code**:

- **Single Source of Truth in Git**: Alle ArchiMate-Elemente, Beziehungen und Views liegen als menschenlesbare YAML-Dateien im Repository.
- **Automatische Validierung**: Prüfung auf JSON-Schema-Konformität, eindeutige IDs, referentielle Integrität und ArchiMate-3.2-Beziehungsregeln.
- **Diagrammerzeugung (SVG / PNG)**: Generierung standardkonformer ArchiMate-Diagramme über PlantUML (`!include <archimate/Archimate>`) mit integriertem Smetana-Layout (keine separate Graphviz-Installation erforderlich).
- **EAM-Import (MID Innovator / Archi)**: Export des Gesamtmodells im **Open Group ArchiMate Model Exchange File Format (XML)**.
- **CI/CD-ready**: Alle Schritte sind als einfache CLI-Befehle gekapselt und lassen sich bei Bedarf ohne Umbau in GitHub Actions integrieren (Vorlage unter [`docs/github-actions-template.yml`](docs/github-actions-template.yml)).

---

## Projektstruktur

```text
.
├── model/
│   ├── model.yaml                 # Metadaten des Gesamtmodells
│   ├── elements/
│   │   ├── business.yaml          # Business Layer Elemente
│   │   ├── application.yaml       # Application Layer Elemente
│   │   └── technology.yaml        # Technology Layer Elemente
│   └── relationships.yaml         # Beziehungen zwischen Elementen
├── views/
│   ├── layered-overview.yaml      # Schichtenübergreifende Sicht
│   ├── application-cooperation.yaml
│   └── technology-usage.yaml
├── schemas/                       # JSON-Schemas (Validierung & Editor-Autovervollständigung)
├── tools/
│   ├── cli.py                     # Einheitliches CLI
│   ├── validate.py                # Schema-, Referenz- & ArchiMate-Metamodell-Prüfung
│   ├── generate_puml.py           # YAML-Views -> PlantUML (.puml)
│   ├── render.py                  # PlantUML -> SVG / PNG
│   └── export_exchange_xml.py     # YAML-Modell -> ArchiMate Open Exchange XML
├── docs/
│   └── github-actions-template.yml # Optionale CI/CD-Vorlage (noch nicht aktiv)
└── generated/                     # Generierte Ausgaben (puml, diagrams/svg, diagrams/png, export)
```

---

## Editieren direkt auf GitHub & WYSIWYG-Optionen

Ein echter grafischer Drag-and-Drop-WYSIWYG-Editor für ArchiMate-YAML existiert auf GitHub nativ nicht. Mit der vorkonfigurierten Umgebung in diesem Repo stehen jedoch **drei praxisnahe Stufen** direkt im Browser zur Verfügung:

1. **GitHub Web-Editor (sofort, ohne Setup)**: YAML-Dateien unter `model/` und `views/` direkt im Browser bearbeiten und per Pull Request prüfen.
2. **GitHub Web IDE (`github.dev` – einfach `.` im Repo drücken)**: Nutzt `.vscode/settings.json` und die YAML-Schema-Zuordnung (`# yaml-language-server: $schema=...`) für Autovervollständigung erlaubter ArchiMate-Elementtypen und Inline-Fehlerprüfung direkt im Browser.
3. **GitHub Codespaces (Near-WYSIWYG Live-Preview)**: Über `.devcontainer/devcontainer.json` startet eine fertige Browser-Umgebung inkl. Python, Java und PlantUML-Extension. Änderungen an `model/` oder `views/` lassen sich per `python tools/cli.py build` sofort als SVG/PNG anzeigen oder in den generierten `.puml`-Dateien live neben dem Code rendern.

---

## Lokale Nutzung (PoC ausführen)

### Voraussetzungen
- **Python 3.10+**
- **Java 17+** (für das SVG/PNG-Rendering via PlantUML; Graphviz wird dank Smetana nicht benötigt)

### Einrichtung & Ausführen

```powershell
# 1. Virtuelle Umgebung erstellen & Abhängigkeiten installieren
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Kompletten Build ausführen (Validierung + PlantUML + SVG/PNG + Open Exchange XML)
python tools/cli.py build --formats svg png --download-plantuml
```

Einzelne Schritte bei Bedarf:

```powershell
python tools/cli.py validate
python tools/cli.py generate-puml
python tools/cli.py render --formats svg png --download-plantuml
python tools/cli.py export-xml
```

### Generierte Ergebnisse
- **PlantUML-Quellen**: `generated/puml/*.puml`
- **Diagramme (SVG & PNG)**: `generated/diagrams/svg/*.svg` und `generated/diagrams/png/*.png`
- **ArchiMate Open Exchange XML**: `generated/export/archimate-model.xml`

---

## Import in MID Innovator (EAM-Tool)

Der Befehl `python tools/cli.py export-xml` erzeugt `generated/export/archimate-model.xml` nach **The Open Group ArchiMate® Model Exchange File Format (3.x)**.

**Import-Schritte in MID Innovator:**
1. Ein Modell auf Basis der Modellvorlage **„Enterprise Architect for ArchiMate“** öffnen und das gewünschte Zielpaket im Modellbaum markieren.
2. Im Menüband **Import/Export → Import → ArchiMate®** wählen.
3. Die Datei `generated/export/archimate-model.xml` im Import-Wizard auswählen.
4. Optional die **Pre-Import-Validierung** ausführen und die Option zum automatischen Anlegen fehlender Stereotyp-Properties aktivieren (für benutzerdefinierte Properties wie `owner`, `lifecycle`, `criticality`, `domain`).
5. Import abschließen – Elemente werden entsprechend der `<organizations>`-Struktur sauber nach ArchiMate-Layern (Business, Application, Technology) angelegt, inklusive aller Beziehungen und Beschreibungen.

---

## Perspektivische Erweiterungen (noch nicht aktiviert)

- **GitHub Actions CI/CD**: Vorlage [`docs/github-actions-template.yml`](docs/github-actions-template.yml) nach `.github/workflows/archimate.yml` kopieren.
- **PDF-Dokumente**: Generierte SVGs/PNGs lassen sich direkt in **Pandoc**, **Typst**, **LaTeX** oder **AsciiDoc (Asciidoctor PDF)** einbetten.
- **Confluence-Upload**: Die generierten Diagramme (PNG/SVG) und Markdown-Seiten können später per **Confluence REST API** oder CLI-Tools (z. B. `mark`) automatisiert auf Confluence-Seiten publiziert werden.
