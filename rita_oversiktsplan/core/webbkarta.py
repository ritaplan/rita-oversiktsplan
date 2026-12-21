"""Webbkarta där texten styr kartan (första prov): planhandlingen som webbtext bredvid en karta som följer
läsningen.

Exporten skriver en mapp som går att lägga på vilken webbserver som helst:

* ``index.html``, ``textkarta.js``, ``textkarta.css`` och ``vendor/`` (OpenLayers), kopierade från pluginets mapp
  ``webbkarta``,
* ``planhandling.html``: planhandlingens text som HTML, gjord direkt ur Word-dokumentet med bokmärken (se
  :mod:`planhandling_html`). Varje rubrik med ett bokmärke ``op_…`` blir ett avsnitt med bokmärket som id. Texten
  bryts om efter fönstrets bredd, som en vanlig webbsida,
* ``bilder/``: dokumentets bilder (PNG, JPEG, GIF och WebP; andra format blir sin alternativtext),
* ``plan.json``: planens innehåll (GeoJSON i EPSG:3857), avsnitten med rubrik och kopplade objekt, och
  teckenförklaringen.

Symbolerna tas direkt ur lagrens stil i QGIS (enkla symboler, egna SVG-punkter och pilspetsar), så att webbkartan ser
ut som i QGIS med planens egna symboler (symbolhanteraren). Stilen läses i skala :data:`SCALE`, kommunkartan.

Kopplingarna är planens: ``dokumentavsnitt`` för den valda planhandlingen (se :mod:`documents`). Ett avsnitt som bara
gäller hela planen, eller som saknar kopplingar, visar hela planen i kartan."""
from __future__ import annotations

import base64
import html
import json
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from qgis.core import (QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsExpressionContext,
                       QgsExpressionContextUtils, QgsFeature, QgsFeatureRequest, QgsGeometry, QgsProject,
                       QgsRenderContext, QgsWkbTypes)

from . import documents, model, planhandling, planhandling_html, styles, symbol_settings, symbology, utseende
from .content import plain
from .project import layer_in_group

VIEWER = Path(__file__).resolve().parent.parent / "webbkarta"
VIEWER_FILES = ("index.html", "textkarta.js", "textkarta.css", "vendor/ol.js", "vendor/ol.css",
                "vendor/LICENSE-openlayers.txt")
# filer från tidigare versioner av webbkartan (PDF-visningen) som tas bort när mappen skrivs om
OLD_FILES = ("planhandling.pdf", "vendor/pdf.min.mjs", "vendor/pdf.worker.min.mjs", "vendor/LICENSE-pdfjs.txt")
TEXT_NAME = "planhandling.html"
IMAGE_FOLDER = "bilder"
DATA_NAME = "plan.json"
SCRIPT_NAME = "plan.js"  # samma data och texten, för en sida som öppnas direkt från disken
SCALE = 100_000  # stilen i kommunkartan
WEB_CRS = "EPSG:3857"
PRECISION = 1  # decimaler i meter (EPSG:3857)
BOOKMARK_PREFIX = "op_"
GEOMETRY_NAMES = {"MultiPolygon": "yta", "MultiLineString": "linje", "Point": "punkt"}
_OWN_IMAGE = re.compile(r"bild\d+\.(png|jpg|gif|webp)")
STATUS_GREY = (150, 150, 150)  # användningsstatusens förklaring: en neutral färg, så att bara styrka och kant syns
STATUS_TEXTS = {
    "befintlig": "Befintlig: blek färg, ingen kant",
    "utvecklad": "Utvecklad: full färg, streckad kant",
    "ny": "Ny: mättad färg, kraftig kant (även en yta med etapp i utbyggnadsordningen)",
}


@dataclass
class DocumentCheck:
    """Dokumentets bokmärken jämförda med planens kopplingar."""
    bookmarks: list[str]  # op_-bokmärken på rubrikerna i dokumentet
    linked: list[str]  # bokmärken i planen som har kopplingar till objekt
    missing: list[str] = field(default_factory=list)  # kopplade i planen men saknas i dokumentet
    error: str = ""  # dokumentet gick inte att läsa

    @property
    def ok(self) -> bool:
        return not self.error and bool(self.bookmarks) and not self.missing

    def summary(self) -> str:
        if self.error:
            return f"Dokumentet går inte att läsa: {self.error}"
        if not self.bookmarks:
            return ("Dokumentet har inga bokmärken som börjar med op_. Välj den kopia som Skapa bokmärken i "
                    "planhandling har sparat.")
        lines = [f"Dokumentet har {len(self.bookmarks)} avsnitt med bokmärken, och {len(self.linked)} avsnitt är "
                 "kopplade till planens innehåll."]
        if self.missing:
            lines.append(f"{len(self.missing)} kopplade avsnitt finns inte i dokumentet (är det den senaste kopian "
                         "med bokmärken?).")
        return " ".join(lines)


