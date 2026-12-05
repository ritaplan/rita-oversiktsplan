"""Stilfiler (SLD) för GeoServer. Ren Python.

QGIS skriver en punkt i en linjes ände (utvecklingsinriktningens pilspetsar) som en ``LineSymbolizer`` med
``GraphicStroke`` och inställningen ``<VendorOption name="placement">lastPoint</VendorOption>``. Den inställningen är
QGIS egen. GeoServer ritar i stället en punkt i linjens ände med geometrifunktionerna ``endPoint``/``startPoint`` och
vrider den med ``endAngle``/``startAngle`` (GeoServers dokumentation: *Geometry transformations in SLD*). Den här
modulen gör om QGIS form till GeoServers.

Egna punktsymboler (SVG, se :mod:`svg_symbols`) skriver QGIS som ``ExternalGraphic`` med hela bilden inbäddad i
adressen (``base64:…``), en gång med QGIS egna SVG-parametrar och en gång utan. GeoServer läser inte den formen.
:func:`for_geoserver` gör om dem till en enda ``ExternalGraphic`` som pekar på en fil bredvid stilfilen
(``rita_<kontrollsumma>.svg``) och lämnar QGIS reserv, en enkel punktform, kvar efter den. Filerna lämnas tillbaka så
att de kan sparas tillsammans med stilfilen.

QGIS skriver uttrycksfunktionen ``coalesce`` (till exempel i etiketten *namn – värde*) som en ``ogc:Function`` med
samma namn, men den funktionen finns inte i GeoServer, som då vägrar ta emot stilen. Den görs om till GeoServers
``if_then_else(isNull(x), reserv, uttrycket)``, där ``x`` är det första fältet i uttrycket.

Pluginets etiketter skrivs i stället med ``if(x IS NULL, …)``, som QGIS skriver som ``if_then_else`` med ett
``ogc:PropertyIsNull`` som första argument. Det är ett filter, inte ett uttryck, och görs om till GeoServers funktion
``isNull(x)``: samma form som ovan, som är provad i GeoServer.

Allt annat i filen lämnas orört.

Provat i GeoServer 3.0.2 (december 2026, pilarna och etiketterna; egna SVG-symboler inte). Vridningen bygger på att GeoServers vinkel räknas så att en symbol som pekar åt
höger följer linjen; QGIS triangel pekar uppåt och vrids därför 90° (eller 270° för pilen i linjens början, som
pekar bakåt), samma vridning som QGIS själv använder."""
from __future__ import annotations

import base64
import xml.etree.ElementTree as ET
from typing import Optional

from .svg_symbols import file_name

SE = "http://www.opengis.net/se"
OGC = "http://www.opengis.net/ogc"
NAMESPACES = {"sld": "http://www.opengis.net/sld", "se": SE, "ogc": OGC,
              "xlink": "http://www.w3.org/1999/xlink", "xsi": "http://www.w3.org/2001/XMLSchema-instance"}
ENDS = {"lastPoint": ("endPoint", "endAngle"), "firstPoint": ("startPoint", "startAngle")}

for prefix, uri in NAMESPACES.items():
    ET.register_namespace("" if prefix == "sld" else prefix, uri)


def _q(ns: str, tag: str) -> str:
    return f"{{{ns}}}{tag}"


def _function(name: str, geometry: str) -> ET.Element:
    function = ET.Element(_q(OGC, "Function"), {"name": name})
    ET.SubElement(function, _q(OGC, "PropertyName")).text = geometry
    return function


def _rotation(graphic: ET.Element, angle_function: str, geometry: str) -> None:
    """Pilens vridning = linjens vinkel i änden + den vridning QGIS gav symbolen (90° framåt, 270° bakåt)."""
    old = graphic.find(_q(SE, "Rotation"))
    offset = "0"
    if old is not None:
        literal = old.find(_q(OGC, "Literal"))
        offset = literal.text if literal is not None and literal.text else "0"
        graphic.remove(old)
    rotation = ET.Element(_q(SE, "Rotation"))
    add = ET.SubElement(rotation, _q(OGC, "Add"))
    add.append(_function(angle_function, geometry))
    ET.SubElement(add, _q(OGC, "Literal")).text = offset
    # Rotation ska stå sist i Graphic enligt schemat (efter Mark, Opacity, Size)
    graphic.append(rotation)


