from __future__ import annotations

import datetime
import os

def export_kml(points: list, path: str = "") -> str:
    """Export location points to a KML file for Google Earth / Maps."""
    if not path:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = "ocloud_locations_" + ts + ".kml"
    # Sanitize output path — basename only in CWD
    path = os.path.basename(path)
    if not path.endswith(".kml"):
        path += ".kml"
    placemarks = []
    for i, pt in enumerate(points[:5000]):
        lat = pt.get("lat")
        lon = pt.get("lon")
        if lat is None or lon is None:
            continue
        ts = str(pt.get("ts", pt.get("timestamp", "")))
        name = html_escape(f"Point {i+1}")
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
    with open(path, "w", encoding="utf-8") as f:
        f.write(kml)
    return path


def html_escape(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))