def document_bookmarks(document_path: str | Path) -> list[str]:
    """Bokmärkena ``op_…`` på dokumentets rubriker, i dokumentets ordning."""
    document = planhandling.read(document_path, [])
    return [s.bookmark for s in document.sections if s.bookmark and s.bookmark.startswith(BOOKMARK_PREFIX)]


def check_document(group, document_path: str | Path) -> DocumentCheck:
    links = documents.read_links(group, document_path)
    linked = [bookmark for bookmark, section in links.items() if section.identities]
    try:
        found = document_bookmarks(document_path)
    except (planhandling.DocxError, OSError, ValueError) as error:
        return DocumentCheck([], linked, error=str(error))
    return DocumentCheck(found, linked, [b for b in linked if b not in set(found)])


def _headings(group) -> dict[str, str]:
    layer = layer_in_group(group, documents.BOOKMARK_TABLE)
    if layer is None:
        return {}
    return {str(f["avsnittsbokmarke_id"]): plain(f["avsnittsbokmarke_text"]) or "" for f in layer.getFeatures()}


# -- symbolerna ur QGIS --------------------------------------------------------------------------------------------------
def _color(color) -> list:
    return [color.red(), color.green(), color.blue(), round(color.alphaF(), 3)]


def _mm(value) -> float:
    return round(float(value), 2)


def _dash(properties: dict) -> list[float]:
    if properties.get("use_custom_dash") != "1" or not properties.get("customdash"):
        return []
    return [_mm(part) for part in properties["customdash"].split(";") if part]


def _svg_text(path: str) -> Optional[str]:
    if not path.startswith("base64:"):
        return None
    return base64.b64decode(path[len("base64:"):]).decode("utf-8")


def symbol_parts(symbol, svgs: dict[str, str]) -> list[dict]:
    """Symbolens lager som enkla beskrivningar för visaren (mått i mm). Egna SVG-punkter läggs i ``svgs``."""
    parts = []
    for index in range(symbol.symbolLayerCount()):
        layer = symbol.symbolLayer(index)
        kind = layer.layerType()
        properties = layer.properties()
        if kind == "SimpleFill":
            parts.append({"typ": "yta", "farg": _color(layer.color())})
        elif kind == "SimpleLine":
            parts.append({"typ": "linje", "farg": _color(layer.color()), "bredd": _mm(layer.width()),
                          "streck": _dash(properties), "inat": _mm(layer.offset() or 0)})
        elif kind == "SimpleMarker":
            parts.append({"typ": "punkt", "form": properties.get("name", "circle"), "vinkel": _mm(layer.angle()),
                          "storlek": _mm(layer.size()), "farg": _color(layer.color()),
                          "kant": _color(layer.strokeColor()), "kantbredd": _mm(layer.strokeWidth())})
        elif kind == "SvgMarker":
            text = _svg_text(layer.path())
            if text is None:
                continue
            from .svg_symbols import file_name
            name = file_name(text)
            svgs[name] = text
            parts.append({"typ": "svg", "svg": name, "storlek": _mm(layer.size()), "vinkel": _mm(layer.angle())})
        elif kind == "MarkerLine":
            sub = layer.subSymbol()
            head = sub.symbolLayer(0) if sub is not None and sub.symbolLayerCount() else None
            if head is None:
                continue
            from qgis.core import Qgis
            placement = layer.placements()
            end = "slut" if placement & Qgis.MarkerLinePlacement.LastVertex else "start"
            parts.append({"typ": "pil", "ande": end, "storlek": _mm(head.size()), "farg": _color(head.color())})
    return parts


