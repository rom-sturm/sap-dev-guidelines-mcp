from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from tests.fixtures.create_fixtures import create_all
from afo_parser.xml_parser import parse_workbook
from afo_parser.markdown_formatter import format_workbook


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("md_fixtures")
    create_all(d)
    return d


def test_v1_contains_system(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    md = format_workbook(wb)
    assert "BW_DEV" in md


def test_v1_contains_data_provider(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    md = format_workbook(wb)
    assert "0SD_C03" in md


def test_v1_contains_query_name(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    md = format_workbook(wb)
    assert "0SD_C03_Q001" in md


def test_v1_variables_table(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    md = format_workbook(wb)
    assert "0P_FYEAR" in md
    assert "0P_PERDE" in md


def test_no_afo_shows_status(fixtures):
    wb = parse_workbook(fixtures / "workbook_no_afo.xlsx")
    md = format_workbook(wb)
    assert "Not an AFO workbook" in md or "No SAP AFO" in md


def test_mdx_hidden_by_default(fixtures):
    wb = parse_workbook(fixtures / "workbook_v2.xlsx")
    md = format_workbook(wb, include_mdx=False)
    assert "*(present —" in md
    assert "SELECT" not in md


def test_mdx_shown_when_flag(fixtures):
    wb = parse_workbook(fixtures / "workbook_v2.xlsx")
    md = format_workbook(wb, include_mdx=True)
    assert "SELECT" in md
    assert "```mdx" in md


def test_raw_xml_hidden_by_default(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    md = format_workbook(wb, include_raw_xml=False)
    assert "Raw XML" not in md


def test_raw_xml_shown_when_flag(fixtures):
    wb = parse_workbook(fixtures / "workbook_v1.xlsx")
    md = format_workbook(wb, include_raw_xml=True)
    assert "Raw XML" in md


def test_warning_block_on_errors(fixtures):
    wb = parse_workbook(fixtures / "workbook_no_afo.xlsx")
    md = format_workbook(wb)
    assert "[!WARNING]" in md
