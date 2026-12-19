"""Lädt das YAML-basierte ArchiMate-Modell und alle Views aus dem Repository."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ArchiMateRepository:
    root: Path
    model_meta: dict[str, Any]
    elements: dict[str, dict[str, Any]]
    element_sources: dict[str, Path]
    relationships: list[dict[str, Any]]
    views: dict[str, dict[str, Any]]
    view_sources: dict[str, Path]


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_repository(repo_root: Path) -> ArchiMateRepository:
    model_meta_path = repo_root / "model" / "model.yaml"
    model_meta = load_yaml(model_meta_path) if model_meta_path.exists() else {
        "id": "archimate_model",
        "name": "ArchiMate Model",
        "language": "de",
    }

    elements: dict[str, dict[str, Any]] = {}
    element_sources: dict[str, Path] = {}
    elements_dir = repo_root / "model" / "elements"
    if elements_dir.exists():
        for yaml_file in sorted(elements_dir.glob("*.yaml")):
            data = load_yaml(yaml_file) or {}
            for el in data.get("elements", []):
                el_id = el.get("id")
                if el_id:
                    elements[el_id] = el
                    element_sources[el_id] = yaml_file

    rel_path = repo_root / "model" / "relationships.yaml"
    relationships: list[dict[str, Any]] = []
    if rel_path.exists():
        rel_data = load_yaml(rel_path) or {}
        relationships = rel_data.get("relationships", [])

    views: dict[str, dict[str, Any]] = {}
    view_sources: dict[str, Path] = {}
    views_dir = repo_root / "views"
    if views_dir.exists():
        for yaml_file in sorted(views_dir.glob("*.yaml")):
            view_data = load_yaml(yaml_file) or {}
            view_id = view_data.get("id")
            if view_id:
                views[view_id] = view_data
                view_sources[view_id] = yaml_file

    return ArchiMateRepository(
        root=repo_root,
        model_meta=model_meta,
        elements=elements,
        element_sources=element_sources,
        relationships=relationships,
        views=views,
        view_sources=view_sources,
    )