def _matching_symbols(rule, feature, context: QgsRenderContext) -> list:
    """Symbolerna för objektet i en regelbaserad stil. ELSE-regler gäller bara när ingen annan regel på samma nivå
    passar (QGIS egen ``symbolsForFeature`` räknar dem alltid)."""
    found = []
    children = list(rule.children())
    normal = [child for child in children if not child.isElse()]
    hit = False
    for child in normal:
        if child.isScaleOK(SCALE) and child.isFilterOK(feature, context):
            hit = True
            if child.symbol() is not None:
                found.append(child.symbol())
            found += _matching_symbols(child, feature, context)
    if not hit:
        for child in children:
            if child.isElse() and child.isScaleOK(SCALE):
                if child.symbol() is not None:
                    found.append(child.symbol())
                found += _matching_symbols(child, feature, context)
    return found


def _symbols_for(renderer, feature, context: QgsRenderContext) -> list:
    kind = renderer.type()
    if kind == "RuleRenderer":
        return _matching_symbols(renderer.rootRule(), feature, context)
    if kind == "categorizedSymbol":
        value = feature[renderer.classAttribute()]
        value = None if plain(value) is None else str(value)
        categories = renderer.categories()
        for category in categories:
            if category.value() is not None and category.value() != "" and str(category.value()) == value:
                return [category.symbol().clone()]  # kategorierna är tillfälliga kopior
        return [c.symbol().clone() for c in categories if c.value() is None or c.value() == ""][:1]
    if kind == "singleSymbol":
        return [renderer.symbol()]
    return []


