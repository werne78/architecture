"""CLI-Einstiegspunkt für den ArchiMate Model-as-Code PoC.

Beispiele:
  python tools/cli.py validate
  python tools/cli.py generate-puml
  python tools/cli.py render --formats svg png --download-plantuml
  python tools/cli.py export-xml
  python tools/cli.py build --formats svg png --download-plantuml
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Ermöglicht direkten Aufruf via `python tools/cli.py` ohne PYTHONPATH-Konfiguration
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from export_exchange_xml import export_archimate_exchange_xml
from generate_puml import generate_all_puml
from loader import load_repository
from render import download_plantuml_jar, find_plantuml_jar, render_puml_files
from validate import validate_repository

REPO_ROOT = TOOLS_DIR.parent


def cmd_validate() -> int:
    errors = validate_repository(REPO_ROOT)
    if errors:
        print(f"Validierung fehlgeschlagen ({len(errors)} Fehler):")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("Validierung erfolgreich: Alle Schemas, Referenzen und ArchiMate-Regeln sind konsistent.")
    return 0


def cmd_generate_puml() -> list[Path]:
    repo = load_repository(REPO_ROOT)
    out_dir = REPO_ROOT / "generated" / "puml"
    files = generate_all_puml(repo, out_dir)
    print(f"{len(files)} PlantUML-Dateien erzeugt in {out_dir.relative_to(REPO_ROOT)}:")
    for f in files:
        print(f"  - {f.relative_to(REPO_ROOT)}")
    return files


def cmd_render(formats: list[str], plantuml_jar: Path | None, auto_download: bool) -> int:
    puml_dir = REPO_ROOT / "generated" / "puml"
    puml_files = sorted(puml_dir.glob("*.puml"))
    if not puml_files:
        puml_files = cmd_generate_puml()

    jar_path = find_plantuml_jar(REPO_ROOT, plantuml_jar)
    if not jar_path.exists() and auto_download:
        download_plantuml_jar(jar_path)

    rendered = render_puml_files(
        puml_files=puml_files,
        output_root=REPO_ROOT / "generated" / "diagrams",
        jar_path=jar_path,
        formats=formats,
    )
    print(f"{len(rendered)} Diagramme gerendert:")
    for f in rendered:
        print(f"  - {f.relative_to(REPO_ROOT)}")
    return 0


def cmd_export_xml() -> Path:
    repo = load_repository(REPO_ROOT)
    out_file = REPO_ROOT / "generated" / "export" / "archimate-model.xml"
    export_archimate_exchange_xml(repo, out_file)
    print(f"ArchiMate Open Exchange XML exportiert: {out_file.relative_to(REPO_ROOT)}")
    return out_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="ArchiMate Model-as-Code PoC CLI (Validierung, PlantUML, SVG/PNG, Open Exchange XML)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("validate", help="Prüft Schemas, Referenzen und ArchiMate-Metamodellregeln.")
    sub.add_parser("generate-puml", help="Generiert PlantUML-Dateien (.puml) für alle Views.")

    p_render = sub.add_parser("render", help="Rendert PlantUML-Views in SVG und/oder PNG.")
    p_render.add_argument("--formats", nargs="+", default=["svg", "png"], choices=["svg", "png"])
    p_render.add_argument("--plantuml-jar", type=Path, default=None)
    p_render.add_argument(
        "--download-plantuml",
        action="store_true",
        help="Lädt plantuml.jar automatisch nach tools/bin/plantuml.jar herunter, falls nicht vorhanden.",
    )

    sub.add_parser("export-xml", help="Exportiert das Modell als ArchiMate Open Exchange XML (z. B. für MID Innovator).")

    p_build = sub.add_parser("build", help="Führt validate, generate-puml, render und export-xml nacheinander aus.")
    p_build.add_argument("--formats", nargs="+", default=["svg", "png"], choices=["svg", "png"])
    p_build.add_argument("--plantuml-jar", type=Path, default=None)
    p_build.add_argument("--download-plantuml", action="store_true")
    p_build.add_argument("--skip-render", action="store_true", help="Überspringt das Java/PlantUML-Rendering.")

    args = parser.parse_args(argv)

    if args.command == "validate":
        return cmd_validate()
    if args.command == "generate-puml":
        cmd_generate_puml()
        return 0
    if args.command == "render":
        return cmd_render(args.formats, args.plantuml_jar, args.download_plantuml)
    if args.command == "export-xml":
        cmd_export_xml()
        return 0
    if args.command == "build":
        if cmd_validate() != 0:
            return 1
        cmd_generate_puml()
        if not args.skip_render:
            rc = cmd_render(args.formats, args.plantuml_jar, args.download_plantuml)
            if rc != 0:
                return rc
        cmd_export_xml()
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
