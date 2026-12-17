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
namnen skriver textkartan själv. Samma regler som i det arkiverade ``rita-oversiktsplan-origomap`` (``skapa_sida.py``)."""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from qgis.core import QgsAggregateCalculator, QgsSldExportContext

from . import kartval, model, sld, storage, styles, utseende, webbkarta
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

CHANGED_FIELD = "versiongiltigfran"  # sätts när ett objekt skapas eller ändras


def projection_config(code: str = kartval.DEFAULT_PROJECTION) -> dict:
    """Origos koordinatsystem (SWEREF 99 TM eller en lokal zon); GeoServer räknar om planens lager till det."""
    chosen = kartval.projection(code)
    return {
        "projectionCode": code,
        "projectionExtent": kartval.EXTENT,
        "proj4Defs": [{"code": code, "projection": chosen["definition"]}],
        "extent": kartval.EXTENT,
        "center": chosen["center"],
        "zoom": 1,
        "resolutions": kartval.RESOLUTIONS,
    }


PROJECTION = projection_config()  # SWEREF 99 TM, förvalet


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
            "teckengeometri": geometry,  # geometrin som i teckenförklaringen (yta, linje, punkt)
            "titel": props.get("gruppnamn") or group, "antal": 0})
        entry["antal"] += 1
    return sorted(found.values(), key=lambda e: (e["grupp"] == BOUNDARY, DRAWING_ORDER.get(e["geometri"], 0)))


def layer_info(layers: list[dict], workspace: str) -> dict[str, dict]:
    """Per lager i GeoServer: gruppen, geometrin och fältet som teckenförklaringens värden kommer ur. Med dem ber
    sidan (``Textkarta.wmsParams``) GeoServer att inte rita det som läsaren släckt i teckenförklaringen
    (``CQL_FILTER``). Kolumnerna heter som i planens tabeller, även i PostGIS."""
    return {f"{workspace}:{layer['lager']}": {"grupp": layer["grupp"], "geometri": layer.get("teckengeometri", ""),
                                              "falt": styles.field_for(layer["grupp"])} for layer in layers}


def _boundary(layers: list[dict]) -> str:
    return next((l["lager"] for l in layers if l["grupp"] == BOUNDARY), layers[0]["lager"])


def background_layer(background: kartval.Background) -> dict:
    """Bakgrundskartan i Origo (gruppen background; origo.js tonar ned den)."""
    if background.is_osm:
        return {"name": "osm", "title": "OpenStreetMap", "group": "background", "type": "OSM", "visible": True,
                "queryable": False, "attribution": kartval.OSM_ATTRIBUTION}
    entry = {"name": background.layer, "title": "Bakgrundskarta", "group": "background", "source": "bakgrund",
             "type": "WMS", "renderMode": "tile", "format": "image/png", "visible": True, "queryable": False}
    if background.credit():
        entry["attribution"] = background.credit()
    return entry


def origo_config(plan: dict, layers: list[dict], wms: str, workspace: str,
                 projection: str = kartval.DEFAULT_PROJECTION,
                 background: kartval.Background = kartval.Background()) -> dict:
    """Origos konfiguration: koordinatsystemet, bakgrunden (tonas ned i origo.js) och ETT WMS-lager, där origo.js
    byter lagerlistan efter temat. Ett lager per tabell som rutor ger ett tjugotal anrop per kartbild."""
    config = projection_config(projection)
    sources = {workspace: {"url": wms}}
    if not background.is_osm:
        sources["bakgrund"] = {"url": background.url}
    config.update({
        "target": "#app-wrapper",
        "controls": [],  # textkartan har egen teckenförklaring, info och Hela planen
        "pageSettings": {"mapGrid": {"visible": False}},
        "featureinfoOptions": {"infowindow": "overlay", "pinning": False},
        "source": sources,
        "groups": [{"name": "plan", "title": plan.get("titel") or "Översiktsplanen", "expanded": True},
                   {"name": "background", "title": "Bakgrundskartor", "expanded": True}],
        "layers": [
            {"name": f"{workspace}:{_boundary(layers)}", "title": "Översiktsplanen", "group": "plan",
             "source": workspace, "type": "WMS", "renderMode": "image", "format": "image/png", "visible": True,
             "queryable": False},
            background_layer(background),
        ],
    })
    return config


def themes(layers: list[dict], workspace: str, background: kartval.Background = kartval.Background(),
           check: Optional[dict] = None) -> dict:
    """teman.json för origo.js: lagret i Origo, ritordningen, tema (gruppen i plan.json) -> lagernamn, lagrens
    grupp, geometri och fält (``layer_info``, för teckenförklaringens kryssrutor), bakgrunden
    och kontrollen av att planen inte ändrats efter exporten (``change_check``)."""
    result: dict[str, list[str]] = {}
    for layer in layers:
        result.setdefault(layer["grupp"], []).append(f"{workspace}:{layer['lager']}")
    setup = {"lager": f"{workspace}:{_boundary(layers)}", "ordning": [f"{workspace}:{l['lager']}" for l in layers],
             "teman": result, "lagerinfo": layer_info(layers, workspace), "bakgrund": background.as_setup()}
    if check:
        setup["kontroll"] = check
    return setup


def _iso(value) -> Optional[str]:
    """En tidpunkt som ``2026-12-05T14:03:07`` (sekunder, utan tidszon: som den står i databasen)."""
    if value is None:
        return None
    if hasattr(value, "toPyDateTime"):  # QDateTime
        if not value.isValid():
            return None
        value = value.toPyDateTime()
    if isinstance(value, datetime):
        return value.replace(tzinfo=None, microsecond=0).isoformat()
    text = str(value).strip()
    return text[:19] or None


def change_check(group, layers: list[dict], workspace: str, wfs: Optional[str]) -> Optional[dict]:
    """Planen som den var vid exporten, för sidans kontroll mot GeoServer (WFS): antalet objekt och den senaste
    ändringen (``versiongiltigfran``) i varje lager. Sidan varnar om GeoServer har fler eller färre objekt eller en
    senare ändring: då ritar GeoServer en annan plan än den texten och markeringarna gjordes för. None utan WFS."""
    if not wfs:
        return None
    tables: dict[str, dict] = {}
    for entry in layers:
        layer = layer_in_group(group, entry["tabell"])
        if layer is None:
            continue
        latest = None
        if layer.fields().indexOf(CHANGED_FIELD) >= 0:
            value, ok = layer.aggregate(QgsAggregateCalculator.Aggregate.Max, CHANGED_FIELD)
            latest = _iso(value) if ok else None
        count = layer.featureCount()
        tables[f"{workspace}:{entry['lager']}"] = {"antal": count if count >= 0 else None, "senast": latest}
    return {"wfs": wfs, "exporterad": datetime.now().replace(microsecond=0).isoformat(), "lager": tables}


def style_notes(problems: list[str]) -> str:
    """Stycket i LASMIG.txt om det QGIS hoppade över i stilarna (tomt utan sådant)."""
    if not problems:
        return ""
    lines = "\n".join(f"   - {p}" for p in problems)
    return (f"\nOBS: QGIS kunde inte föra över allt i planens stil till stilfilerna (SLD). Det som står nedan saknas "
            f"i GeoServer; ändra stilen i QGIS (till exempel ett enklare uttryck i etiketten) och exportera igen.\n"
            f"{lines}\n")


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


def write_styles(group, folder: Path, names: Optional[dict[str, str]] = None,
                 problems: Optional[list[str]] = None) -> tuple[list[Path], int]:
    """Skriver en stilfil (SLD) per innehållslager, anpassad för GeoServer (``sld.for_geoserver``), och planens egna
    punktsymboler (SVG) bredvid. ``names`` (lagrets namn i modellen -> filnamn utan .sld) väljer lagren; utan den
    skrivs alla lager med modellens namn. Det QGIS hoppar över i SLD-exporten (till exempel en etikett med ett
    uttryck som SLD inte kan uttrycka) läggs i ``problems``, ett per lager och meddelande, så att det kan visas: annars
    saknas det tyst i GeoServer. Returnerar filerna och antalet SVG-filer."""
    folder.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    images: dict[str, bytes] = {}
    for layer_def in model.CONTENT_LAYERS:
        if names is not None and layer_def.name not in names:
            continue
        layer = layer_in_group(group, layer_def.name)
        if layer is None:
            continue
        context = QgsSldExportContext()
        text = sld.for_geoserver(layer.exportSldStyleV3(context).toString(), files=images)
        if problems is not None:
            problems.extend(f"{layer.name()}: {message}" for message in [*context.errors(), *context.warnings()])
        target = folder / f"{(names or {}).get(layer_def.name, layer_def.name)}.sld"
        target.write_text(text, encoding="utf-8")
        written.append(target)
    for name, data in sorted(images.items()):
        target = folder / name
        target.write_bytes(data)
        written.append(target)
    return written, len(images)


def map_notes(projection: str, background: kartval.Background, checked: bool) -> str:
    """Stycket i LASMIG.txt om kartans koordinatsystem, bakgrunden och kontrollen av att planen inte ändrats."""
    text = (f"\nKartan: {kartval.NAMES.get(projection, projection)} ({projection}), bakgrund {background.describe()}.\n")
    if not background.is_osm:
        text += (f"   Bakgrundens WMS måste kunna rita i {projection} och nås från sidan. Kräver den inloggning\n"
                 f"   (som Lantmäteriets kartor), lägg den bakom en proxy på servern, så att uppgifterna inte står\n"
                 f"   i sidan.\n")
    if checked:
        text += ("   Sidan jämför planen i GeoServer med exporten (antalet objekt och senaste ändringen, genom WFS) och\n"
                 "   visar en upplysning om planen har ändrats efteråt: exportera då webbkartan igen.\n")
    return text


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
           workspace: str = DEFAULT_WORKSPACE, projection: str = kartval.DEFAULT_PROJECTION,
           background: kartval.Background = kartval.Background(), problems: Optional[list[str]] = None,
           appearance: Optional[utseende.Appearance] = None) -> Path:
    """Skriver Origo-paketet i ``folder`` (``webb/`` och ``geoserver/``). Det QGIS hoppar över i stilarna läggs i
    ``problems`` (se ``write_styles``) och i LASMIG.txt. Returnerar sidans ``index.html``."""
    kartval.projection(projection)  # ett okänt koordinatsystem stoppar exporten innan något skrivs
    problems = [] if problems is None else problems
    folder = Path(folder)
    web = folder / WEB_FOLDER
    index = webbkarta.export(group, document_path, web, appearance)
    plan = json.loads((web / webbkarta.DATA_NAME).read_text(encoding="utf-8"))
    plan_store = plan_storage(group)
    layers = plan_layers(plan, isinstance(plan_store, storage.PostgisStorage))
    if not layers:
        raise ValueError("Planen har inget innehåll med geometri")
    index.write_text(page(index.read_text(encoding="utf-8")), encoding="utf-8")
    config_json = origo_config(plan, layers, wms, workspace, projection, background)
    (web / "index.json").write_text(json.dumps(config_json, ensure_ascii=False, indent=1), encoding="utf-8")
    check = change_check(group, layers, workspace, kartval.wfs_for(wms))
    (web / "teman.json").write_text(json.dumps(themes(layers, workspace, background, check), ensure_ascii=False,
                                               indent=1), encoding="utf-8")
    for name in ("origo.js", "origo.css"):
        shutil.copyfile(ORIGO / name, web / name)
    config = folder / GEOSERVER_FOLDER
    write_styles(group, config, {layer["tabell"]: layer["lager"] for layer in layers}, problems)
    (config / LAYER_LIST).write_text(json.dumps(layers, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copyfile(ORIGO / SCRIPT, config / SCRIPT)
    (folder / README).write_text(_readme(plan, layers, wms, workspace, plan_store)
                                 + map_notes(projection, background, check is not None) + style_notes(problems),
                                 encoding="utf-8")
    return index
