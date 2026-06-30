from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from tests.fixtures.create_fixtures import create_all
from afo_parser.xml_parser import parse_workbook


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("xml_fixtures")
    create_all(d)
    return d


def test_parse_v1_basic(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    assert len(wb.data_sources) == 1
    assert wb.namespace_version == "1.0"
    assert not wb.parse_errors or "No SAP AFO" not in wb.parse_errors[0]


def test_parse_v1_connection(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    ds = wb.data_sources[0]
    assert ds.system == "BW_DEV"
    assert ds.client == "100"
    assert ds.data_provider == "0SD_C03"


def test_parse_v1_queries(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    ds = wb.data_sources[0]
    assert len(ds.queries) == 1
    q = ds.queries[0]
    assert q.name == "0SD_C03_Q001"
    assert q.description == "Sales Overview"


def test_parse_v1_variables(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    vars_ = wb.data_sources[0].queries[0].variables
    assert len(vars_) == 2
    mandatory = [v for v in vars_ if v.is_mandatory]
    assert len(mandatory) == 1
    assert mandatory[0].technical_name == "0P_FYEAR"


def test_parse_v1_dimensions(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    q = wb.data_sources[0].queries[0]
    assert "0SALESORG" in q.row_dimensions
    assert "0CALMONTH" in q.col_dimensions
    assert "0FISCYEAR" in q.filters


def test_parse_v1_components(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    assert len(wb.components) == 1
    assert wb.components[0].component_type == "CROSSTAB"


def test_parse_v2_two_datasources(fixtures):
    wb = parse_workbook(fixtures / "workbook_v2.xlsx")
    assert len(wb.data_sources) == 2
    assert wb.namespace_version == "2.0"


def test_parse_v2_mdx(fixtures):
    wb = parse_workbook(fixtures / "workbook_v2.xlsx")
    q = wb.data_sources[0].queries[0]
    assert q.mdx_statement is not None
    assert "SELECT" in q.mdx_statement


def test_parse_v2_components(fixtures):
    wb = parse_workbook(fixtures / "workbook_v2.xlsx")
    assert len(wb.components) == 2
    types = {c.component_type for c in wb.components}
    assert "CHART" in types
    assert "CROSSTAB" in types


def test_parse_no_afo(fixtures):
    wb = parse_workbook(fixtures / "workbook_no_afo.xlsx")
    assert wb.data_sources == []
    assert wb.components == []
    assert any("No SAP AFO" in e for e in wb.parse_errors)


def test_parse_no_customxml(fixtures):
    wb = parse_workbook(fixtures / "workbook_no_customxml.xlsx")
    assert wb.data_sources == []
    assert any("No SAP AFO" in e for e in wb.parse_errors)


def test_parse_corrupt_no_exception(fixtures):
    wb = parse_workbook(fixtures / "workbook_corrupt.xlsx")
    assert wb.data_sources == []
    assert any("ZIP" in e or "zip" in e.lower() for e in wb.parse_errors)


def test_parse_nonexistent_no_exception(fixtures):
    wb = parse_workbook(fixtures / "does_not_exist.xlsx")
    assert wb.data_sources == []
    assert wb.parse_errors


def test_parse_workbook_never_raises(fixtures):
    for path in fixtures.glob("*.xlsx"):
        wb = parse_workbook(path)
        assert isinstance(wb.parse_errors, list)
