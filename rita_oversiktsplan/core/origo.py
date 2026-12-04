"""Origo-paketet: webbkartans textdel i en Origo-karta, med planens lager från GeoServer.

Paketet är en mapp med två delar:

- ``webb/`` läggs på webbservern: webbkartan (texten, planens data, bilderna) med Origo i kartdelen (``index.html``),
  Origos konfiguration (``index.json``: SWEREF 99 TM, OpenStreetMap och planens lager som ETT WMS-lager), vilka lager
  i GeoServer som hör till vilket tema i texten (``teman.json``) och ``origo.js``/``origo.css``. Origos egna filer
  (``css/``, ``js/``, ``img/`` ur en Origo-utgåva) läggs till av den som publicerar.
- ``geoserver/``: planens stilar (SLD, som *Spara stilar för GeoServer*), lagerlistan ``geoserver-lager.json`` och
  ``konfigurera_geoserver.py``, som ställer in GeoServer via REST (arbetsyta, databaskoppling, lager, stilar med och
  utan etiketter). ``LASMIG.txt`` beskriver stegen.

Sidan byter lager i GeoServer efter temat i texten (``LAYERS``) och ber om stilarna utan etiketter (``STYLES``):
namnen skriver textkartan själv. Samma regler som i ``rita-oversiktsplan-origomap`` (``skapa_sida.py``)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Optional

from qgis.core import QgsSldExportContext

from . import model, sld, storage, webbkarta
from .project import layer_in_group, plan_storage

ORIGO = webbkarta.VIEWER / "origo"
WEB_FOLDER = "webb"
GEOSERVER_FOLDER = "geoserver"
LAYER_LIST = "geoserver-lager.json"
SCRIPT = "konfigurera_geoserver.py"
README = "LASMIG.txt"
DEFAULT_WORKSPACE = "oversiktsplan"

BOUNDARY = model.PLAN_AREA_KEY
POLYGON_ONLY = {c.key for c in model.CATEGORIES if c.polygon_only}
GEOMETRY = {"yta": "polygon", "linje": "line", "punkt": "point"}
DRAWING_ORDER = {"polygon": 0, "line": 1, "point": 2}  # ytor underst, planens gräns överst

# SWEREF 99 TM; GeoServer räknar om planens lager till kartans koordinatsystem
PROJECTION = {
    "projectionCode": "EPSG:3006",
    "projectionExtent": [-1200000, 4700000, 2600000, 8500000],
    "proj4Defs": [{"code": "EPSG:3006",
                   "projection": "+proj=utm +zone=33 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs"}],
    "extent": [-1200000, 4700000, 2600000, 8500000],
    "center": [600000, 6900000],
    "zoom": 1,
    "resolutions": [4096, 2048, 1024, 512, 256, 128, 64, 32, 16, 8, 4, 2, 1, 0.5, 0.25, 0.125, 0.0625],
}


def table_of(group: str, geometry: str) -> str:
    """Tabellen (Boverkets databasmodell) för en grupp och geometri i plan.json."""
    if group in POLYGON_ONLY:
        return f"innehall_op_{group}"
    return f"innehall_op_{group}_{GEOMETRY.get(geometry, geometry)}"


def plan_layers(plan: dict, postgis: bool = True) -> list[dict]:
    """Lagren som planen har innehåll i, i ritordning (ytor, linjer, punkter, planens gräns överst). I PostGIS kortas
    långa tabellnamn (``storage.db_name``)."""
    found: dict[str, dict] = {}
    for feature in plan["objekt"]["features"]:
        props = feature["properties"]
        group, geometry = props["grupp"], props.get("geometri", "yta")
        source = table_of(group, geometry)
        entry = found.setdefault(source, {
            "tabell": source, "lager": storage.db_name(source) if postgis else source, "grupp": group,
            "geometri": "polygon" if group in POLYGON_ONLY else GEOMETRY.get(geometry, geometry),
            "titel": props.get("gruppnamn") or group, "antal": 0})
        entry["antal"] += 1
    return sorted(found.values(), key=lambda e: (e["grupp"] == BOUNDARY, DRAWING_ORDER.get(e["geometri"], 0)))


def _boundary(layers: list[dict]) -> str:
    return next((l["lager"] for l in layers if l["grupp"] == BOUNDARY), layers[0]["lager"])


def origo_config(plan: dict, layers: list[dict], wms: str, workspace: str) -> dict:
    """Origos konfiguration: bakgrunden (byts mot en nedtonad i origo.js) och ETT WMS-lager, där origo.js byter
    lagerlistan efter temat. Ett lager per tabell som rutor ger ett tjugotal anrop per kartbild."""
    config = dict(PROJECTION)
    config.update({
        "target": "#app-wrapper",
        "controls": [],  # textkartan har egen teckenförklaring, info och Hela planen
        "pageSettings": {"mapGrid": {"visible": False}},
        "featureinfoOptions": {"infowindow": "overlay", "pinning": False},
        "source": {workspace: {"url": wms}},
        "groups": [{"name": "plan", "title": plan.get("titel") or "Översiktsplanen", "expanded": True},
                   {"name": "background", "title": "Bakgrundskartor", "expanded": True}],
        "layers": [
            {"name": f"{workspace}:{_boundary(layers)}", "title": "Översiktsplanen", "group": "plan",
             "source": workspace, "type": "WMS", "renderMode": "image", "format": "image/png", "visible": True,
             "queryable": False},
            {"name": "osm", "title": "OpenStreetMap", "group": "background", "type": "OSM", "visible": True,
             "queryable": False},
        ],
    })
    return config


def themes(layers: list[dict], workspace: str) -> dict:
    """teman.json för origo.js: lagret i Origo, ritordningen och tema (gruppen i plan.json) -> lagernamn."""
    result: dict[str, list[str]] = {}
    for layer in layers:
        result.setdefault(layer["grupp"], []).append(f"{workspace}:{layer['lager']}")
    return {"lager": f"{workspace}:{_boundary(layers)}", "ordning": [f"{workspace}:{l['lager']}" for l in layers],
            "teman": result}


def page(index_html: str) -> str:
    """Webbkartans index.html med Origo i kartdelen: ``data-annan-karta`` gör att webbkartan inte startar sin egen
    karta, och origo.js startar textkartan med Origos karta. Origos filer ligger i sidans mapp."""
    replacements = [
        ('<html lang="sv">', '<html lang="sv" data-annan-karta>'),
        ('<link rel="stylesheet" href="vendor/ol.css">', '<link rel="stylesheet" href="css/style.css">'),
        ('<link rel="stylesheet" href="textkarta.css">',
         '<link rel="stylesheet" href="textkarta.css">\n  <link rel="stylesheet" href="origo.css">'),
        ('<script defer src="textkarta.js"></script>',
         '<script defer src="js/origo.min.js"></script>\n  <script defer src="textkarta.js"></script>\n'
         '  <script defer src="origo.js"></script>'),
        ('<div id="karta"></div>', '<div id="karta"><div id="app-wrapper"></div></div>'),
    ]
    for old, new in replacements:
        if old not in index_html:
            raise ValueError(f"Webbkartans index.html ser inte ut som väntat (saknar {old!r})")
        index_html = index_html.replace(old, new)
    return index_html


def write_styles(group, folder: Path, names: Optional[dict[str, str]] = None) -> tuple[list[Path], int]:
    """Skriver en stilfil (SLD) per innehållslager, anpassad för GeoServer (``sld.for_geoserver``), och planens egna
    punktsymboler (SVG) bredvid. ``names`` (lagrets namn i modellen -> filnamn utan .sld) väljer lagren; utan den
    skrivs alla lager med modellens namn. Returnerar filerna och antalet SVG-filer."""
    folder.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    images: dict[str, bytes] = {}
    for layer_def in model.CONTENT_LAYERS:
        if names is not None and layer_def.name not in names:
            continue
        layer = layer_in_group(group, layer_def.name)
        if layer is None:
            continue
        text = sld.for_geoserver(layer.exportSldStyleV3(QgsSldExportContext()).toString(), files=images)
        target = folder / f"{(names or {}).get(layer_def.name, layer_def.name)}.sld"
        target.write_text(text, encoding="utf-8")
        written.append(target)
    for name, data in sorted(images.items()):
        target = folder / name
        target.write_bytes(data)
        written.append(target)
    return written, len(images)


def _readme(plan: dict, layers: list[dict], wms: str, workspace: str, plan_store) -> str:
    postgis = isinstance(plan_store, storage.PostgisStorage)
    schema = plan_store.schema if postgis else "<schemat där planen ligger i PostGIS>"
    where = ("Planen ligger i PostGIS" + (f" (schemat {schema})." if postgis else ".")) if postgis else (
        "Planen ligger i en GeoPackage-fil. Lägg den i PostGIS först (Databashanteraren i Rita Översiktsplan), så att "
        "GeoServer kan läsa den; tabellnamnen i paketet är då PostGIS-namnen.")
    return f"""Origo-paket för {plan.get('titel') or 'översiktsplanen'}
