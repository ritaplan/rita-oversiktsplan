"""Hajk-paketet: webbkartans textdel bredvid en Hajk-karta, med planens lager från GeoServer.

Paketet är en mapp med tre delar:

- ``webb/`` läggs på samma server som Hajk: webbkartan (texten, planens data, bilderna) med Hajk i kartdelen
  (``index.html``; Hajk är en egen app och ligger i en iframe), ``hajk.json`` (kartan i Hajk, vilka lager i GeoServer
  som hör till vilket tema i texten, ritordningen och kartans projektion), ``hajk.js``/``hajk.css`` och ``proj4.js``.
- ``hajk/``: kartan (``<karta>.json``: SWEREF 99 TM, OpenStreetMap och planens lager som ETT WMS-lager) och lagret
  (``lager.json``) för Hajks App_Data, och ``installera_i_hajk.py``, som lägger in dem.
- ``geoserver/``: som i Origo-paketet (stilarna, lagerlistan och ``konfigurera_geoserver.py``).

Sidan når kartan i iframen genom Hajks publika API (``window.hajkPublicApi.olMap``), vilket bara går när sidan och Hajk
har samma ursprung. Samma regler som i det arkiverade ``rita-oversiktsplan-hajk`` (``skapa_sida.py``)."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
from pathlib import Path

from typing import Optional

from . import kartval, storage, utseende, webbkarta
from .origo import (GEOSERVER_FOLDER, LAYER_LIST, ORIGO, README, SCRIPT, change_check, layer_info, map_notes,
                    plan_layers, style_notes, write_styles, _boundary)
from .project import plan_storage

HAJK = webbkarta.VIEWER / "hajk"
WEB_FOLDER = "webb"
HAJK_FOLDER = "hajk"
SETUP = "hajk.json"
LAYER_FILE = "lager.json"
INSTALL = "installera_i_hajk.py"
TEMPLATE = "karta-mall.json"
PAGE_FILES = ("hajk.js", "hajk.css", "proj4.js", "LICENSE-proj4.md")
DEFAULT_ADDRESS = "/hajk/"
DEFAULT_MAP = "oversiktsplan"
DEFAULT_WORKSPACE = "oversiktsplan"
MAP_NAME = re.compile(r"^[A-Za-z0-9_-]+$")

# Kartan i SWEREF 99 TM (förvalet) eller en lokal zon, med samma upplösningar som Origo-kartan. GeoServer räknar om
# planens lager.
PROJECTION = kartval.DEFAULT_PROJECTION
RESOLUTIONS = kartval.RESOLUTIONS
ORIGIN = kartval.ORIGIN
EXTENT = kartval.EXTENT


def base(address: str) -> str:
    return address if address.endswith("/") else address + "/"


def default_wms(address: str, workspace: str) -> str:
    """GeoServers WMS genom Hajks proxy (``PROXY_GEOSERVER`` i Hajks .env): samma ursprung som Hajk."""
    return f"{base(address)}api/v2/proxy/geoserver/{workspace}/wms"


def layer_id(map_name: str) -> str:
    return f"{map_name}_plan"


def background_id(map_name: str) -> str:
    return f"{map_name}_bakgrund"


def check_map_name(map_name: str) -> None:
    if not MAP_NAME.fullmatch(map_name):  # inte match: $ godtar en avslutande radbrytning
        raise ValueError(f"Kartans namn i Hajk ({map_name!r}) får bara ha bokstäver a–z, siffror, - och _")


def page_setup(layers: list[dict], workspace: str, address: str, map_name: str, projections: list[dict],
               projection: str = PROJECTION, background: kartval.Background = kartval.Background(),
               check: Optional[dict] = None) -> dict:
    """hajk.json för hajk.js: Hajks karta i iframen, lagret, ritordningen, tema (gruppen i plan.json) -> lagernamn,
    kartans projektion (textkartans OpenLayers känner bara till EPSG:3857 och EPSG:4326), bakgrunden (tonas ned) och
    kontrollen av att planen inte ändrats efter exporten (``origo.change_check``)."""
    themes: dict[str, list[str]] = {}
    for layer in layers:
        themes.setdefault(layer["grupp"], []).append(f"{workspace}:{layer['lager']}")
    return {
        "karta": f"{base(address)}?m={map_name}&clean=true",
        "lager": f"{workspace}:{_boundary(layers)}",
        "ordning": [f"{workspace}:{l['lager']}" for l in layers],
        "teman": themes,
        "lagerinfo": layer_info(layers, workspace),
        "projektioner": [{"code": p["code"], "definition": p["definition"]} for p in projections
                         if p["code"] == projection],
        "bakgrund": background.as_setup(),
        **({"kontroll": check} if check else {}),
    }


def hajk_layer(layers: list[dict], workspace: str, wms: str, map_name: str, title: str,
               projection: str = PROJECTION) -> dict:
    """Planens lager i Hajk (layers.json, wmslayers): ETT WMS-lager som en enda bild, där hajk.js byter lagerlistan
    (LAYERS) efter temat i texten. Ett lager per tabell som rutor ger ett tjugotal anrop per kartbild."""
    name = f"{workspace}:{_boundary(layers)}"
    return {
        "id": layer_id(map_name), "caption": title, "url": wms, "owner": "", "date": "", "content": "",
        "legend": "", "projection": projection, "layers": [name],
        "layersInfo": [{"id": name, "caption": title, "legend": "", "infobox": "", "style": "", "queryable": False}],
        "searchFields": None, "displayFields": None, "visibleAtStart": True,
        "tiled": False, "singleTile": True, "opacity": 1, "imageFormat": "image/png", "serverType": "geoserver",
        "attribution": "", "searchUrl": "", "searchPropertyName": "", "searchDisplayName": "",
        "searchOutputFormat": "", "searchGeometryField": "", "infoVisible": False, "infoTitle": "", "infoText": "",
        "infoUrl": "", "infoUrlText": "", "infoOwner": "", "version": "1.3.0", "infoFormat": "application/json",
        "zIndex": None,
    }


def background_layer(background: kartval.Background, map_name: str, projection: str = PROJECTION) -> dict:
    """En bakgrundskarta från WMS i Hajk (layers.json, wmslayers): som rutor, så att webbläsaren kan spara dem."""
    return {
        "id": background_id(map_name), "caption": "Bakgrundskarta", "url": background.url, "owner": "", "date": "",
        "content": "", "legend": "", "projection": projection, "layers": [background.layer],
        "layersInfo": [{"id": background.layer, "caption": "Bakgrundskarta", "legend": "", "infobox": "",
                        "style": "", "queryable": False}],
        "searchFields": None, "displayFields": None, "visibleAtStart": True,
        "tiled": True, "singleTile": False, "opacity": 1, "imageFormat": "image/png", "serverType": "geoserver",
        "attribution": background.credit(), "searchUrl": "", "searchPropertyName": "", "searchDisplayName": "",
        "searchOutputFormat": "", "searchGeometryField": "", "infoVisible": False, "infoTitle": "", "infoText": "",
        "infoUrl": "", "infoUrlText": "", "infoOwner": "", "version": "1.3.0", "infoFormat": "application/json",
        "zIndex": None,
    }


def hajk_map(template: dict, map_name: str, title: str, projection: str = PROJECTION,
             background: kartval.Background = kartval.Background()) -> dict:
    """Kartan i Hajk: koordinatsystemet, bakgrunden (OpenStreetMap eller en WMS) och planens lager, utan Hajks egna
    verktyg (textkartan har egen teckenförklaring, info och knappen Hela planen). Kartan visas i textkartans iframe
    med ``clean=true``."""
    config = copy.deepcopy(template)
    config["map"].update({
        "title": title, "projection": projection, "resolutions": RESOLUTIONS, "origin": ORIGIN, "extent": EXTENT,
        "center": kartval.projection(projection)["center"], "zoom": 1, "minZoom": 0,
        "maxZoom": len(RESOLUTIONS) - 1,
        "mapselector": False, "mapcleaner": False, "mapresetter": False, "drawerVisible": False,
        "drawerPermanent": False, "drawerVisibleMobile": False, "showCookieNotice": False,
        "showCookieNoticeButton": False, "confirmOnWindowClose": False, "enableAppStateInHash": False,
        "showThemeToggler": False, "showRecentlyUsedPlugins": False, "introductionEnabled": False,
    })
    config["tools"] = [tool for tool in config["tools"] if tool["type"] == "layerswitcher"]
    options = config["tools"][0]["options"]
    options.update({
        "groups": [{
            "id": f"{map_name}-grupp", "type": "group", "name": title, "toggled": True, "expanded": True,
            "infogroupvisible": False, "infogrouptitle": "", "infogrouptext": "", "infogroupurl": "",
            "infogroupurltext": "", "infogroupopendatalink": "", "infogroupowner": "", "parent": "-1",
            # lågt i ritordningen: textkartans markering och namn (zIndex 100 och 101) ritas ovanpå
            "layers": [{"id": layer_id(map_name), "drawOrder": 1, "visibleAtStart": True, "infobox": ""}],
            "groups": [],
        }],
        "baselayers": [] if background.is_osm else [{
            "id": background_id(map_name), "visibleAtStart": True, "drawOrder": 0, "infobox": ""}],
        "enableOSM": background.is_osm, "OSMVisibleAtStart": background.is_osm, "quickAccessPresets": [],
        "enableQuickAccessPresets": False, "showQuickAccess": False, "dropdownThemeMaps": False,
    })
    return config


def versioned(name: str) -> str:
    """Filens adress med en version ur innehållet (``hajk.js?v=1a2b3c4d``): webbläsaren hämtar filen igen när den har
    ändrats, i stället för att använda en gammal kopia ur sin cache."""
    return f"{name}?v={hashlib.sha1((HAJK / name).read_bytes()).hexdigest()[:8]}"


def page(index_html: str) -> str:
    """Webbkartans index.html med Hajk i kartdelen. ``data-annan-karta`` gör att webbkartan inte startar sin egen
    karta; hajk.js startar textkartan med Hajks karta (i en iframe i #karta). proj4.js före textkarta.js."""
    replacements = [
        ('<html lang="sv">', '<html lang="sv" data-annan-karta>'),
        ('<link rel="stylesheet" href="textkarta.css">',
         f'<link rel="stylesheet" href="textkarta.css">\n  <link rel="stylesheet" href="{versioned("hajk.css")}">'),
        ('<script defer src="textkarta.js"></script>',
         f'<script defer src="{versioned("proj4.js")}"></script>\n  <script defer src="textkarta.js"></script>\n'
         f'  <script defer src="{versioned("hajk.js")}"></script>'),
    ]
    for old, new in replacements:
        if old not in index_html:
            raise ValueError(f"Webbkartans index.html ser inte ut som väntat (saknar {old!r})")
        index_html = index_html.replace(old, new)
    return index_html


def _readme(plan: dict, layers: list[dict], address: str, wms: str, workspace: str, map_name: str,
            plan_store) -> str:
    postgis = isinstance(plan_store, storage.PostgisStorage)
    schema = plan_store.schema if postgis else "<schemat där planen ligger i PostGIS>"
    where = ("Planen ligger i PostGIS" + (f" (schemat {schema})." if postgis else ".")) if postgis else (
        "Planen ligger i en GeoPackage-fil. Lägg den i PostGIS först (Databashanteraren i Rita Översiktsplan), så att "
        "GeoServer kan läsa den; tabellnamnen i paketet är då PostGIS-namnen.")
    return f"""Hajk-paket för {plan.get('titel') or 'översiktsplanen'}
Skapat med Rita Översiktsplan. Förhandsversion: provat med en påhittad plan, Hajk 4.3 (Node-backend) och GeoServer 3.0.2.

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

2. Hajks proxy till GeoServer
   Kartan hämtar GeoServers bilder genom Hajk: {wms}
   Skriv GeoServers adress, sedd från Hajk, i Hajks .env och starta om Hajk:

     PROXY_GEOSERVER=http://127.0.0.1:8080/geoserver

3. Kartan i Hajk (mappen hajk/)
   Lägg in kartan {map_name} och lagret {layer_id(map_name)} i Hajks App_Data (där layers.json ligger):

     python {INSTALL} --app-data <Hajks App_Data>

   Det kan köras om: lager med samma id byts ut.

4. Webbservern (mappen webb/)
   Lägg webb/ på samma server som Hajk (samma adress och port), annars kommer sidan inte åt kartan i Hajk. Sidan
   öppnar Hajk på {base(address)}?m={map_name}. Med Hajk i Docker kan mappen monteras i Hajks klient, till exempel:

     docker run ... -v <mappen>/webb:/usr/app/static/client/sidor/{map_name}:ro ... ghcr.io/hajkmap/hajk:4.3

   Då nås sidan på {base(address)}sidor/{map_name}/.

Mapparna geoserver/ och hajk/ ska inte läggas på webbservern.
"""


def _previous_map(layer_file: Path) -> Optional[str]:
    """Kartans namn i en tidigare exports lager.json (ett lager, eller en lista med planens lager och bakgrunden)."""
    try:
        stored = json.loads(layer_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for entry in stored if isinstance(stored, list) else [stored]:
        old_id = entry.get("id", "") if isinstance(entry, dict) else ""
        if old_id.endswith("_plan") and MAP_NAME.fullmatch(old_id[:-5]):
            return old_id[:-5]
    return None


def export(group, document_path: str | Path, folder: str | Path, address: str = DEFAULT_ADDRESS,
           map_name: str = DEFAULT_MAP, workspace: str = DEFAULT_WORKSPACE,
           projection: str = PROJECTION, background: kartval.Background = kartval.Background(),
           problems: Optional[list[str]] = None,
           appearance: Optional[utseende.Appearance] = None) -> Path:
    """Skriver Hajk-paketet i ``folder`` (``webb/``, ``hajk/`` och ``geoserver/``). Det QGIS hoppar över i stilarna
    läggs i ``problems`` (se ``origo.write_styles``) och i LASMIG.txt. Returnerar sidans ``index.html``."""
    check_map_name(map_name)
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
    title = plan.get("titel") or "Översiktsplanen"
    template = json.loads((HAJK / TEMPLATE).read_text(encoding="utf-8"))
    wms = default_wms(address, workspace)

    index.write_text(page(index.read_text(encoding="utf-8")), encoding="utf-8")
    check = change_check(group, layers, workspace, kartval.wfs_for(wms))
    setup = page_setup(layers, workspace, address, map_name, template["projections"], projection, background, check)
    (web / SETUP).write_text(json.dumps(setup, ensure_ascii=False, indent=1), encoding="utf-8")
    for name in PAGE_FILES:
        shutil.copyfile(HAJK / name, web / name)

    hajk_folder = folder / HAJK_FOLDER
    hajk_folder.mkdir(parents=True, exist_ok=True)
    old_map = _previous_map(hajk_folder / LAYER_FILE)
    if old_map is not None:  # en karta med ett annat namn från en tidigare export: installera_i_hajk.py vill ha en
        (hajk_folder / f"{old_map}.json").unlink(missing_ok=True)
    (hajk_folder / f"{map_name}.json").write_text(
        json.dumps(hajk_map(template, map_name, title, projection, background), ensure_ascii=False, indent=2),
        encoding="utf-8")
    plan_layer = hajk_layer(layers, workspace, wms, map_name, title, projection)
    # ett lager (som förr) med OpenStreetMap, annars en lista med planens lager och bakgrunden
    stored = plan_layer if background.is_osm else [plan_layer, background_layer(background, map_name, projection)]
    (hajk_folder / LAYER_FILE).write_text(json.dumps(stored, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copyfile(HAJK / INSTALL, hajk_folder / INSTALL)

    config = folder / GEOSERVER_FOLDER
    write_styles(group, config, {layer["tabell"]: layer["lager"] for layer in layers}, problems)
    (config / LAYER_LIST).write_text(json.dumps(layers, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copyfile(ORIGO / SCRIPT, config / SCRIPT)
    (folder / README).write_text(_readme(plan, layers, address, wms, workspace, map_name, plan_store)
                                 + map_notes(projection, background, check is not None) + style_notes(problems),
                                 encoding="utf-8")
    return index
