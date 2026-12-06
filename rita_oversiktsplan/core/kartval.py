"""Kartans koordinatsystem och bakgrundskarta i Origo- och Hajk-paketen.

Koordinatsystemet är SWEREF 99 TM eller en av de lokala SWEREF 99-zonerna (EPSG:3006–3018), så att kartan kan ha
samma koordinatsystem som kommunens övriga kartor. GeoServer räknar om planens lager, och bakgrundskartan ritas i
kartans koordinatsystem: OpenStreetMap räknas om i webbläsaren, en WMS (kommunens egen bakgrundskarta eller
Lantmäteriets topografiska webbkarta) ombeds rita i kartans koordinatsystem och måste alltså kunna det.

Bakgrunden tonas alltid ned på sidan (grå och blek, klassen ``bakgrund`` i textkarta.css), vilken den än är, så att
planens färger syns."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from . import webbkarta

DEFAULT_PROJECTION = "EPSG:3006"
_CODES = [f"EPSG:{n}" for n in range(3006, 3019)]
NAMES = {"EPSG:3006": "SWEREF 99 TM"} | {
    code: f"SWEREF 99 {zone}" for code, zone in zip(_CODES[1:], ["12 00", "13 30", "15 00", "16 30", "18 00",
                                                                  "14 15", "15 45", "17 15", "18 45", "20 15",
                                                                  "21 45", "23 15"])}
# Kartans utbredning och upplösningar är desamma i alla: rutnätet täcker Sverige i SWEREF 99 TM och i de lokala
# zonerna (där x går från ungefär −100 000 till 900 000). Upplösningarna är Origo-kartans.
EXTENT = [-1200000, 4700000, 2600000, 8500000]
ORIGIN = [EXTENT[0], EXTENT[3]]
RESOLUTIONS = [4096 / 2 ** i for i in range(17)]

OSM, WMS = "osm", "wms"
OSM_ATTRIBUTION = "© OpenStreetMaps bidragsgivare"


def _definitions() -> dict[str, dict]:
    """Projektionerna ur Hajk-mallen (proj4-definitionen och utbredningen), samma som Hajk själv har."""
    template = json.loads((webbkarta.VIEWER / "hajk" / "karta-mall.json").read_text(encoding="utf-8"))
    return {p["code"]: p for p in template["projections"] if p["code"] in _CODES}


def projection(code: str) -> dict:
    """``{"code", "definition", "extent", "center"}`` för koordinatsystemet: ``center`` är mitten av zonens
    utbredning, kartans startläge innan textkartan zoomar till planen."""
    found = _definitions().get(code)
    if found is None:
        raise ValueError(f"Kartans koordinatsystem ska vara SWEREF 99 TM eller en lokal SWEREF 99-zon "
                         f"(EPSG:3006–3018), inte {code!r}")
    extent = found["extent"]
    return {"code": code, "definition": found["definition"], "extent": extent,
            "center": [round((extent[0] + extent[2]) / 2), round((extent[1] + extent[3]) / 2)]}


def projection_for(crs_authid: str) -> str:
    """Planens koordinatsystem om det är ett av de svenska, annars SWEREF 99 TM: förvalet i dialogen."""
    return crs_authid if crs_authid in _CODES else DEFAULT_PROJECTION


@dataclass(frozen=True)
class Background:
    """Bakgrundskartan: OpenStreetMap (``kind == OSM``) eller en WMS (adress, lager och upphov, till exempel
    kommunens egen bakgrundskarta eller Lantmäteriets topografiska webbkarta)."""
    kind: str = OSM
    url: str = ""
    layer: str = ""
    attribution: str = ""

    def __post_init__(self):
        if self.kind not in (OSM, WMS):
            raise ValueError(f"Okänd bakgrundskarta: {self.kind!r}")
        if self.kind == WMS and not (self.url.strip() and self.layer.strip()):
            raise ValueError("En bakgrundskarta från WMS behöver både adress och lager")

    @property
    def is_osm(self) -> bool:
        return self.kind == OSM

    def credit(self) -> str:
        return OSM_ATTRIBUTION if self.is_osm else self.attribution.strip()

    def as_setup(self) -> dict:
        """Bakgrunden för sidans skript (origo.js och hajk.js hittar och tonar ned den)."""
        if self.is_osm:
            return {"typ": OSM}
        return {"typ": WMS, "url": self.url.strip(), "lager": self.layer.strip()}

    def describe(self) -> str:
        if self.is_osm:
            return "OpenStreetMap"
        return f"WMS {self.url.strip()}, lagret {self.layer.strip()}"


def background(kind: str = OSM, url: str = "", layer: str = "", attribution: str = "") -> Background:
    return Background(kind, url.strip(), layer.strip(), attribution.strip())


def wfs_for(wms: str) -> Optional[str]:
    """GeoServers OWS-adress (WFS) bredvid WMS-adressen (``…/arbetsyta/wms`` -> ``…/arbetsyta/ows``), för sidans
    kontroll av att planen inte ändrats efter exporten. None om adressen inte slutar på wms."""
    base, _, last = wms.rstrip("/").rpartition("/")
    return f"{base}/ows" if last.lower() == "wms" and base else None
