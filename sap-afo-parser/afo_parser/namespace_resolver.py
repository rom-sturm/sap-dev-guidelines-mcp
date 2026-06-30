from __future__ import annotations

import re

KNOWN_NAMESPACES: dict[bytes, tuple[str, str]] = {
    b"urn:sap-com:analysis:office:workbook:1.0": ("aof", "1.0"),
    b"urn:sap-com:analysis:office:workbook:2.0": ("aof", "2.0"),
    b"urn:com.sap.analyticcentral.designstudio": ("ds", "designstudio"),
}

_NS_PATTERN = re.compile(
    b"(?:"
    + b"|".join(re.escape(k) for k in KNOWN_NAMESPACES)
    + b")"
)


def detect_namespace(xml_bytes: bytes) -> tuple[str | None, str]:
    """Scan raw XML bytes for a known SAP AFO namespace URI.

    Returns (namespace_uri_str, version_label).
    Returns (None, "unknown") when no AFO namespace is found.
    Uses regex on raw bytes — resilient against malformed XML.
    """
    m = _NS_PATTERN.search(xml_bytes)
    if m is None:
        return (None, "unknown")
    matched = m.group(0)
    _prefix, version = KNOWN_NAMESPACES[matched]
    return (matched.decode(), version)


def build_ns_dict(namespace_uri: str) -> dict[str, str]:
    """Return the prefix→URI dict required by ElementTree find/findall."""
    for k, (prefix, _) in KNOWN_NAMESPACES.items():
        if k.decode() == namespace_uri:
            return {prefix: namespace_uri}
    return {"aof": namespace_uri}


def is_afo_workbook(xml_bytes_list: list[bytes]) -> bool:
    """Return True if any of the raw XML byte strings contains an AFO namespace."""
    return any(detect_namespace(b)[0] is not None for b in xml_bytes_list)
