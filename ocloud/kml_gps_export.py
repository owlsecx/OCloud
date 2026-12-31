from __future__ import annotations

from .report_export import free_name

def export_kml(points: list, path: str = "") -> str:
    """Export location points to a KML file for Google Earth / Maps."""
    if not path:
        path = free_name("locations", ".kml")
    placemarks = []
    for i, pt in enumerate(points):
        lat = pt.get("lat")
        lon = pt.get("lon")
        if lat is None or lon is None:
            continue
        ts = str(pt.get("time", ""))
        name = html_escape(pt.get("name") or f"Point {i+1}")
        desc = html_escape(ts)
        placemarks.append(
            f"    <Placemark><name>{name}</name><description>{desc}</description>"
            f"<Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark>"
        )
    body = "\n".join(placemarks)
    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>\n'
        f"  <name>OCloud GPS Export</name>\n{body}\n"
        "</Document></kml>\n"
    )
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write(kml)
    return path


# characters XML does not allow
_NOT_XML = {i: None for i in range(32) if i not in (9, 10, 13)}

def html_escape(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").translate(_NOT_XML))
