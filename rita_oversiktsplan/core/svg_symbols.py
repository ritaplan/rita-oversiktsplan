"""Egna punktsymboler (SVG) som fungerar i webbkartor. Ren Python.

En egen symbol är en SVG-fil som användaren väljer i symbolhanteraren. Den sparas som text i planens inställningar
(se :mod:`symbol_settings`), så att den följer med planen, och ritas i QGIS som en inbäddad SVG. I stilarna för
GeoServer blir den en egen fil bredvid stilfilen (SLD:ns ``ExternalGraphic``, se :mod:`sld`), med en enkel punktform som
reserv för klienter som inte kan visa SVG.

**Webbanpassad** betyder här att symbolen bara får innehålla enkla former (banor, cirklar, rektanglar, linjer, grupper
och toningar). Text (typsnitt saknas ofta på servern), inbäddade bilder, skript, CSS-block, filter och länkar till
andra filer avvisas med ett begripligt fel. Programmens egna tillägg (Inkscape, Illustrator) och metadata tas bort.

Med **färga efter värdet** byter :func:`recolor` alla fyllningsfärger utom vitt och genomskinligt mot värdets färg,
så att en enfärgad ikon får gruppens färger per värde. Varje värde får då en egen fil i GeoServer, så att det inte
beror på SVG-parametrar som alla klienter inte stöder."""
from __future__ import annotations

import base64
import hashlib
import re
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
MAX_BYTES = 100_000
ALLOWED = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "defs", "linearGradient",
           "radialGradient", "stop", "clipPath", "use", "title", "desc"}
DROPPED = {"metadata", "title", "desc"}  # tas bort utan fel
REFUSED = {
    "text": "text (gör om texten till konturer i ritprogrammet)",
    "tspan": "text (gör om texten till konturer i ritprogrammet)",
    "textPath": "text (gör om texten till konturer i ritprogrammet)",
    "image": "en inbäddad bild (rita den som former i stället)",
    "script": "ett skript",
    "foreignObject": "främmande innehåll (foreignObject)",
    "style": "ett CSS-block (spara med formatering som attribut i ritprogrammet)",
    "filter": "ett filter (skugga, oskärpa)",
    "mask": "en mask",
    "pattern": "ett mönster",
}
WHITE_OR_NONE = {"none", "transparent", "white", "#fff", "#ffffff", "#ffff", "#ffffffff"}
_COLOR_PROPERTY = re.compile(r"(?P<name>(?<![-\w])fill)\s*:\s*(?P<value>[^;]+)")

ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)


def _local(tag: str) -> tuple[str, str]:
    if tag.startswith("{"):
        namespace, _, name = tag[1:].partition("}")
        return namespace, name
    return "", tag


def sanitize(text: str) -> str:
    """Den kontrollerade och rensade SVG:n. ``ValueError`` med en förklaring på svenska om den inte går att använda i
    webbkartor."""
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError(f"Symbolen är större än {MAX_BYTES // 1000} kB. Förenkla den i ritprogrammet.")
    if "<!ENTITY" in text or "<!DOCTYPE" in text:
        raise ValueError("Symbolen har en DOCTYPE eller egna entiteter, som inte tillåts. Spara den som vanlig SVG.")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"Filen är inte en giltig SVG: {exc}") from exc
    namespace, name = _local(root.tag)
    if name != "svg" or namespace not in (SVG, ""):
        raise ValueError("Filen är inte en SVG-bild.")
    if root.get("viewBox") is None and not (root.get("width") and root.get("height")):
        raise ValueError("Symbolen saknar storlek (viewBox eller bredd och höjd).")
    _clean(root)
    if not any(_local(e.tag)[1] in ALLOWED - {"svg", "g", "defs", "title", "desc"} for e in root.iter()):
        raise ValueError("Symbolen innehåller inga former.")
    return ET.tostring(root, encoding="unicode")


def _clean(element: ET.Element) -> None:
    for child in list(element):
        namespace, name = _local(child.tag) if isinstance(child.tag, str) else ("", "")
        if not isinstance(child.tag, str) or namespace not in (SVG, "") or name in DROPPED:
            element.remove(child)  # kommentarer, Inkscapes och Illustrators egna element, metadata
            continue
        if name in REFUSED:
            raise ValueError(f"Symbolen innehåller {REFUSED[name]}, som inte fungerar i webbkartor.")
        if name not in ALLOWED:
            raise ValueError(f"Symbolen innehåller elementet <{name}>, som inte är tillåtet i en webbanpassad symbol.")
        _clean(child)
    for attribute in list(element.attrib):
        namespace, name = _local(attribute)
        value = element.attrib[attribute]
        if namespace not in ("", XLINK) or name.lower().startswith("on"):
            del element.attrib[attribute]  # programmens egna attribut och händelser (onclick …)
        elif name == "href" and not value.startswith("#"):
            raise ValueError("Symbolen länkar till en annan fil eller adress, som inte följer med till webbkartan.")
        elif "url(" in value and not re.fullmatch(r"\s*url\(\s*#[^)]+\)\s*", value) and name != "style":
            raise ValueError("Symbolen hänvisar till en annan fil eller adress, som inte följer med till webbkartan.")
        elif name == "style" and re.search(r"url\(\s*[^#\s)]", value):
            raise ValueError("Symbolen hänvisar till en annan fil eller adress, som inte följer med till webbkartan.")


def _hex(color) -> str:
    return "#" + "".join(f"{int(c):02x}" for c in color[:3])


def recolor(text: str, color) -> str:
    """Byter alla fyllningsfärger utom vitt, genomskinligt och toningar mot ``color`` (RGB). Saknar formerna fyllning
    (svart enligt SVG) får hela symbolen färgen."""
    root = ET.fromstring(text)
    wanted = _hex(color)
    found = False
    for element in root.iter():
        value = element.get("fill")
        if value is not None:
            found = True
            if value.strip().lower() not in WHITE_OR_NONE and not value.strip().startswith("url("):
                element.set("fill", wanted)
        style = element.get("style")
        if style and "fill" in style:
            found = True

            def swap(match):
                old = match.group("value").strip()
                if old.lower() in WHITE_OR_NONE or old.startswith("url("):
                    return match.group(0)
                return f"{match.group('name')}:{wanted}"
            element.set("style", _COLOR_PROPERTY.sub(swap, style))
    if not found or root.get("fill") is None:
        root.set("fill", wanted)  # former utan egen fyllning ärver från roten
    return ET.tostring(root, encoding="unicode")


def for_value(text: str, color, colored: bool) -> str:
    return recolor(text, color) if colored else text


def qgis_path(text: str) -> str:
    """Sökvägen som QGIS SVG-punkt förstår för en inbäddad SVG."""
    return "base64:" + base64.b64encode(text.encode("utf-8")).decode("ascii")


def file_name(text: str) -> str:
    """Filnamnet i GeoServer: samma innehåll ger samma namn."""
    return "rita_" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12] + ".svg"


def symbol_name(path_name: str) -> str:
    """Ett namn på symbolen i planens inställningar, av filnamnet (utan ändelse, bara enkla tecken)."""
    stem = re.sub(r"\.svg$", "", path_name, flags=re.IGNORECASE)
    stem = re.sub(r"[^\w\- ]", "", stem).strip()
    return stem[:60] or "symbol"
