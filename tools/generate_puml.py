"""Generiert PlantUML-Dateien (.puml) im ArchiMate-Standard aus den YAML-Views."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from loader import ArchiMateRepository
from metamodel import (
    ELEMENT_SPECS,
    LAYER_LABELS_DE,
    LAYER_ORDER,
    RELATIONSHIP_PUML_MACROS,
)


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', "'").replace("\n", "\\n")


def _puml_id(raw_id: str) -> str:
    return raw_id.replace("-", "_")


def render_view_to_puml(repo: ArchiMateRepository, view: dict) -> str:
    lines: list[str] = [
        "@startuml",
        "!pragma layout smetana",
        "!include <archimate/Archimate>",
        "",
        "skinparam BackgroundColor #FFFFFF",
        "skinparam defaultFontName Arial",
        "skinparam shadowing false",
        "skinparam wrapWidth 200",
    ]

    if view.get("direction") == "left-to-right":
        lines.append("left to right direction")
    else:
        lines.append("top to bottom direction")

    lines.append("")
    lines.append(f'title {_escape(view["name"])}')
    if view.get("description"):
        lines.append(f'caption {_escape(view["description"])}')
    lines.append("")

    view_element_ids: list[str] = view["elements"]
    view_element_set = set(view_element_ids)
    group_by_layer = bool(view.get("group_by_layer", False))

    if group_by_layer:
        by_layer: dict[str, list[dict]] = defaultdict(list)
        for el_id in view_element_ids:
            el = repo.elements[el_id]
            layer = ELEMENT_SPECS[el["type"]].layer
            by_layer[layer].append(el)

        for layer in LAYER_ORDER:
            layer_elements = by_layer.get(layer)
            if not layer_elements:
                continue
            layer_label = LAYER_LABELS_DE.get(layer, layer)
            lines.append(f'rectangle "{_escape(layer_label)}" as layer_{layer.lower()} {{')
            for el in layer_elements:
                macro = ELEMENT_SPECS[el["type"]].puml_macro
                lines.append(f'  {macro}({_puml_id(el["id"])}, "{_escape(el["name"])}")')
            lines.append("}")
            lines.append("")
    else:
        for el_id in view_element_ids:
            el = repo.elements[el_id]
            macro = ELEMENT_SPECS[el["type"]].puml_macro
            lines.append(f'{macro}({_puml_id(el["id"])}, "{_escape(el["name"])}")')
        lines.append("")

    allowed_rel_types = set(view["relationship_types"]) if view.get("relationship_types") else None
    layer_index = {layer: idx for idx, layer in enumerate(LAYER_ORDER)}
    lines.append("' Beziehungen")
    for rel in repo.relationships:
        src = rel["source"]
        tgt = rel["target"]
        rel_type = rel["type"]
        if src not in view_element_set or tgt not in view_element_set:
            continue
        if allowed_rel_types is not None and rel_type not in allowed_rel_types:
            continue
        macro = RELATIONSHIP_PUML_MACROS[rel_type]
        if group_by_layer and view.get("direction", "top-to-bottom") == "top-to-bottom":
            src_layer = ELEMENT_SPECS[repo.elements[src]["type"]].layer
            tgt_layer = ELEMENT_SPECS[repo.elements[tgt]["type"]].layer
            # In klassischen ArchiMate-Layered-Views liegt Business oben und Technology unten:
            # Pfeile von tieferen Schichten nach oben nutzen die _Up-Variante.
            if layer_index.get(src_layer, 99) > layer_index.get(tgt_layer, 99):
                macro = f"{macro}_Up"
        label = _escape(rel.get("label", ""))
        lines.append(f'{macro}({_puml_id(src)}, {_puml_id(tgt)}, "{label}")')

    lines.append("")
    lines.append("@enduml")
    lines.append("")
    return "\n".join(lines)


def generate_all_puml(repo: ArchiMateRepository, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    for view_id, view in sorted(repo.views.items()):
        puml_content = render_view_to_puml(repo, view)
        out_path = output_dir / f"{view_id}.puml"
        out_path.write_text(puml_content, encoding="utf-8")
        generated.append(out_path)
    return generated
