"""Validiert das ArchiMate-YAML-Modell gegen JSON-Schemas, Referenzen und Metamodell-Regeln."""

from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from loader import load_yaml
from metamodel import validate_relationship_semantics


def _load_validator(schema_path: Path) -> Draft202012Validator:
    with schema_path.open("r", encoding="utf-8") as f:
        schema = json.load(f)
    return Draft202012Validator(schema)


def validate_repository(repo_root: Path) -> list[str]:
    """Führt alle Prüfungen durch und gibt eine Liste gefundener Fehler zurück."""
    errors: list[str] = []
    schemas_dir = repo_root / "schemas"

    elements_validator = _load_validator(schemas_dir / "elements.schema.json")
    relationships_validator = _load_validator(schemas_dir / "relationships.schema.json")
    view_validator = _load_validator(schemas_dir / "view.schema.json")

    # 1. Elemente laden, Schema prüfen und ID-Eindeutigkeit sicherstellen
    elements_by_id: dict[str, dict] = {}
    elements_dir = repo_root / "model" / "elements"
    if not elements_dir.exists():
        errors.append(f"Element-Verzeichnis fehlt: {elements_dir}")
    else:
        for yaml_file in sorted(elements_dir.glob("*.yaml")):
            data = load_yaml(yaml_file)
            for err in elements_validator.iter_errors(data):
                loc = ".".join(str(p) for p in err.path) or "<root>"
                errors.append(f"[Schema] {yaml_file.relative_to(repo_root)} ({loc}): {err.message}")
            if isinstance(data, dict) and isinstance(data.get("elements"), list):
                for el in data["elements"]:
                    el_id = el.get("id")
                    if not el_id:
                        continue
                    if el_id in elements_by_id:
                        errors.append(
                            f"[Duplikat] Element-ID '{el_id}' ist mehrfach definiert "
                            f"(u. a. in {yaml_file.relative_to(repo_root)})."
                        )
                    else:
                        elements_by_id[el_id] = el

    # 2. Beziehungen prüfen (Schema, Referenzen, ArchiMate-Semantik)
    rel_file = repo_root / "model" / "relationships.yaml"
    if not rel_file.exists():
        errors.append(f"Beziehungsdatei fehlt: {rel_file}")
    else:
        rel_data = load_yaml(rel_file)
        for err in relationships_validator.iter_errors(rel_data):
            loc = ".".join(str(p) for p in err.path) or "<root>"
            errors.append(f"[Schema] {rel_file.relative_to(repo_root)} ({loc}): {err.message}")
        if isinstance(rel_data, dict) and isinstance(rel_data.get("relationships"), list):
            for idx, rel in enumerate(rel_data["relationships"]):
                src_id = rel.get("source")
                tgt_id = rel.get("target")
                rel_type = rel.get("type")
                if src_id not in elements_by_id:
                    errors.append(f"[Referenz] relationships[{idx}]: unbekannte source-ID '{src_id}'.")
                if tgt_id not in elements_by_id:
                    errors.append(f"[Referenz] relationships[{idx}]: unbekannte target-ID '{tgt_id}'.")
                if src_id in elements_by_id and tgt_id in elements_by_id and rel_type:
                    sem_errors = validate_relationship_semantics(
                        elements_by_id[src_id]["type"],
                        elements_by_id[tgt_id]["type"],
                        rel_type,
                    )
                    for s_err in sem_errors:
                        errors.append(
                            f"[ArchiMate-Regel] relationships[{idx}] ({src_id} -[{rel_type}]-> {tgt_id}): {s_err}"
                        )

    # 3. Views prüfen (Schema, eindeutige View-IDs, Element-Referenzen)
    views_dir = repo_root / "views"
    seen_view_ids: set[str] = set()
    if views_dir.exists():
        for yaml_file in sorted(views_dir.glob("*.yaml")):
            view_data = load_yaml(yaml_file)
            for err in view_validator.iter_errors(view_data):
                loc = ".".join(str(p) for p in err.path) or "<root>"
                errors.append(f"[Schema] {yaml_file.relative_to(repo_root)} ({loc}): {err.message}")
            if isinstance(view_data, dict):
                view_id = view_data.get("id")
                if view_id:
                    if view_id in seen_view_ids:
                        errors.append(f"[Duplikat] View-ID '{view_id}' ist mehrfach definiert.")
                    seen_view_ids.add(view_id)
                for el_id in view_data.get("elements", []):
                    if el_id not in elements_by_id:
                        errors.append(
                            f"[Referenz] {yaml_file.relative_to(repo_root)}: "
                            f"View '{view_id}' referenziert unbekanntes Element '{el_id}'."
                        )

    return errors
