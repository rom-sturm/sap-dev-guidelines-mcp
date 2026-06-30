# SAP AFO Workbook Parser

Scans a folder of SAP Analysis for Office (AFO) Excel workbooks, extracts connection information and BEx/MDX query definitions from the embedded customXML-Parts, and produces a structured Markdown report — without opening a single workbook in Excel or SAP.

## How it works

`.xlsx` files are ZIP archives. SAP AFO stores its metadata in `xl/customXml/item*.xml` entries using proprietary XML namespaces:

| Namespace URI | AFO Version |
|---------------|-------------|
| `urn:sap-com:analysis:office:workbook:1.0` | AFO 1.x |
| `urn:sap-com:analysis:office:workbook:2.0` | AFO 2.x |
| `urn:com.sap.analyticcentral.designstudio` | DesignStudio |

The parser reads these parts directly with Python's built-in `zipfile` + `xml.etree.ElementTree`, with optional enhancements from `lxml` and `openpyxl`.

## Installation

**Linux / macOS:**
```bash
cd sap-afo-parser
bash setup.sh
```

**Windows:**
```bat
cd sap-afo-parser
setup.bat
```

Or manually:
```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Requires Python 3.10+.

## Usage

```
python parse_afo.py <folder> [options]

Arguments:
  folder              Folder containing .xlsx workbooks

Options:
  -o, --output FILE   Output Markdown file (default: <folder>/afo_report.md)
  -r, --recursive     Scan subfolders recursively
  --include-mdx       Include full MDX query text (default: show char count)
  --include-raw-xml   Append raw XML snippets per part (debug)
  --title TEXT        Report title
  --no-summary        Skip the summary table
  -v, --verbose       Print per-file progress to stderr
  -q, --quiet         Suppress all stderr output
  --version           Show version

Exit codes:
  0   All workbooks processed successfully
  1   Fatal error (folder not found, output not writable)
  2   One or more workbooks had parse warnings (partial output still written)
```

### Examples

```bash
# Basic scan — report saved to /data/workbooks/afo_report.md
python parse_afo.py /data/workbooks/

# Custom output path, verbose progress, include full MDX
python parse_afo.py /data/workbooks/ -o /reports/q2.md --include-mdx -v

# Recursive scan of nested folders
python parse_afo.py /data/ --recursive -o /reports/all.md
```

## Output format

```markdown
# SAP AFO Workbook Analysis Report

Generated: 2026-06-30 14:32:11
Source folder: `/data/workbooks/`
Workbooks scanned: 3 | AFO workbooks: 2 | Skipped/errors: 1

---

## Summary

| File | Namespace Version | Data Sources | Queries | Variables | Status |
|------|-------------------|-------------|---------|-----------|--------|
| `SalesReport.xlsx` | 2.0 | 2 | 4 | 7 | OK |
| `plain_table.xlsx` | — | — | — | — | Not AFO |

---

## Workbook: SalesReport.xlsx

**System:** `BW_PRD` | **Client:** `100` | **Data Provider:** `0SD_C03`

### Data Source 1: SalesDS
...

#### Query: 0SD_C03_Q001
...

##### Variables
| Variable | Technical Name | Type | Processing | Mandatory | Default |
...
```

## What is extracted

For each AFO workbook, the parser collects:

- **Connection info**: SAP system alias, client number, logon group, language
- **Data provider**: InfoProvider, MultiProvider, CompositeProvider, or BEx query technical name
- **Queries**: BEx query name, description, MDX statement (if present)
- **Query structure**: Row/column/filter dimensions
- **Variables**: Technical name, type (CHARACTERISTIC/HIERARCHY/FORMULA), processing type, mandatory flag, default values
- **Components**: Pivot tables and charts linked to data sources (with sheet name)
- **Sheet names**: Via openpyxl (if installed)

## Running tests

```bash
# Generate synthetic test workbooks (no SAP system needed)
python tests/fixtures/create_fixtures.py

# Run the full test suite
python -m pytest tests/ -v

# End-to-end smoke test
python parse_afo.py tests/fixtures/ -v
```

## Error handling

| Situation | Behavior |
|-----------|----------|
| Corrupted / non-ZIP file | Logged as warning, parsing continues with next file |
| No AFO customXml found | File listed in report with status "Not AFO" |
| Unknown XML namespace | Falls back to tag-name matching, adds warning |
| Unreadable output path | Fatal error, exit code 1 |
| Any other per-file error | Appended to `parse_errors`, file still appears in report |

## Project structure

```
sap-afo-parser/
├── parse_afo.py              # CLI entry point
├── afo_parser/
│   ├── models.py             # Dataclasses (WorkbookData, DataSource, ...)
│   ├── namespace_resolver.py # Namespace detection via regex
│   ├── extractor.py          # ZIP-based customXml extraction
│   ├── xml_parser.py         # XML → typed dataclass tree
│   ├── markdown_formatter.py # WorkbookData → Markdown section
│   └── report_builder.py     # Merge N workbooks → single report
└── tests/
    ├── fixtures/
    │   └── create_fixtures.py  # Synthetic .xlsx generator
    └── test_*.py
```