def _converted(symbolizer: ET.Element, placement: str, geometry: str) -> ET.Element | None:
    graphic = symbolizer.find(f"{_q(SE, 'Stroke')}/{_q(SE, 'GraphicStroke')}/{_q(SE, 'Graphic')}")
    if graphic is None:
        return None
    point_function, angle_function = ENDS[placement]
    point = ET.Element(_q(SE, "PointSymbolizer"))
    geometry_element = ET.SubElement(point, _q(SE, "Geometry"))
    geometry_element.append(_function(point_function, geometry))
    _rotation(graphic, angle_function, geometry)
    point.append(graphic)
    return point


XLINK_HREF = "{http://www.w3.org/1999/xlink}href"


def _external_files(root: ET.Element, files: dict[str, bytes]) -> None:
    """Inbäddade SVG-bilder → en ``ExternalGraphic`` per symbol som pekar på en fil (se modulens beskrivning)."""
    for graphic in root.iter(_q(SE, "Graphic")):
        kept = None
        for external in graphic.findall(_q(SE, "ExternalGraphic")):
            resource = external.find(_q(SE, "OnlineResource"))
            href = resource.get(XLINK_HREF, "") if resource is not None else ""
            if not href.startswith("base64:"):
                continue
            if kept is not None:
                graphic.remove(external)  # QGIS skriver samma bild två gånger (med och utan parametrar)
                continue
            data = base64.b64decode(href[len("base64:"):].split("?", 1)[0])
            name = file_name(data.decode("utf-8"))
            files[name] = data
            resource.set(XLINK_HREF, name)
            kept = external
        for comment in [c for c in graphic if not isinstance(c.tag, str)]:
            graphic.remove(comment)


def _without_coalesce(root: ET.Element) -> None:
    """``coalesce(a, b)`` → ``if_then_else(isNull(fältet i a), b, a)`` (se modulens beskrivning)."""
    for function in list(root.iter(_q(OGC, "Function"))):
        if function.get("name", "").lower() != "coalesce" or len(function) < 2:
            continue
        first, fallback = function[0], function[1]
        field = first if first.tag == _q(OGC, "PropertyName") else first.find(f".//{_q(OGC, 'PropertyName')}")
        if field is None:
            continue
        test = ET.Element(_q(OGC, "Function"), {"name": "isNull"})
        ET.SubElement(test, _q(OGC, "PropertyName")).text = field.text
        for child in list(function):
            function.remove(child)
        function.set("name", "if_then_else")
        function.extend([test, fallback, first])


def _null_tests_as_functions(root: ET.Element) -> None:
    """``ogc:PropertyIsNull`` som argument till en funktion → ``isNull(fältet)`` (se modulens beskrivning)."""
    for function in list(root.iter(_q(OGC, "Function"))):
        for index, argument in enumerate(list(function)):
            if argument.tag != _q(OGC, "PropertyIsNull"):
                continue
            test = ET.Element(_q(OGC, "Function"), {"name": "isNull"})
            test.extend(list(argument))
            function.remove(argument)
            function.insert(index, test)


def for_geoserver(sld: str, geometry: str = "geom", files: Optional[dict[str, bytes]] = None) -> str:
    """Gör om pilspetsar i linjeändar och egna punktsymboler till GeoServers form. ``geometry`` är
    geometrikolumnens namn i tjänsten (``geom`` i pluginets GeoPackage och PostGIS-schema). Bilderna till de egna
    punktsymbolerna läggs i ``files`` (filnamn → innehåll) och ska sparas bredvid stilfilen."""
    root = ET.fromstring(sld)
    _external_files(root, files if files is not None else {})
    _without_coalesce(root)
    _null_tests_as_functions(root)
    for rule in root.iter(_q(SE, "Rule")):
        for index, symbolizer in enumerate(list(rule)):
            if symbolizer.tag != _q(SE, "LineSymbolizer"):
                continue
            option = symbolizer.find(_q(SE, "VendorOption"))
            if option is None or option.get("name") != "placement" or option.text not in ENDS:
                continue
            point = _converted(symbolizer, option.text, geometry)
            if point is not None:
                rule.remove(symbolizer)
                rule.insert(index, point)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
