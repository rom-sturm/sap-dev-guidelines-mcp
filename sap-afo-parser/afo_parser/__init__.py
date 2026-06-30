"""SAP Analysis for Office workbook parser."""

__version__ = "0.1.0"

from .models import Component, ConnectionInfo, DataSource, QueryDefinition, Variable, WorkbookData
from .xml_parser import parse_workbook

__all__ = [
    "parse_workbook",
    "WorkbookData",
    "DataSource",
    "QueryDefinition",
    "Variable",
    "Component",
    "ConnectionInfo",
]
