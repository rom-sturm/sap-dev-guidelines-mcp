#!/usr/bin/env python3
"""Generate synthetic SAP AFO .xlsx fixtures for testing.

Produces minimal valid .xlsx files (ZIP archives with bare-minimum structure)
containing hand-crafted customXml entries. No real SAP system required.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

HERE = Path(__file__).parent

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/customXml/item1.xml" ContentType="application/xml"/>
</Types>"""

WORKBOOK_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheets>
    <sheet name="Sheet1" sheetId="1"/>
  </sheets>
</workbook>"""

RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

AFO_V1_XML = """<?xml version="1.0" encoding="UTF-8"?>
<aof:Workbook xmlns:aof="urn:sap-com:analysis:office:workbook:1.0">
  <aof:DataSources>
    <aof:DataSource aof:id="DS_1" aof:name="SalesDS">
      <aof:Connection>
        <aof:System>BW_DEV</aof:System>
        <aof:Client>100</aof:Client>
        <aof:DataProvider>0SD_C03</aof:DataProvider>
        <aof:Language>EN</aof:Language>
      </aof:Connection>
      <aof:Queries>
        <aof:Query aof:name="0SD_C03_Q001" aof:description="Sales Overview">
          <aof:Axes>
            <aof:Axis aof:type="ROWS">
              <aof:Dimension aof:name="0SALESORG"/>
              <aof:Dimension aof:name="0DISTR_CHAN"/>
            </aof:Axis>
            <aof:Axis aof:type="COLUMNS">
              <aof:Dimension aof:name="0CALMONTH"/>
            </aof:Axis>
            <aof:Axis aof:type="FILTER">
              <aof:Dimension aof:name="0FISCYEAR"/>
            </aof:Axis>
          </aof:Axes>
          <aof:Variable aof:name="Fiscal Year" aof:technicalName="0P_FYEAR"
                        aof:type="CHARACTERISTIC" aof:processingType="USER_INPUT"
                        aof:mandatory="true"/>
          <aof:Variable aof:name="Period" aof:technicalName="0P_PERDE"
                        aof:type="CHARACTERISTIC" aof:processingType="USER_INPUT"
                        aof:mandatory="false">
            <aof:DefaultValue>001</aof:DefaultValue>
          </aof:Variable>
        </aof:Query>
      </aof:Queries>
    </aof:DataSource>
  </aof:DataSources>
  <aof:Components>
    <aof:Component aof:id="COMP_1" aof:type="CROSSTAB" aof:dataSource="DS_1" aof:sheet="Sheet1"/>
  </aof:Components>
</aof:Workbook>"""

AFO_V2_XML = """<?xml version="1.0" encoding="UTF-8"?>
<aof:Workbook xmlns:aof="urn:sap-com:analysis:office:workbook:2.0">
  <aof:DataSources>
    <aof:DataSource aof:id="DS_1" aof:name="CostCenterDS">
      <aof:Connection>
        <aof:System>BW_PRD</aof:System>
        <aof:Client>200</aof:Client>
        <aof:DataProvider>0COSTCENTER_C01</aof:DataProvider>
        <aof:LogonGroup>PUBLIC</aof:LogonGroup>
      </aof:Connection>
      <aof:Queries>
        <aof:Query aof:name="0CC_Q001" aof:description="Cost Center Plan vs Actual">
          <aof:MDXStatement>SELECT {[Measures].[AMOUNT]} ON COLUMNS, NON EMPTY {[0COSTCENTER].[LEVEL01].MEMBERS} ON ROWS FROM [0COSTCENTER_C01/0CC_Q001]</aof:MDXStatement>
          <aof:Variable aof:name="Cost Center" aof:technicalName="0P_CCTR"
                        aof:type="CHARACTERISTIC" aof:processingType="USER_INPUT"
                        aof:mandatory="true"/>
        </aof:Query>
        <aof:Query aof:name="0CC_Q002" aof:description="Cost Center Trend">
          <aof:Variable aof:name="Year" aof:technicalName="0P_YEAR"
                        aof:type="CHARACTERISTIC" aof:processingType="USER_INPUT"
                        aof:mandatory="false"/>
        </aof:Query>
      </aof:Queries>
    </aof:DataSource>
    <aof:DataSource aof:id="DS_2" aof:name="ProfitDS">
      <aof:Connection>
        <aof:System>BW_PRD</aof:System>
        <aof:Client>200</aof:Client>
        <aof:DataProvider>0PROFIT_C01</aof:DataProvider>
      </aof:Connection>
      <aof:Queries>
        <aof:Query aof:name="0PROFIT_Q001" aof:description="Profit Center Overview"/>
      </aof:Queries>
    </aof:DataSource>
  </aof:DataSources>
  <aof:Components>
    <aof:Component aof:id="COMP_1" aof:type="CROSSTAB" aof:dataSource="DS_1" aof:sheet="Sheet1" aof:name="Cost Center Table"/>
    <aof:Component aof:id="COMP_2" aof:type="CHART" aof:dataSource="DS_1" aof:sheet="Sheet2" aof:name="Trend Chart"/>
  </aof:Components>
</aof:Workbook>"""

NON_AFO_XML = """<?xml version="1.0" encoding="UTF-8"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
</w:styles>"""


def _make_xlsx(custom_xml: str | None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("xl/workbook.xml", WORKBOOK_XML)
        if custom_xml is not None:
            zf.writestr("xl/customXml/item1.xml", custom_xml)
    return buf.getvalue()


def create_all(dest: Path = HERE) -> None:
    dest.mkdir(parents=True, exist_ok=True)

    (dest / "workbook_v1.xlsx").write_bytes(_make_xlsx(AFO_V1_XML))
    print(f"Created: {dest / 'workbook_v1.xlsx'}")

    (dest / "workbook_v2.xlsx").write_bytes(_make_xlsx(AFO_V2_XML))
    print(f"Created: {dest / 'workbook_v2.xlsx'}")

    (dest / "workbook_no_afo.xlsx").write_bytes(_make_xlsx(NON_AFO_XML))
    print(f"Created: {dest / 'workbook_no_afo.xlsx'}")

    (dest / "workbook_no_customxml.xlsx").write_bytes(_make_xlsx(None))
    print(f"Created: {dest / 'workbook_no_customxml.xlsx'}")

    (dest / "workbook_corrupt.xlsx").write_bytes(b"\x00\x01\x02\x03 not a zip archive AT ALL")
    print(f"Created: {dest / 'workbook_corrupt.xlsx'}")


if __name__ == "__main__":
    create_all()
    print("All fixtures created.")
