"""Exportiert das YAML-Modell in das Open Group ArchiMate Model Exchange File Format (XML).

Das erzeugte XML orientiert sich an der offiziellen ArchiMate 3.x Open Exchange Schema-Spezifikation
und eignet sich u. a. für den Import in MID Innovator (Enterprise Architect for ArchiMate) oder Archi.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

from loader import ArchiMateRepository
from metamodel import ELEMENT_SPECS, LAYER_LABELS_DE, LAYER_ORDER

ARCHIMATE_NS = "http://www.opengroup.org/xsd/archimate/3.0/"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
XML_NS = "http://www.w3.org/XML/1998/namespace"
SCHEMA_LOCATION = (
    "http://www.opengroup.org/xsd/archimate/3.0/ "
    "http://www.opengroup.org/xsd/archimate/3.1/archimate3_Diagram.xsd"
)


def _xml_id(prefix: str, raw_id: str) -> str:
    safe = "".join(ch if (ch.isalnum() or ch in {"-", "_"}) else "_" for ch in raw_id)
    return f"id-{prefix}-{safe}"


def _sub_lang_text(parent: ET.Element, tag: str, text: str, lang: str) -> ET.Element:
    elem = ET.SubElement(parent, tag)
    elem.set(f"{{{XML_NS}}}lang", lang)
    elem.text = text
    return elem


def export_archimate_exchange_xml(repo: ArchiMateRepository, output_file: Path) -> Path:
    ET.register_namespace("", ARCHIMATE_NS)
    ET.register_namespace("xsi", XSI_NS)

    lang = repo.model_meta.get("language", "de")
    model_id = _xml_id("model", repo.model_meta.get("id", "archimate_model"))

    root = ET.Element(
        f"{{{ARCHIMATE_NS}}}model",
        {
            "identifier": model_id,
            f"{{{XSI_NS}}}schemaLocation": SCHEMA_LOCATION,
        },
    )

    _sub_lang_text(root, "name", repo.model_meta.get("name", "ArchiMate Model"), lang)
    if repo.model_meta.get("description"):
        _sub_lang_text(root, "documentation", repo.model_meta["description"].strip(), lang)

    # Property-Definitionen einsammeln
    prop_keys: list[str] = sorted(
        {
            key
            for el in repo.elements.values()
            for key in (el.get("properties") or {}).keys()
        }
    )
    prop_id_map = {key: _xml_id("propdef", key) for key in prop_keys}

    # 1. Elemente
    elements_el = ET.SubElement(root, "elements")
    elements_by_layer: dict[str, list[str]] = defaultdict(list)

    for el_id, el in sorted(repo.elements.items()):
        xml_el_id = _xml_id("el", el_id)
        layer = ELEMENT_SPECS[el["type"]].layer
        elements_by_layer[layer].append(xml_el_id)

        elem_node = ET.SubElement(
            elements_el,
            "element",
            {
                "identifier": xml_el_id,
                f"{{{XSI_NS}}}type": el["type"],
            },
        )
        _sub_lang_text(elem_node, "name", el["name"], lang)
        if el.get("description"):
            _sub_lang_text(elem_node, "documentation", el["description"].strip(), lang)

        props = el.get("properties") or {}
        if props:
            props_node = ET.SubElement(elem_node, "properties")
            for k, v in sorted(props.items()):
                prop_node = ET.SubElement(
                    props_node,
                    "property",
                    {"propertyDefinitionRef": prop_id_map[k]},
                )
                _sub_lang_text(prop_node, "value", str(v), lang)

    # 2. Beziehungen
    rels_el = ET.SubElement(root, "relationships")
    rel_xml_ids: list[str] = []

    for idx, rel in enumerate(repo.relationships):
        raw_rel_id = rel.get("id") or f"{rel['source']}_{rel['type'].lower()}_{rel['target']}_{idx}"
        xml_rel_id = _xml_id("rel", raw_rel_id)
        rel_xml_ids.append(xml_rel_id)

        attrs = {
            "identifier": xml_rel_id,
            "source": _xml_id("el", rel["source"]),
            "target": _xml_id("el", rel["target"]),
            f"{{{XSI_NS}}}type": rel["type"],
        }
        if rel["type"] == "Access" and rel.get("accessType"):
            attrs["accessType"] = rel["accessType"]

        rel_node = ET.SubElement(rels_el, "relationship", attrs)
        if rel.get("label"):
            _sub_lang_text(rel_node, "name", rel["label"], lang)
        if rel.get("description"):
            _sub_lang_text(rel_node, "documentation", rel["description"].strip(), lang)

    # 3. Organizations (Paketstruktur nach ArchiMate-Layer für sauberen Import in Innovator)
    orgs_el = ET.SubElement(root, "organizations")
    for layer in LAYER_ORDER:
        layer_el_ids = elements_by_layer.get(layer)
        if not layer_el_ids:
            continue
        folder = ET.SubElement(orgs_el, "item")
        _sub_lang_text(folder, "label", LAYER_LABELS_DE.get(layer, layer), lang)
        for xml_el_id in layer_el_ids:
            ET.SubElement(folder, "item", {"identifierRef": xml_el_id})

    if rel_xml_ids:
        rel_folder = ET.SubElement(orgs_el, "item")
        _sub_lang_text(rel_folder, "label", "Beziehungen", lang)
        for xml_rel_id in rel_xml_ids:
            ET.SubElement(rel_folder, "item", {"identifierRef": xml_rel_id})

    # 4. PropertyDefinitions
    if prop_keys:
        prop_defs_el = ET.SubElement(root, "propertyDefinitions")
        for key in prop_keys:
            pd_node = ET.SubElement(
                prop_defs_el,
                "propertyDefinition",
                {"identifier": prop_id_map[key], "type": "string"},
            )
            _sub_lang_text(pd_node, "name", key, lang)

    # Formatieren & schreiben
    ET.indent(root, space="  ")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(root)
    tree.write(output_file, encoding="utf-8", xml_declaration=True)
    return output_file
