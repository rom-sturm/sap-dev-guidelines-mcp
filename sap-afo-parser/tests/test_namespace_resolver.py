from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from afo_parser.namespace_resolver import detect_namespace, build_ns_dict, is_afo_workbook

V1_BYTES = b'<aof:Workbook xmlns:aof="urn:sap-com:analysis:office:workbook:1.0"/>'
V2_BYTES = b'<aof:Workbook xmlns:aof="urn:sap-com:analysis:office:workbook:2.0"/>'
DS_BYTES = b'<ds:Workbook xmlns:ds="urn:com.sap.analyticcentral.designstudio"/>'
NON_AFO  = b'<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'


def test_detect_v1():
    uri, version = detect_namespace(V1_BYTES)
    assert version == "1.0"
    assert "1.0" in uri


def test_detect_v2():
    uri, version = detect_namespace(V2_BYTES)
    assert version == "2.0"
    assert "2.0" in uri


def test_detect_designstudio():
    uri, version = detect_namespace(DS_BYTES)
    assert version == "designstudio"


def test_detect_unknown():
    uri, version = detect_namespace(NON_AFO)
    assert uri is None
    assert version == "unknown"


def test_build_ns_dict_v1():
    ns = build_ns_dict("urn:sap-com:analysis:office:workbook:1.0")
    assert "aof" in ns
    assert ns["aof"] == "urn:sap-com:analysis:office:workbook:1.0"


def test_build_ns_dict_v2():
    ns = build_ns_dict("urn:sap-com:analysis:office:workbook:2.0")
    assert "aof" in ns


def test_is_afo_workbook_true():
    assert is_afo_workbook([NON_AFO, V1_BYTES]) is True


def test_is_afo_workbook_false():
    assert is_afo_workbook([NON_AFO, b"<other/>", b""]) is False


def test_is_afo_workbook_empty():
    assert is_afo_workbook([]) is False
