from __future__ import annotations

import zipfile
import pytest
from pathlib import Path

from tests.fixtures.create_fixtures import create_all, _make_xlsx, AFO_V1_XML

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from afo_parser.extractor import extract_custom_xml_bytes, extract_sheet_names, list_custom_xml_parts


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("fixtures")
    create_all(d)
    return d


def test_list_parts_v1(fixtures):
    parts = list_custom_xml_parts(fixtures / "workbook_v1.xlsx")
    assert len(parts) == 1
    assert parts[0].lower().endswith("item1.xml")


def test_extract_bytes_v1(fixtures):
    parts = extract_custom_xml_bytes(fixtures / "workbook_v1.xlsx")
    assert len(parts) == 1
    content = list(parts.values())[0]
    assert b"urn:sap-com:analysis:office:workbook:1.0" in content
    assert b"BW_DEV" in content


def test_extract_bytes_no_afo(fixtures):
    parts = extract_custom_xml_bytes(fixtures / "workbook_no_afo.xlsx")
    assert len(parts) == 1


def test_extract_bytes_no_customxml(fixtures):
    parts = extract_custom_xml_bytes(fixtures / "workbook_no_customxml.xlsx")
    assert parts == {}


def test_bad_zip_raises(fixtures):
    with pytest.raises(zipfile.BadZipFile):
        extract_custom_xml_bytes(fixtures / "workbook_corrupt.xlsx")


def test_file_not_found_raises(fixtures):
    with pytest.raises(FileNotFoundError):
        extract_custom_xml_bytes(fixtures / "nonexistent.xlsx")


def test_case_insensitive_path(tmp_path):
    """ZIP entries with uppercase customXML should still be found."""
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("xl/customXML/item1.xml", AFO_V1_XML)
    xlsx = tmp_path / "upper.xlsx"
    xlsx.write_bytes(buf.getvalue())
    parts = extract_custom_xml_bytes(xlsx)
    assert len(parts) == 1


def test_sheet_names_no_openpyxl(fixtures, monkeypatch):
    monkeypatch.setattr("afo_parser.extractor._OPENPYXL_AVAILABLE", False)
    assert extract_sheet_names(fixtures / "workbook_v1.xlsx") == []
