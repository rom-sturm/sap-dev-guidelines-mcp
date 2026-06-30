from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from tests.fixtures.create_fixtures import create_all
from parse_afo import main


@pytest.fixture(scope="module")
def fixture_folder(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("integration")
    create_all(d)
    return d


def test_main_runs_and_writes_report(fixture_folder, tmp_path):
    out = tmp_path / "report.md"
    rc = main([str(fixture_folder), "-o", str(out), "-v"])
    assert rc in (0, 2)
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "workbook_v1.xlsx" in content
    assert "workbook_v2.xlsx" in content
    assert "workbook_no_afo.xlsx" in content
    assert "workbook_corrupt.xlsx" in content


def test_main_exit_code_2_on_corrupt(fixture_folder, tmp_path):
    out = tmp_path / "report2.md"
    rc = main([str(fixture_folder), "-o", str(out)])
    assert rc == 2


def test_main_summary_table(fixture_folder, tmp_path):
    out = tmp_path / "report3.md"
    main([str(fixture_folder), "-o", str(out)])
    content = out.read_text(encoding="utf-8")
    assert "## Summary" in content
    assert "Namespace Version" in content


def test_main_no_summary_flag(fixture_folder, tmp_path):
    out = tmp_path / "report4.md"
    main([str(fixture_folder), "-o", str(out), "--no-summary"])
    content = out.read_text(encoding="utf-8")
    assert "## Summary" not in content


def test_main_folder_not_found(tmp_path):
    rc = main([str(tmp_path / "nonexistent"), "-o", str(tmp_path / "out.md")])
    assert rc == 1


def test_main_empty_folder(tmp_path):
    rc = main([str(tmp_path), "-o", str(tmp_path / "out.md"), "-q"])
    assert rc == 0


def test_main_include_mdx(fixture_folder, tmp_path):
    out = tmp_path / "report_mdx.md"
    main([str(fixture_folder), "-o", str(out), "--include-mdx"])
    content = out.read_text(encoding="utf-8")
    assert "SELECT" in content


def test_main_v2_data_in_report(fixture_folder, tmp_path):
    out = tmp_path / "report5.md"
    main([str(fixture_folder), "-o", str(out)])
    content = out.read_text(encoding="utf-8")
    assert "BW_PRD" in content
    assert "0COSTCENTER_C01" in content


def test_report_contains_version_footer(fixture_folder, tmp_path):
    out = tmp_path / "report6.md"
    main([str(fixture_folder), "-o", str(out)])
    content = out.read_text(encoding="utf-8")
    assert "sap-afo-parser" in content
