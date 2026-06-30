from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ConnectionInfo:
    system: str | None = None
    client: str | None = None
    data_provider: str | None = None
    logon_group: str | None = None
    message_server: str | None = None
    language: str | None = None


@dataclass
class Variable:
    name: str = ""
    technical_name: str | None = None
    variable_type: str | None = None
    processing_type: str | None = None
    default_value: str | None = None
    is_mandatory: bool = False


@dataclass
class QueryDefinition:
    name: str = ""
    description: str | None = None
    mdx_statement: str | None = None
    data_source_ref: str | None = None
    variables: list[Variable] = field(default_factory=list)
    row_dimensions: list[str] = field(default_factory=list)
    col_dimensions: list[str] = field(default_factory=list)
    filters: list[str] = field(default_factory=list)


@dataclass
class DataSource:
    id: str = ""
    name: str | None = None
    system: str | None = None
    client: str | None = None
    data_provider: str | None = None
    connection_info: ConnectionInfo | None = None
    queries: list[QueryDefinition] = field(default_factory=list)


@dataclass
class Component:
    id: str = ""
    component_type: str | None = None
    data_source_ref: str | None = None
    sheet_name: str | None = None
    name: str | None = None


@dataclass
class WorkbookData:
    file_path: Path = field(default_factory=Path)
    file_name: str = ""
    namespace_version: str = "unknown"
    custom_xml_parts: list[str] = field(default_factory=list)
    data_sources: list[DataSource] = field(default_factory=list)
    components: list[Component] = field(default_factory=list)
    sheet_names: list[str] = field(default_factory=list)
    parse_errors: list[str] = field(default_factory=list)
    raw_xml_snippets: dict[str, str] = field(default_factory=dict)

    @property
    def total_queries(self) -> int:
        return sum(len(ds.queries) for ds in self.data_sources)

    @property
    def total_variables(self) -> int:
        return sum(len(q.variables) for ds in self.data_sources for q in ds.queries)

    @property
    def is_afo_workbook(self) -> bool:
        return self.namespace_version not in ("unknown",) and bool(self.data_sources or self.components)

    @property
    def status(self) -> str:
        if self.parse_errors and not self.data_sources:
            return "Not AFO" if "No SAP AFO" in (self.parse_errors[0] if self.parse_errors else "") else "Error"
        if not self.data_sources and not self.components:
            return "Not AFO"
        if self.parse_errors:
            return "Warnings"
        return "OK"
