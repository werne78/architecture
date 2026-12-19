"""ArchiMate 3.2 Metamodell-Definitionen (Layer, Aspekte, PlantUML-Mapping, Semantikregeln)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ElementSpec:
    layer: str          # Motivation, Strategy, Business, Application, Technology, Other
    aspect: str         # ActiveStructure, Behavior, PassiveStructure, Motivation, Composite
    puml_macro: str     # Makro-Name in !include <archimate/Archimate>


ELEMENT_SPECS: dict[str, ElementSpec] = {
    # Motivation
    "Stakeholder": ElementSpec("Motivation", "Motivation", "Motivation_Stakeholder"),
    "Driver": ElementSpec("Motivation", "Motivation", "Motivation_Driver"),
    "Assessment": ElementSpec("Motivation", "Motivation", "Motivation_Assessment"),
    "Goal": ElementSpec("Motivation", "Motivation", "Motivation_Goal"),
    "Outcome": ElementSpec("Motivation", "Motivation", "Motivation_Outcome"),
    "Principle": ElementSpec("Motivation", "Motivation", "Motivation_Principle"),
    "Requirement": ElementSpec("Motivation", "Motivation", "Motivation_Requirement"),
    "Constraint": ElementSpec("Motivation", "Motivation", "Motivation_Constraint"),
    # Strategy
    "Resource": ElementSpec("Strategy", "ActiveStructure", "Strategy_Resource"),
    "Capability": ElementSpec("Strategy", "Behavior", "Strategy_Capability"),
    "ValueStream": ElementSpec("Strategy", "Behavior", "Strategy_ValueStream"),
    "CourseOfAction": ElementSpec("Strategy", "Behavior", "Strategy_CourseOfAction"),
    # Business
    "BusinessActor": ElementSpec("Business", "ActiveStructure", "Business_Actor"),
    "BusinessRole": ElementSpec("Business", "ActiveStructure", "Business_Role"),
    "BusinessCollaboration": ElementSpec("Business", "ActiveStructure", "Business_Collaboration"),
    "BusinessInterface": ElementSpec("Business", "ActiveStructure", "Business_Interface"),
    "BusinessProcess": ElementSpec("Business", "Behavior", "Business_Process"),
    "BusinessFunction": ElementSpec("Business", "Behavior", "Business_Function"),
    "BusinessInteraction": ElementSpec("Business", "Behavior", "Business_Interaction"),
    "BusinessEvent": ElementSpec("Business", "Behavior", "Business_Event"),
    "BusinessService": ElementSpec("Business", "Behavior", "Business_Service"),
    "BusinessObject": ElementSpec("Business", "PassiveStructure", "Business_Object"),
    "Contract": ElementSpec("Business", "PassiveStructure", "Business_Contract"),
    "Representation": ElementSpec("Business", "PassiveStructure", "Business_Representation"),
    "Product": ElementSpec("Business", "Composite", "Business_Product"),
    # Application
    "ApplicationComponent": ElementSpec("Application", "ActiveStructure", "Application_Component"),
    "ApplicationCollaboration": ElementSpec("Application", "ActiveStructure", "Application_Collaboration"),
    "ApplicationInterface": ElementSpec("Application", "ActiveStructure", "Application_Interface"),
    "ApplicationFunction": ElementSpec("Application", "Behavior", "Application_Function"),
    "ApplicationInteraction": ElementSpec("Application", "Behavior", "Application_Interaction"),
    "ApplicationProcess": ElementSpec("Application", "Behavior", "Application_Process"),
    "ApplicationEvent": ElementSpec("Application", "Behavior", "Application_Event"),
    "ApplicationService": ElementSpec("Application", "Behavior", "Application_Service"),
    "DataObject": ElementSpec("Application", "PassiveStructure", "Application_DataObject"),
    # Technology
    "Node": ElementSpec("Technology", "ActiveStructure", "Technology_Node"),
    "Device": ElementSpec("Technology", "ActiveStructure", "Technology_Device"),
    "SystemSoftware": ElementSpec("Technology", "ActiveStructure", "Technology_SystemSoftware"),
    "TechnologyCollaboration": ElementSpec("Technology", "ActiveStructure", "Technology_Collaboration"),
    "TechnologyInterface": ElementSpec("Technology", "ActiveStructure", "Technology_Interface"),
    "Path": ElementSpec("Technology", "ActiveStructure", "Technology_Path"),
    "CommunicationNetwork": ElementSpec("Technology", "ActiveStructure", "Technology_CommunicationNetwork"),
    "TechnologyFunction": ElementSpec("Technology", "Behavior", "Technology_Function"),
    "TechnologyProcess": ElementSpec("Technology", "Behavior", "Technology_Process"),
    "TechnologyInteraction": ElementSpec("Technology", "Behavior", "Technology_Interaction"),
    "TechnologyEvent": ElementSpec("Technology", "Behavior", "Technology_Event"),
    "TechnologyService": ElementSpec("Technology", "Behavior", "Technology_Service"),
    "Artifact": ElementSpec("Technology", "PassiveStructure", "Technology_Artifact"),
    # Other
    "Grouping": ElementSpec("Other", "Composite", "Grouping"),
    "Location": ElementSpec("Other", "Composite", "Location"),
}

RELATIONSHIP_PUML_MACROS: dict[str, str] = {
    "Composition": "Rel_Composition",
    "Aggregation": "Rel_Aggregation",
    "Assignment": "Rel_Assignment",
    "Realization": "Rel_Realization",
    "Serving": "Rel_Serving",
    "Access": "Rel_Access",
    "Influence": "Rel_Influence",
    "Triggering": "Rel_Triggering",
    "Flow": "Rel_Flow",
    "Specialization": "Rel_Specialization",
    "Association": "Rel_Association",
}

LAYER_ORDER: list[str] = [
    "Motivation",
    "Strategy",
    "Business",
    "Application",
    "Technology",
    "Other",
]

LAYER_LABELS_DE: dict[str, str] = {
    "Motivation": "Motivation Layer",
    "Strategy": "Strategy Layer",
    "Business": "Business Layer",
    "Application": "Application Layer",
    "Technology": "Technology Layer",
    "Other": "Sonstige Elemente",
}


def validate_relationship_semantics(
    source_type: str, target_type: str, rel_type: str
) -> list[str]:
    """Prüft wesentliche ArchiMate-3.2-Metamodellregeln für eine Beziehung.

    Gibt eine Liste von Fehlermeldungen zurück (leer = valide).
    """
    errors: list[str] = []
    src = ELEMENT_SPECS.get(source_type)
    tgt = ELEMENT_SPECS.get(target_type)
    if not src or not tgt:
        return errors  # Unbekannte Typen werden bereits durch das JSON-Schema abgefangen

    if rel_type == "Access":
        if tgt.aspect != "PassiveStructure":
            errors.append(
                f"Access-Beziehung erwartet ein PassiveStructure-Ziel "
                f"(z. B. BusinessObject, DataObject, Artifact), erhalten: {target_type}."
            )
        if src.aspect == "PassiveStructure":
            errors.append(
                f"Access-Beziehung darf nicht von einem PassiveStructure-Element "
                f"({source_type}) ausgehen."
            )

    elif rel_type == "Specialization":
        if source_type != target_type:
            errors.append(
                f"Specialization ist nur zwischen Elementen desselben Typs erlaubt "
                f"({source_type} -> {target_type})."
            )

    elif rel_type == "Assignment":
        valid_src = src.aspect == "ActiveStructure"
        valid_tgt = tgt.aspect in {"Behavior", "ActiveStructure"} or target_type == "Artifact"
        if not (valid_src and valid_tgt):
            errors.append(
                f"Assignment erwartet ActiveStructure als Quelle und Behavior/ActiveStructure/Artifact als Ziel "
                f"({source_type} -> {target_type})."
            )

    elif rel_type in {"Triggering", "Flow"}:
        if src.aspect == "PassiveStructure" or tgt.aspect == "PassiveStructure":
            errors.append(
                f"{rel_type}-Beziehung ist zwischen PassiveStructure-Elementen nicht zulässig "
                f"({source_type} -> {target_type})."
            )

    elif rel_type == "Serving":
        layer_rank = {"Technology": 1, "Application": 2, "Business": 3, "Strategy": 4}
        if src.layer in layer_rank and tgt.layer in layer_rank:
            if layer_rank[src.layer] > layer_rank[tgt.layer]:
                errors.append(
                    f"Serving-Beziehung zeigt entgegen der ArchiMate-Schichtenrichtung "
                    f"({src.layer}/{source_type} -> {tgt.layer}/{target_type})."
                )

    return errors
