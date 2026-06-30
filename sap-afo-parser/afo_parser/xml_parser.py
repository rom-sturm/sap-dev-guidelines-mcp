from __future__ import annotations

import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from .extractor import extract_custom_xml_bytes, extract_sheet_names
from .models import (
    Component,
    ConnectionInfo,
    DataSource,
    QueryDefinition,
    Variable,
    WorkbookData,
)
from .namespace_resolver import build_ns_dict, detect_namespace, is_afo_workbook


def _local(tag: str) -> str:
    """Strip namespace URI from a fully-qualified tag: '{uri}LocalName' → 'LocalName'."""
    return tag.split("}")[-1] if "}" in tag else tag


def _text(elem: ET.Element | None) -> str | None:
    if elem is None:
        return None
    t = (elem.text or "").strip()
    return t or None


def _attr(elem: ET.Element, *names: str) -> str | None:
    for n in names:
        v = elem.get(n)
        if v is not None:
            return v.strip() or None
        # namespace-stripped attribute fallback
        for k, val in elem.attrib.items():
            if _local(k).lower() == n.lower():
                return val.strip() or None
    return None


def _find(elem: ET.Element, local_name: str, ns: dict[str, str]) -> ET.Element | None:
    """Try namespaced find first; fall back to local-name iteration."""
    prefix = next(iter(ns))
    result = elem.find(f"{prefix}:{local_name}", ns)
    if result is not None:
        return result
    for child in elem.iter():
        if _local(child.tag) == local_name:
            return child
    return None


def _findall(elem: ET.Element, local_name: str, ns: dict[str, str]) -> list[ET.Element]:
    prefix = next(iter(ns))
    results = elem.findall(f"{prefix}:{local_name}", ns)
    if results:
        return results
    return [child for child in elem.iter() if _local(child.tag) == local_name and child is not elem]


def _parse_variable(elem: ET.Element, ns: dict[str, str]) -> Variable:
    return Variable(
        name=_attr(elem, "name", "Name") or "",
        technical_name=_attr(elem, "technicalName", "TechnicalName"),
        variable_type=_attr(elem, "type", "variableType", "VariableType"),
        processing_type=_attr(elem, "processingType", "ProcessingType"),
        default_value=_text(_find(elem, "DefaultValue", ns)) or _attr(elem, "defaultValue"),
        is_mandatory=(_attr(elem, "mandatory", "isMandatory") or "").lower() in ("true", "1", "x"),
    )


def _parse_query(elem: ET.Element, ns: dict[str, str]) -> QueryDefinition:
    # Use explicit is-not-None checks — ET elements are falsy when childless
    mdx_elem = _find(elem, "MDXStatement", ns)
    if mdx_elem is None:
        mdx_elem = _find(elem, "Mdx", ns)
    if mdx_elem is None:
        mdx_elem = _find(elem, "QueryText", ns)
    mdx = _text(mdx_elem)

    rows: list[str] = []
    cols: list[str] = []
    filters: list[str] = []

    axes_elem = _find(elem, "Axes", ns)
    if axes_elem is not None:
        for axis in _findall(axes_elem, "Axis", ns):
            axis_type = _attr(axis, "type", "axisType") or ""
            dims = [_attr(d, "name", "Name") or "" for d in _findall(axis, "Dimension", ns)]
            dims = [d for d in dims if d]
            if "ROW" in axis_type.upper():
                rows = dims
            elif "COL" in axis_type.upper() or "COLUMN" in axis_type.upper():
                cols = dims
            elif "FILTER" in axis_type.upper() or "SLICER" in axis_type.upper():
                filters = dims

    variables = [_parse_variable(v, ns) for v in _findall(elem, "Variable", ns)]

    return QueryDefinition(
        name=_attr(elem, "name", "Name", "queryName") or "",
        description=_text(_find(elem, "Description", ns)) or _attr(elem, "description"),
        mdx_statement=mdx,
        data_source_ref=_attr(elem, "dataSource", "DataSource", "dataSourceRef"),
        variables=variables,
        row_dimensions=rows,
        col_dimensions=cols,
        filters=filters,
    )


def _parse_connection(elem: ET.Element, ns: dict[str, str]) -> ConnectionInfo:
    return ConnectionInfo(
        system=_text(_find(elem, "System", ns)) or _attr(elem, "system"),
        client=_text(_find(elem, "Client", ns)) or _attr(elem, "client"),
        data_provider=_text(_find(elem, "DataProvider", ns)) or _attr(elem, "dataProvider"),
        logon_group=_text(_find(elem, "LogonGroup", ns)) or _attr(elem, "logonGroup"),
        message_server=_text(_find(elem, "MessageServer", ns)) or _attr(elem, "messageServer"),
        language=_text(_find(elem, "Language", ns)) or _attr(elem, "language"),
    )


