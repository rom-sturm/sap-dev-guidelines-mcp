from __future__ import annotations

from .models import Component, DataSource, QueryDefinition, Variable, WorkbookData


def _escape(s: str | None) -> str:
    if not s:
        return ""
    return s.replace("|", "\\|").replace("\n", " ").replace("\r", "")


def _format_variable_table(variables: list[Variable]) -> str:
    if not variables:
        return ""
    lines = [
        "| Variable | Technical Name | Type | Processing | Mandatory | Default |",
        "|----------|----------------|------|------------|-----------|---------|",
    ]
    for v in variables:
        lines.append(
            f"| {_escape(v.name)} "
            f"| `{_escape(v.technical_name)}` "
            f"| {_escape(v.variable_type)} "
            f"| {_escape(v.processing_type)} "
            f"| {'Yes' if v.is_mandatory else 'No'} "
            f"| {_escape(v.default_value) or '—'} |"
        )
    return "\n".join(lines)


def _format_query(q: QueryDefinition, include_mdx: bool = False) -> str:
    parts: list[str] = [f"#### Query: {q.name or '(unnamed)'}"]

    rows = [
        ("Technical Name", f"`{q.name}`" if q.name else "—"),
        ("Description", q.description or "—"),
        ("Data Source Ref", f"`{q.data_source_ref}`" if q.data_source_ref else "—"),
    ]
    if q.mdx_statement:
        if include_mdx:
            rows.append(("MDX", "*(see below)*"))
        else:
            rows.append(("MDX", f"*(present — {len(q.mdx_statement):,} characters)*"))

    parts.append("\n".join(["| Property | Value |", "|----------|-------|"] + [f"| {k} | {_escape(str(v))} |" for k, v in rows]))

    if q.row_dimensions:
        parts.append(f"**Row Dimensions:** {', '.join(f'`{d}`' for d in q.row_dimensions)}")
    if q.col_dimensions:
        parts.append(f"**Column Dimensions:** {', '.join(f'`{d}`' for d in q.col_dimensions)}")
    if q.filters:
        parts.append(f"**Filters:** {', '.join(f'`{f}`' for f in q.filters)}")

    if q.variables:
        parts.append("##### Variables\n" + _format_variable_table(q.variables))

    if include_mdx and q.mdx_statement:
        parts.append(f"##### MDX Statement\n```mdx\n{q.mdx_statement}\n```")

    return "\n\n".join(parts)


def _format_data_source(ds: DataSource, index: int, include_mdx: bool = False) -> str:
    parts: list[str] = [f"### Data Source {index}: {ds.name or ds.id or '(unnamed)'}"]

    conn = ds.connection_info
    rows = [
        ("ID", f"`{ds.id}`" if ds.id else "—"),
        ("System", f"`{ds.system or (conn.system if conn else None) or '—'}`"),
        ("Client", f"`{ds.client or (conn.client if conn else None) or '—'}`"),
        ("Data Provider", f"`{ds.data_provider or (conn.data_provider if conn else None) or '—'}`"),
    ]
    if conn and conn.logon_group:
        rows.append(("Logon Group", f"`{conn.logon_group}`"))
    if conn and conn.language:
        rows.append(("Language", f"`{conn.language}`"))

    parts.append("\n".join(["| Property | Value |", "|----------|-------|"] + [f"| {k} | {_escape(str(v))} |" for k, v in rows]))

    for q in ds.queries:
        parts.append(_format_query(q, include_mdx=include_mdx))

    return "\n\n".join(parts)


def _format_components(components: list[Component]) -> str:
    if not components:
        return ""
    lines = [
        "### Components (Pivot Tables / Charts)",
        "| ID | Name | Type | Data Source Ref | Sheet |",
        "|----|------|------|----------------|-------|",
    ]
    for c in components:
        lines.append(
            f"| `{_escape(c.id)}` "
            f"| {_escape(c.name) or '—'} "
            f"| {_escape(c.component_type) or '—'} "
            f"| `{_escape(c.data_source_ref)}` "
            f"| {_escape(c.sheet_name) or '—'} |"
        )
    return "\n".join(lines)


def format_workbook(
    wb: WorkbookData,
    include_raw_xml: bool = False,
    include_mdx: bool = False,
) -> str:
    parts: list[str] = [f"## Workbook: {wb.file_name}"]

    meta = [
        f"**Path:** `{wb.file_path}`",
        f"**Namespace version:** `{wb.namespace_version}`",
    ]
    if wb.custom_xml_parts:
        meta.append(f"**CustomXml parts found:** {', '.join(f'`{p}`' for p in wb.custom_xml_parts)}")
    if wb.sheet_names:
        meta.append(f"**Sheets:** {', '.join(wb.sheet_names)}")
    parts.append("\n".join(meta))

    if wb.parse_errors:
        warning_lines = ["> [!WARNING]"]
        for e in wb.parse_errors:
            warning_lines.append(f"> - {e}")
        parts.append("\n".join(warning_lines))

    if not wb.data_sources and not wb.components:
        parts.append("**Status:** Not an AFO workbook — no SAP Analysis for Office data found.")
        return "\n\n".join(parts)

    for i, ds in enumerate(wb.data_sources, start=1):
        parts.append(_format_data_source(ds, i, include_mdx=include_mdx))

    comp_block = _format_components(wb.components)
    if comp_block:
        parts.append(comp_block)

    if include_raw_xml and wb.raw_xml_snippets:
        xml_lines = ["### Raw XML Snippets (first 500 chars per part)"]
        for part_name, snippet in wb.raw_xml_snippets.items():
            xml_lines.append(f"#### `{part_name}`\n```xml\n{snippet}\n```")
        parts.append("\n\n".join(xml_lines))

    return "\n\n".join(parts)
