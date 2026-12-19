"""Rendert generierte PlantUML-Dateien (.puml) lokal mit Java + plantuml.jar in SVG und/oder PNG."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import urllib.request

DEFAULT_PLANTUML_VERSION = "1.2025.2"
DEFAULT_PLANTUML_URL = (
    f"https://github.com/plantuml/plantuml/releases/download/"
    f"v{DEFAULT_PLANTUML_VERSION}/plantuml-{DEFAULT_PLANTUML_VERSION}.jar"
)


def find_plantuml_jar(repo_root: Path, explicit_jar: Path | None = None) -> Path:
    if explicit_jar:
        return explicit_jar
    env_jar = os.environ.get("PLANTUML_JAR")
    if env_jar:
        return Path(env_jar)
    return repo_root / "tools" / "bin" / "plantuml.jar"


def download_plantuml_jar(target_path: Path, url: str = DEFAULT_PLANTUML_URL) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Lade PlantUML herunter: {url} -> {target_path}")
    urllib.request.urlretrieve(url, target_path)
    return target_path


def render_puml_files(
    puml_files: list[Path],
    output_root: Path,
    jar_path: Path,
    formats: list[str],
) -> list[Path]:
    if not puml_files:
        return []

    if not shutil.which("java"):
        raise RuntimeError(
            "Java ('java') wurde nicht im PATH gefunden. Bitte Java (JRE/JDK 17+) installieren."
        )

    if not jar_path.exists():
        raise FileNotFoundError(
            f"plantuml.jar nicht gefunden unter: {jar_path}\n"
            f"Hinweis: Mit '--download-plantuml' automatisch laden oder Umgebungsvariable PLANTUML_JAR setzen."
        )

    rendered: list[Path] = []
    for fmt in formats:
        fmt_lower = fmt.lower()
        if fmt_lower not in {"svg", "png"}:
            raise ValueError(f"Nicht unterstütztes Zielformat: {fmt}. Erlaubt: svg, png")

        fmt_dir = output_root / fmt_lower
        fmt_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            "java",
            "-Djava.awt.headless=true",
            "-jar",
            str(jar_path),
            f"-t{fmt_lower}",
            "-charset",
            "UTF-8",
            "-o",
            str(fmt_dir.resolve()),
            *[str(p.resolve()) for p in puml_files],
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(
                f"PlantUML-Rendering ({fmt_lower}) fehlgeschlagen (Exit {result.returncode}):\n"
                f"{result.stderr or result.stdout}"
            )

        for puml_file in puml_files:
            out_file = fmt_dir / f"{puml_file.stem}.{fmt_lower}"
            if out_file.exists():
                rendered.append(out_file)

    return rendered
