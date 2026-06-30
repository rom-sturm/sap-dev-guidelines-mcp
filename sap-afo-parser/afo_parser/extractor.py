from __future__ import annotations

import zipfile
from pathlib import Path

try:
    import openpyxl
    _OPENPYXL_AVAILABLE = True
except ImportError:
    _OPENPYXL_AVAILABLE = False


def _normalise(name: str) -> str:
    return name.replace("\\", "/").lower()


def list_custom_xml_parts(xlsx_path: Path) -> list[str]:
    """Return names of all xl/customXml/item*.xml entries inside the ZIP."""
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        return [
            n for n in zf.namelist()
            if _normalise(n).startswith("xl/customxml/item") and _normalise(n).endswith(".xml")
        ]


def extract_custom_xml_bytes(xlsx_path: Path) -> dict[str, bytes]:
    """Return {part_name: raw_bytes} for every customXml item found.

    Raises:
        zipfile.BadZipFile  — if the file is not a valid ZIP/xlsx
        FileNotFoundError   — if xlsx_path does not exist
    Returns {} when no customXml parts are present.
    """
    result: dict[str, bytes] = {}
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        for entry in zf.namelist():
            norm = _normalise(entry)
            if norm.startswith("xl/customxml/item") and norm.endswith(".xml"):
                result[entry] = zf.read(entry)
    return result


def extract_sheet_names(xlsx_path: Path) -> list[str]:
    """Return sheet names via openpyxl. Returns [] on any failure or if unavailable."""
    if not _OPENPYXL_AVAILABLE:
        return []
    try:
        wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
        names = list(wb.sheetnames)
        wb.close()
        return names
    except Exception:
        return []