def _parse_data_source(elem: ET.Element, ns: dict[str, str]) -> DataSource:
    ds_id = _attr(elem, "id", "Id", "dataSourceId") or ""
    ds_name = _attr(elem, "name", "Name")

    conn_elem = _find(elem, "Connection", ns)
    conn = _parse_connection(conn_elem, ns) if conn_elem is not None else None

    system = (conn.system if conn else None) or _attr(elem, "system", "System")
    client = (conn.client if conn else None) or _attr(elem, "client", "Client")
    data_provider = (conn.data_provider if conn else None) or _attr(elem, "dataProvider", "DataProvider", "infoprovider")

    queries: list[QueryDefinition] = []
    for q_container_tag in ("Queries", "QueryCollection"):
        container = _find(elem, q_container_tag, ns)
        if container is not None:
            queries = [_parse_query(q, ns) for q in _findall(container, "Query", ns)]
            break
    if not queries:
        queries = [_parse_query(q, ns) for q in _findall(elem, "Query", ns)]

    return DataSource(
        id=ds_id,
        name=ds_name,
        system=system,
        client=client,
        data_provider=data_provider,
        connection_info=conn,
        queries=queries,
    )


def _parse_component(elem: ET.Element, ns: dict[str, str]) -> Component:
    return Component(
        id=_attr(elem, "id", "Id", "componentId") or "",
        name=_attr(elem, "name", "Name"),
        component_type=_attr(elem, "type", "componentType", "Type"),
        data_source_ref=_attr(elem, "dataSource", "DataSource", "dataSourceRef"),
        sheet_name=_attr(elem, "sheet", "Sheet", "sheetName"),
    )


def parse_custom_xml_part(
    xml_bytes: bytes,
    part_name: str,
) -> tuple[list[DataSource], list[Component], list[str], str]:
    """Parse one customXml item.

    Returns (data_sources, components, parse_errors, namespace_version).
    """
    uri, version = detect_namespace(xml_bytes)
    if uri is None:
        return [], [], [], "unknown"

    ns = build_ns_dict(uri)
    errors: list[str] = []
    data_sources: list[DataSource] = []
    components: list[Component] = []

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        return [], [], [f"{part_name}: XML parse error — {exc}"], version

    for container_tag in ("DataSources", "DataSourceCollection"):
        container = _find(root, container_tag, ns)
        if container is not None:
            for ds_elem in _findall(container, "DataSource", ns):
                try:
                    data_sources.append(_parse_data_source(ds_elem, ns))
                except Exception as exc:
                    errors.append(f"{part_name}: DataSource parse error — {exc}")
            break

    if not data_sources:
        for ds_elem in _findall(root, "DataSource", ns):
            try:
                data_sources.append(_parse_data_source(ds_elem, ns))
            except Exception as exc:
                errors.append(f"{part_name}: DataSource parse error — {exc}")

    for comp_container_tag in ("Components", "ComponentCollection"):
        container = _find(root, comp_container_tag, ns)
        if container is not None:
            for c_elem in _findall(container, "Component", ns):
                try:
                    components.append(_parse_component(c_elem, ns))
                except Exception as exc:
                    errors.append(f"{part_name}: Component parse error — {exc}")
            break

    if not components:
        for c_elem in _findall(root, "Component", ns):
            try:
                components.append(_parse_component(c_elem, ns))
            except Exception as exc:
                errors.append(f"{part_name}: Component parse error — {exc}")

    return data_sources, components, errors, version


def parse_workbook(xlsx_path: Path) -> WorkbookData:
    """Top-level orchestrator: extract → detect namespace → parse.

    Always returns a WorkbookData. Errors go to .parse_errors, never raised.
    """
    wb = WorkbookData(file_path=xlsx_path, file_name=xlsx_path.name)

    try:
        parts_bytes = extract_custom_xml_bytes(xlsx_path)
    except zipfile.BadZipFile:
        wb.parse_errors.append("File is not a valid ZIP/xlsx archive")
        return wb
    except FileNotFoundError:
        wb.parse_errors.append("File not found")
        return wb
    except Exception as exc:
        wb.parse_errors.append(f"Unexpected error reading file: {exc}")
        return wb

    wb.sheet_names = extract_sheet_names(xlsx_path)
    wb.custom_xml_parts = list(parts_bytes.keys())

    if not parts_bytes:
        wb.parse_errors.append("No SAP AFO customXml parts found — workbook may not contain Analysis for Office data")
        return wb

    all_bytes = list(parts_bytes.values())
    if not is_afo_workbook(all_bytes):
        wb.parse_errors.append("No SAP AFO customXml parts found — workbook may not contain Analysis for Office data")
        return wb

    version_priority = {"2.0": 3, "designstudio": 2, "1.0": 1, "unknown": 0}
    best_version = "unknown"

    for part_name, xml_bytes in parts_bytes.items():
        wb.raw_xml_snippets[part_name] = xml_bytes[:500].decode("utf-8", errors="replace")

        ds_list, comp_list, errors, version = parse_custom_xml_part(xml_bytes, part_name)

        wb.data_sources.extend(ds_list)
        wb.components.extend(comp_list)
        wb.parse_errors.extend(errors)

        if version_priority.get(version, 0) > version_priority.get(best_version, 0):
            best_version = version

    wb.namespace_version = best_version
    return wb