Skapat med Rita Översiktsplan. Förhandsversion: provat med en påhittad plan, Origo 2.10 och GeoServer 3.0.2.

{where}

1. GeoServer (mappen geoserver/)
   Skriv uppgifterna i en fil som bara du kan läsa, till exempel geoserver.env:

     GEOSERVER_URL=http://127.0.0.1:8080/geoserver
     GEOSERVER_LOSENORD=...
     GEOSERVER_ARBETSYTA={workspace}
     PG_VARD=localhost
     PG_DATABAS=...
     PG_SCHEMA={schema}
     PG_ANVANDARE=...    (gärna en användare som bara får läsa)
     PG_LOSENORD=...

   Kör sedan, i mappen geoserver/:

     python {SCRIPT} --lager {LAYER_LIST} --stilar . --env-fil geoserver.env

   Skriptet skapar arbetsytan, kopplingen till databasen och {len(layers)} lager, vart och ett med planens stil och
   samma stil utan etiketter. Det kan köras om, och lösenorden skrivs aldrig ut. Fler inställningar:
   python {SCRIPT} --help

2. Webbservern (mappen webb/)
   Lägg till Origos filer: mapparna css/, js/ och img/ ur en Origo-utgåva
   (https://github.com/origo-map/origo/releases) ska ligga i webb/, bredvid index.html.
   Lägg sedan webb/ på webbservern. Sidan hämtar kartbilden från {wms}
   (GeoServers WMS för arbetsytan {workspace}), som måste nås från samma adress som sidan.

Mappen geoserver/ ska inte läggas på webbservern.
"""


def export(group, document_path: str | Path, folder: str | Path, wms: str,
           workspace: str = DEFAULT_WORKSPACE) -> Path:
    """Skriver Origo-paketet i ``folder`` (``webb/`` och ``geoserver/``). Returnerar sidans ``index.html``."""
    folder = Path(folder)
    web = folder / WEB_FOLDER
    index = webbkarta.export(group, document_path, web)
    plan = json.loads((web / webbkarta.DATA_NAME).read_text(encoding="utf-8"))
    plan_store = plan_storage(group)
    layers = plan_layers(plan, isinstance(plan_store, storage.PostgisStorage))
    if not layers:
        raise ValueError("Planen har inget innehåll med geometri")
    index.write_text(page(index.read_text(encoding="utf-8")), encoding="utf-8")
    (web / "index.json").write_text(json.dumps(origo_config(plan, layers, wms, workspace), ensure_ascii=False,
                                               indent=1), encoding="utf-8")
    (web / "teman.json").write_text(json.dumps(themes(layers, workspace), ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    for name in ("origo.js", "origo.css"):
        shutil.copyfile(ORIGO / name, web / name)
    config = folder / GEOSERVER_FOLDER
    write_styles(group, config, {layer["tabell"]: layer["lager"] for layer in layers})
    (config / LAYER_LIST).write_text(json.dumps(layers, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copyfile(ORIGO / SCRIPT, config / SCRIPT)
    (folder / README).write_text(_readme(plan, layers, wms, workspace, plan_store), encoding="utf-8")
    return index