# -- exporten ----------------------------------------------------------------------------------------------------------
def plan_data(group, document_path: str | Path, toc: Optional[list[tuple[Optional[str], str, int]]] = None) -> dict:
    """Allt visaren behöver utom texten: planens uppgifter, objekten med symbol, avsnitten och teckenförklaringen.
    ``toc``: dokumentets rubriker ``[(bokmärke, rubrik, nivå)]`` (:func:`planhandling_html.content`), som ger
    avsnittens ordning och nivå."""
    plan_layer = layer_in_group(group, model.OVERSIKTSPLAN.name)
    plan = next(plan_layer.getFeatures(), None) if plan_layer is not None else None
    transform = None
    svgs: dict[str, str] = {}
    features, legend, seen = [], [], set()
    used_statuses: set[str] = set()
    extent = None
    with styles.overridden(symbol_settings.read(group)):
        for layer_def in model.CONTENT_LAYERS:
            layer = layer_in_group(group, layer_def.name)
            if layer is None or layer.renderer() is None:
                continue
            if transform is None:
                transform = QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem(WEB_CRS),
                                                   QgsProject.instance())
            context = QgsRenderContext()
            context.setRendererScale(SCALE)
            expression_context = QgsExpressionContext()
            expression_context.appendScopes(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
            context.setExpressionContext(expression_context)
            renderer = layer.renderer().clone()  # en kopia, så att lagrets egen stil inte startas här
            renderer.startRender(context, layer.fields())
            category = layer_def.category
            value_field = styles.field_for(category.key)
            try:
                for feature in layer.getFeatures(QgsFeatureRequest()):
                    if not feature.hasGeometry() or feature.geometry().isEmpty():
                        continue
                    expression_context.setFeature(feature)
                    parts = []
                    for symbol in _symbols_for(renderer, feature, context):
                        parts += symbol_parts(symbol, svgs)
                    geometry = QgsGeometry(feature.geometry())
                    geometry.transform(transform)
                    if extent is None:
                        extent = geometry.boundingBox()
                    else:
                        extent.combineExtentWith(geometry.boundingBox())
                    value = plain(feature[value_field]) if feature.fields().indexOf(value_field) >= 0 else None
                    identity = plain(feature["objektidentitet"])
                    status = usage_status(feature) if category.key == symbology.LAND_USE else None
                    if status:
                        used_statuses.add(status)
                    features.append({
                        "type": "Feature",
                        "geometry": json.loads(geometry.asJson(PRECISION)),
                        "properties": {"id": str(identity or ""), "grupp": category.key, "gruppnamn": category.alias,
                                       "varde": value or "", "namn": plain(feature["namn"]) or "",
                                       "geometri": GEOMETRY_NAMES.get(layer_def.geometry, ""),
                                       "symbol": parts, **({"status": status} if status else {})},
                    })
                    key = (category.key, value or "", GEOMETRY_NAMES.get(layer_def.geometry, ""))
                    if key not in seen and category.key != model.PLAN_AREA_KEY:
                        seen.add(key)
                        if status or (category.key == symbology.LAND_USE and _has_stage(feature)):
                            # teckenförklaringen visar värdets färg utan status (statusen förklaras för sig)
                            parts = _plain_parts(renderer, feature, context, expression_context, svgs)
                        legend.append({"grupp": category.key, "gruppnamn": category.alias, "varde": value or "",
                                       "geometri": key[2], "symbol": parts})
            finally:
                renderer.stopRender(context)
    sections = _sections(group, document_path, toc)
    return {
        "format": "rita-oversiktsplan-webbkarta", "version": 2,
        "titel": (plain(plan["planens_titel"]) if plan is not None else None) or "Översiktsplan",
        "kommun": (plain(plan["kommunnamn"]) if plan is not None else None) or "",
        "text": TEXT_NAME,
        "crs": WEB_CRS,
        "utbredning": [round(v, 1) for v in (extent.xMinimum(), extent.yMinimum(), extent.xMaximum(),
                                             extent.yMaximum())] if extent is not None else None,
        "avsnitt": sections,
        "objekt": {"type": "FeatureCollection", "features": features},
        "teckenforklaring": sorted(legend, key=lambda e: (_order(e["grupp"]), e["varde"])),
        **({"anvandningsstatus": status_legend(used_statuses, svgs)} if used_statuses else {}),
        "svg": svgs,
    }


def usage_status(feature) -> Optional[str]:
    """Användningsstatusen som kartan ritar (``symbology.status_filters``): befintlig, utvecklad eller ny, ny också för
    en yta med etapp men utan status; kommunens egna ord och ingen status ger None."""
    fields = feature.fields()
    if fields.indexOf(model.STATUS_FIELD) < 0:
        return None
    status = plain(feature[model.STATUS_FIELD])
    if status:
        return model.recognized_status(status)
    return "ny" if _has_stage(feature) else None


def _has_stage(feature) -> bool:
    return feature.fields().indexOf(symbology.STAGE_FIELD) >= 0 and bool(plain(feature[symbology.STAGE_FIELD]))


def _plain_parts(renderer, feature, context, expression_context, svgs) -> list[dict]:
    """Symbolen för objektets värde utan användningsstatus och etapp."""
    copy = QgsFeature(feature)
    for name in (model.STATUS_FIELD, symbology.STAGE_FIELD):
        if copy.fields().indexOf(name) >= 0:
            copy[name] = None
    expression_context.setFeature(copy)
    parts = []
    for symbol in _symbols_for(renderer, copy, context):
        parts += symbol_parts(symbol, svgs)
    expression_context.setFeature(feature)
    return parts


def status_legend(used: set[str], svgs: dict[str, str]) -> list[dict]:
    """Förklaringen av användningsstatusen i lagerpanelen: en yta i neutral grå per status som planen använder."""
    group = styles.group_for(symbology.LAND_USE)
    grey = styles.Style(STATUS_GREY, filled=True)
    return [{"status": status, "text": STATUS_TEXTS[status], "geometri": "yta",
             "symbol": symbol_parts(symbology.status_symbol(grey, group, QgsWkbTypes.GeometryType.PolygonGeometry,
                                                            status), svgs)}
            for status in model.STATUS_SUGGESTIONS if status in used]


def _order(key: str) -> int:
    keys = [c.key for c in model.CATEGORIES]
    return keys.index(key) if key in keys else len(keys)


def _sections(group, document_path, toc: Optional[list[tuple[Optional[str], str, int]]]) -> list[dict]:
    """Avsnitten i dokumentets ordning, med nivå (1 = Rubrik 1). Kopplade avsnitt som inte finns i dokumentet kommer
    sist (de saknar text i webbkartan)."""
    links = documents.read_links(group, document_path)
    headings = _headings(group)
    whole_plan = documents.plan_identity(group)
    in_document = [(bookmark, heading, level) for bookmark, heading, level in (toc or []) if bookmark]
    known = {bookmark for bookmark, _, _ in in_document}
    in_document += [(bookmark, "", 1) for bookmark in links if bookmark not in known]
    sections = []
    for bookmark, heading, level in in_document:
        section = links.get(bookmark)
        identities = sorted(i for i in (section.identities if section else set()) if i != whole_plan)
        sections.append({"bokmarke": bookmark,
                         "rubrik": heading or (section.heading if section else "") or headings.get(bookmark, ""),
                         "avsnittstyp": section.type if section else "", "objekt": identities,
                         "helaPlanen": bool(section and whole_plan in section.identities),
                         "niva": level})
    return sections


def plan_title(group) -> str:
    """Planens titel, som webbkartan visar i toppfältet om ingen egen rubrik är vald."""
    layer = layer_in_group(group, model.OVERSIKTSPLAN.name)
    plan = next(layer.getFeatures(), None) if layer is not None else None
    return (plain(plan["planens_titel"]) if plan is not None else None) or "Översiktsplan"


def export(group, document_path: str | Path, folder: str | Path,
           appearance: Optional[utseende.Appearance] = None) -> Path:
    """Skriver webbkartan i ``folder`` (skapas vid behov; visarens filer skrivs över). ``appearance`` är en egen
    rubrik, logotyp och egna färger (se :mod:`utseende`). Returnerar ``index.html``."""
    if appearance is not None:  # innan något skrivs
        problem = utseende.logo_problem(appearance.logo) or utseende.font_problem(appearance.font, appearance.font_file)
        if problem:
            raise ValueError(problem)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in VIEWER_FILES:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(VIEWER / name, target)
    for name in OLD_FILES:
        (folder / name).unlink(missing_ok=True)
    links = documents.read_links(group, document_path)
    types = {bookmark: section.type for bookmark, section in links.items() if section.type}
    media: dict[str, bytes] = {}
    title, text, toc = planhandling_html.content(document_path, types, media=media, pages=True)
    if title != Path(document_path).stem:  # dokumentets titel (formatmallen Rubrik), som på första sidan i Word
        text = f'<h1 class="dokumenttitel">{html.escape(title)}</h1>\n{text}'
    images = folder / IMAGE_FOLDER
    if images.is_dir():  # bilder från en tidigare export (bara pluginets egna namn)
        for old in images.iterdir():
            if old.is_file() and _OWN_IMAGE.fullmatch(old.name):
                old.unlink()
    if media:
        images.mkdir(exist_ok=True)
        for name, content in media.items():
            (images / name).write_bytes(content)
    (folder / TEXT_NAME).write_text(text, encoding="utf-8")
    data = plan_data(group, document_path, toc)
    data["typsnitt"] = planhandling_html.fonts(document_path)  # som i Word, om typsnitten finns hos läsaren
    data["formatering"] = planhandling_html.formatting(document_path)  # storlekar och avstånd som förhållanden
    data["exporterad"] = datetime.now().replace(microsecond=0).isoformat()  # när webbkartan gjordes
    look = utseende.write(appearance, folder)
    if look:
        data["utseende"] = look
    (folder / DATA_NAME).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (folder / SCRIPT_NAME).write_text(data_script(data, text), encoding="utf-8")
    return folder / "index.html"


def served(path: str) -> bool:
    """Om förhandsvisningen får lämna ut ``path`` (relativ till webbkartans mapp, med /): bara filerna som ``export``
    skriver, så att annat i en mapp man valt (t.ex. Dokument) inte blir åtkomligt genom servern."""
    if path in VIEWER_FILES or path in (TEXT_NAME, DATA_NAME, SCRIPT_NAME):
        return True
    folder, _, name = path.rpartition("/")
    if folder == IMAGE_FOLDER:
        return bool(_OWN_IMAGE.fullmatch(name))
    if folder:
        return False
    stem, dot, suffix = name.rpartition(".")
    return bool(dot) and ((stem == utseende.LOGO_NAME and f".{suffix}" in utseende.LOGO_TYPES)
                          or (stem == utseende.FONT_NAME and f".{suffix}" in utseende.FONT_TYPES))


def data_script(data: dict, text: str) -> str:
    """plan.js: planens data och texten som ett skript (``window.RITA_DATA``), så att webbkartan också går att öppna
    direkt från disken. Webbläsare hämtar inga filer (plan.json, planhandling.html) till en sida som öppnats så, men
    de kör skript. JSON är giltig JavaScript."""
    payload = json.dumps({"plan": data, "text": text}, ensure_ascii=False, separators=(",", ":"))
    return f"window.RITA_DATA = {payload};\n"
