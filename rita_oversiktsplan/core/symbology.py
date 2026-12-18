"""Ritar planens lager: gruppens symbol (kant, linje och punktform) i värdets färg, ett värde i ÖP-katalogen per
klass (se :mod:`styles` för grupper, färger och varför bara enkla symboler används).

Symbolerna byggs av QGIS enkla symbollager: enkel yta, enkel linje och enkel punkt. Ett överlägg är en enkel yta
(svag fyllning) med en enkel linje som kant, eftersom en enkel ytas egen kant inte kan få egna strecklängder. I SLD
blir det en PolygonSymbolizer och en LineSymbolizer med ``stroke-dasharray``, som GeoServer, QGIS Server och
vektortiler återger likadant.

Undantaget är utvecklingsinriktningens pilspetsar: en punkt (triangel) i linjens ände, som QGIS ritar med en
punktlinje. QGIS skriver den i SLD med en egen inställning som GeoServer inte förstår; :mod:`sld` gör om den till
GeoServers sätt (``endPoint``/``endAngle``).

Utvecklingsinriktningen klassas med regler i två steg: tema (kompletterande utvecklingsinriktning) och storlek
(sambandsnivå). Filtren är vanliga jämförelser, så att SLD-filen bara innehåller standardfilter."""
from __future__ import annotations

from typing import Optional

from qgis.core import (Qgis, QgsCategorizedSymbolRenderer, QgsEditorWidgetSetup, QgsExpression, QgsFillSymbol, QgsLineSymbol,
                       QgsMarkerLineSymbolLayer, QgsMarkerSymbol, QgsPalLayerSettings, QgsRendererCategory,
                       QgsRuleBasedRenderer, QgsSimpleFillSymbolLayer, QgsSimpleLineSymbolLayer,
                       QgsSimpleMarkerSymbolLayer, QgsSingleSymbolRenderer, QgsSvgMarkerSymbolLayer,
                       QgsTextBufferSettings, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling, QgsWkbTypes)
from qgis.PyQt.QtGui import QColor

from . import model, styles, svg_symbols
from .styles import Group, Level, Style

UNASSIGNED_LABEL = "Innehållstyp ej vald"
WITHOUT_COMPLEMENT_LABEL = "Utan kompletterande utvecklingsinriktning"
FALLBACK = Style((120, 120, 120))
SIMPLE_LAYER_TYPES = {"SimpleFill", "SimpleLine", "SimpleMarker"}
ARROW_LAYER_TYPE = "MarkerLine"  # bara för utvecklingsinriktningens pilspetsar
SVG_LAYER_TYPE = "SvgMarker"  # egna punktsymboler (symbolhanteraren), egna filer i GeoServer (se sld)
DEVELOPMENT = "utvecklingsinriktning"
LAND_USE = "markochvattenanvandning"
STAGE_FIELD = "utbyggnadsordning"
NAME_FIELD = "namn"


def apply(layer: QgsVectorLayer, category: model.Category, lookups: dict[str, list[str]], stages=()) -> None:
    """Sätter lagrets symboler, namnetiketter och skalgräns. ``stages`` är planens etapper i utbyggnadsordningen
    (``utbyggnad.Stage``), som står under namnet på mark- och vattenanvändningens ytor."""
    if category.key == DEVELOPMENT:
        apply_development(layer, lookups.get(category.kompletterande, []))
    elif category.key == LAND_USE and layer.fields().indexOf(model.STATUS_FIELD) >= 0:
        apply_status(layer, category, lookups)
    else:
        _apply_categorized(layer, category, lookups)
    apply_labels(layer, category, stages)
    apply_scale(layer, category)


def set_stage_widget(layer: QgsVectorLayer, stages) -> None:
    """Fältet utbyggnadsordning blir en lista med planens etapper (och tomt = ingen etapp) i formulär och tabell.
    Utan etapper är det fritext."""
    index = layer.fields().indexOf(STAGE_FIELD)
    if index < 0:
        return
    if not stages:
        layer.setEditorWidgetSetup(index, QgsEditorWidgetSetup("TextEdit", {"IsMultiline": True}))
        return
    choices = [{"Ingen etapp": "{2839923C-8B7D-419E-B84B-CA2FE9B80EC7}"}]  # QGIS tecken för NULL
    choices += [{stage.label: stage.label} for stage in stages]
    layer.setEditorWidgetSetup(index, QgsEditorWidgetSetup("ValueMap", {"map": choices}))


STATUS_LABELS = {"befintlig": "Befintlig", "utvecklad": "Utvecklad", "ny": "Ny", None: "Utan användningsstatus"}


def status_filters(with_stage: bool) -> list[tuple[Optional[str], str, str]]:
    """(status, etikett, filter) för användningsstatusens regler. Orden känns igen med små bokstäver (som AssignDialog
    sparar dem), med stor begynnelsebokstav och med versaler (``model.STATUS_SPELLINGS``), så att det som skrivs i
    attributtabellen också ritas. En yta med etapp i utbyggnadsordningen men utan status räknas som ny.
    Allt annat (tomt eller kommunens egna ord) ritas som förut. Regeln utan status har ett eget filter, inte ELSE: ett
    ElseFilter i SLD gäller hela stilen, inte bara regeln ovanför. Bara jämförelser, inga funktioner (GeoServer)."""
    status = QgsExpression.quotedColumnRef(model.STATUS_FIELD)
    no_status = f"({status} IS NULL OR {status} = '')"

    def spelled(word: str) -> str:
        return ", ".join(QgsExpression.quotedValue(s) for s, w in model.STATUS_SPELLINGS.items() if w == word)

    is_ = {word: f"{status} IN ({spelled(word)})" for word in model.STATUS_SUGGESTIONS}
    known = ", ".join(QgsExpression.quotedValue(spelling) for spelling in model.STATUS_SPELLINGS)
    new = is_["ny"]
    own = f"({status} <> '' AND NOT ({status} IN ({known})))"  # kommunens egna ord
    without = f"({no_status} OR {own})"
    if with_stage:
        stage = QgsExpression.quotedColumnRef(STAGE_FIELD)
        has_stage = f"({stage} IS NOT NULL AND {stage} <> '')"
        new = f"({new} OR ({no_status} AND {has_stage}))"
        without = f"(({no_status} AND NOT {has_stage}) OR {own})"
    return [(None, STATUS_LABELS[None], without),  # först: symbolen som förut (symbolhanteraren läser den första)
            ("befintlig", STATUS_LABELS["befintlig"], is_["befintlig"]),
            ("utvecklad", STATUS_LABELS["utvecklad"], is_["utvecklad"]),
            ("ny", STATUS_LABELS["ny"], new)]


def apply_status(layer: QgsVectorLayer, category: model.Category, lookups: dict[str, list[str]]) -> None:
    """Mark- och vattenanvändning: en regel per värde (färgen) med en underregel per användningsstatus (fyllningens
    styrka och kanten, ``status_symbol``). Linjer och punkter har dessutom skalstegen (``styles.SIZE_STEPS``) under
    varje status."""
    field = styles.field_for(category.key)
    group = styles.group_for(category.key)
    geometry = layer.geometryType()
    polygon = geometry == QgsWkbTypes.GeometryType.PolygonGeometry
    filters = status_filters(layer.fields().indexOf(STAGE_FIELD) >= 0)
    root = QgsRuleBasedRenderer.Rule(None)
    for value in [*lookups.get(category.lookup, []), None]:
        style = (styles.style_for(category.key, value) or FALLBACK) if value else Style(styles.UNASSIGNED_COLOR)
        rule = QgsRuleBasedRenderer.Rule(None, 0, 0, _value_filter(field, value), value or UNASSIGNED_LABEL)
        # Regeln utan värde är en ELSE-regel; i SLD kan den inte ha underregler med filter, och innehåll som saknar
        # innehållstyp har ingen status att visa: en symbol som förut (i skalsteg för linjer och punkter).
        for status, label, expression in (filters if value else [(None, "", "")]):
            if polygon and not value:
                rule.setSymbol(status_symbol(style, group, geometry, None))
                continue
            if polygon:
                rule.appendChild(QgsRuleBasedRenderer.Rule(status_symbol(style, group, geometry, status), 0, 0,
                                                           expression, label))
                continue
            child = QgsRuleBasedRenderer.Rule(None, 0, 0, expression, label) if value else rule
            for inner, outer, factor in styles.SIZE_STEPS:
                child.appendChild(QgsRuleBasedRenderer.Rule(status_symbol(style, group, geometry, status, factor),
                                                            inner, outer, "", f"{round(factor * 100)} %"))
            if value:
                rule.appendChild(child)
        root.appendChild(rule)
    layer.setRenderer(QgsRuleBasedRenderer(root))


def status_symbol(style: Style, group: Group, geometry, status: Optional[str], factor: float = 1.0):
    """Symbolen för en användningsstatus. Befintlig: blek, ingen kant (tunn ljus linje, liten ljus punkt). Utvecklad:
    full färg och streckad kant. Ny: mättad och mörkare med kraftig heldragen kant (bred linje, stor punkt med kraftig
    kant). Utan status: som förut."""
    polygon = geometry == QgsWkbTypes.GeometryType.PolygonGeometry
    line = geometry == QgsWkbTypes.GeometryType.LineGeometry
    if status is None or not style.filled:
        if polygon:
            return symbol(style, group, geometry)
        return _line(style, group, factor) if line else _marker(style, group, factor)
    dark = styles.darker(style.color)
    if polygon:
        alpha = styles.LAND_USE_ALPHA if group.fill_alpha is None else group.fill_alpha
        if status == "befintlig":
            return QgsFillSymbol([QgsSimpleFillSymbolLayer.create(
                {"color": _rgb(styles.existing_color(style.color), alpha), "outline_style": "no"})])
        if status == "utvecklad":
            fill = QgsSimpleFillSymbolLayer.create({"color": _rgb(style.color, alpha), "outline_style": "no"})
            return QgsFillSymbol([fill, _stroke(dark, Group(styles.STATUS_DEVELOPED_DASH,
                                                            styles.STATUS_DEVELOPED_EDGE, group.shape))])
        fill = QgsSimpleFillSymbolLayer.create({"color": _rgb(styles.new_color(style.color), alpha),
                                                "outline_style": "no"})
        return QgsFillSymbol([fill, _stroke(dark, Group("", styles.STATUS_NEW_EDGE, group.shape))])
    if line:
        base = style.line or styles.darker(style.color, 0.65)
        width = max(1.2 * factor, styles.MIN_LINE_WIDTH)
        if status == "befintlig":
            color = tuple(round(c + (255 - c) * 0.45) for c in base)
            return QgsLineSymbol([_stroke(color, Group("", 1, group.shape),
                                          width=max(width * styles.STATUS_EXISTING_LINE, styles.MIN_LINE_WIDTH))])
        if status == "utvecklad":
            return QgsLineSymbol([_stroke(base, Group(styles.STATUS_DEVELOPED_DASH, 1, group.shape), width=width)])
        return QgsLineSymbol([_stroke(styles.darker(base, 0.8), Group("", 1, group.shape),
                                      width=width * styles.STATUS_NEW_LINE)])
    if _svg_marker(style, group, 1.0) is not None:  # egen punktsymbol: bara storleken skiljer
        size = {"befintlig": styles.STATUS_EXISTING_POINT, "ny": styles.STATUS_NEW_POINT}.get(status, 1.0)
        return _marker(style, group, factor * size)
    base = group.point_size or styles.default_point_size(group.shape)
    size = max(base * factor, styles.MIN_MARKER_SIZE)
    props = {"name": group.shape, "angle": str(group.angle), "color": _rgb(style.color),
             "outline_color": _rgb(dark), "outline_width": "0.3", "size": str(round(size, 2))}
    if status == "befintlig":
        props.update({"color": _rgb(styles.existing_color(style.color)), "outline_color": _rgb(style.color),
                      "size": str(round(size * styles.STATUS_EXISTING_POINT, 2))})
    elif status == "utvecklad":
        props.update({"outline_width": "0.5", "outline_style": "dash"})
    else:
        props.update({"color": _rgb(styles.new_color(style.color)), "outline_width": "0.8",
                      "size": str(round(size * styles.STATUS_NEW_POINT, 2))})
    return QgsMarkerSymbol.createSimple(props)


def _apply_categorized(layer: QgsVectorLayer, category: model.Category, lookups: dict[str, list[str]]) -> None:
    """Klassar lagret på innehållstyp med gruppens symbol i en färg per värde i planens uppslagstabell, plus en klass
    för objekt som ännu saknar värde."""
    field = styles.field_for(category.key)
    group = styles.group_for(category.key)
    values = lookups.get(category.lookup, [])
    geometry = layer.geometryType()
    if group.band and geometry == QgsWkbTypes.GeometryType.PolygonGeometry:
        _apply_band_steps(layer, field, group, category.key, values)
        return
    if geometry != QgsWkbTypes.GeometryType.PolygonGeometry:
        _apply_size_steps(layer, field, group, category.key, values)
        return
    categories = []
    for value in values:
        style = styles.style_for(category.key, value) or FALLBACK
        categories.append(QgsRendererCategory(value, symbol(style, group, geometry), value))
    empty = symbol(Style(styles.UNASSIGNED_COLOR, filled=False), group, geometry)
    # Klassen utan värde fångar tomma fält (NULL). Klassningen sker direkt på fältet, inte på ett uttryck, så att
    # SLD-filtren blir vanliga jämförelser (PropertyIsEqualTo, och ElseFilter för klassen utan värde) som GeoServer
    # förstår.
    categories.append(QgsRendererCategory(None, empty, UNASSIGNED_LABEL))
    layer.setRenderer(QgsCategorizedSymbolRenderer(field, categories))


def _apply_size_steps(layer: QgsVectorLayer, field: str, group: Group, key: str, values: list[str]) -> None:
    """Linjer och punkter: en regel per värde, med en underregel per skalsteg (``styles.SIZE_STEPS``) där linjen blir
    smalare och punkten mindre ju längre man zoomar ut, så att de syns i alla skalor utan att ta över kartan."""
    geometry = layer.geometryType()
    root = QgsRuleBasedRenderer.Rule(None)
    for value in [*values, None]:
        style = (styles.style_for(key, value) or FALLBACK) if value else Style(styles.UNASSIGNED_COLOR)
        rule = QgsRuleBasedRenderer.Rule(None, 0, 0, _value_filter(field, value), value or UNASSIGNED_LABEL)
        for inner, outer, factor in styles.SIZE_STEPS:
            # Rule(symbol, mest inzoomade skala, mest utzoomade skala, …)
            sized = _line(style, group, factor) if geometry == QgsWkbTypes.GeometryType.LineGeometry else \
                _marker(style, group, factor)
            rule.appendChild(QgsRuleBasedRenderer.Rule(sized, inner, outer, "", f"{round(factor * 100)} %"))
        root.appendChild(rule)
    layer.setRenderer(QgsRuleBasedRenderer(root))


def _apply_band_steps(layer: QgsVectorLayer, field: str, group: Group, key: str, values: list[str]) -> None:
    """Ytor med bård (kommunens ställningstagande till riksintressena): en regel per värde, med en underregel per
    skalsteg (``styles.BAND_STEPS``) där bården blir smalare ju längre man zoomar ut, plus en regel för objekt utan
    värde."""
    root = QgsRuleBasedRenderer.Rule(None)
    for value in [*values, None]:
        style = (styles.style_for(key, value) or FALLBACK) if value else Style(styles.UNASSIGNED_COLOR)
        rule = QgsRuleBasedRenderer.Rule(None, 0, 0, _value_filter(field, value), value or UNASSIGNED_LABEL)
        for inner, outer, band, edge in styles.BAND_STEPS:
            # Rule(symbol, mest inzoomade skala, mest utzoomade skala, …)
            label = f"bård {band:g} mm"
            rule.appendChild(QgsRuleBasedRenderer.Rule(band_symbol(style, group, band, group.width * edge), inner,
                                                       outer, "", label))
        root.appendChild(rule)
    layer.setRenderer(QgsRuleBasedRenderer(root))


# -- utvecklingsinriktningen ------------------------------------------------------------------------------------------
def _value_filter(field: str, value: Optional[str]) -> str:
    """Filtret för ett värdes regel. Regeln utan värde är en ELSE-regel: den fångar också objekt vars värde inte finns
    i planens lista (t.ex. inklistrade från ett annat lager), så att de ritas som "innehållstyp ej vald" i stället för
    att inte synas alls. I SLD blir den ett ElseFilter."""
    return "ELSE" if value is None else _equals(field, value)


def _equals(field: str, value: Optional[str]) -> str:
    quoted = QgsExpression.quotedColumnRef(field)
    return f"{quoted} IS NULL" if value is None else f"{quoted} = {QgsExpression.quotedValue(value)}"


def level_filter(level: Level) -> str:
    parts = [_equals(styles.LEVEL_FIELD, value) for value in level.values]
    if level.include_empty:
        parts.append(_equals(styles.LEVEL_FIELD, None))
    # parenteser: QGIS sätter ihop temats och nivåns filter med AND utan parenteser när stilen skrivs till SLD
    return "(" + " OR ".join(parts) + ")"


def apply_development(layer: QgsVectorLayer, themes: list[str]) -> None:
    """Ett schema för hela kommunen: en regel per tema (kompletterande utvecklingsinriktning, och en för objekt utan)
    med en underregel per storlek (sambandsnivå), som i sin tur har en symbol för kommunkartan och en mindre för
    inzoomad karta (från 1:50 000). Skalgränserna följer med till SLD (Min-/MaxScaleDenominator).

    Linjernas pilspetsar är egna underregler som läser fältet ``rita_pilar`` (tomt = temats standard), så att valet i
    Tilldela innehåll styr dem med vanliga filter."""
    root = QgsRuleBasedRenderer.Rule(None)
    geometry = layer.geometryType()
    field = styles.field_for(DEVELOPMENT)
    scheme = styles.development()
    for value in [*themes, None]:
        style = (styles.style_for(DEVELOPMENT, value) or FALLBACK) if value else styles.DEVELOPMENT_NONE
        theme = QgsRuleBasedRenderer.Rule(None, 0, 0, _equals(field, value), value or WITHOUT_COMPLEMENT_LABEL)
        arrows = scheme.arrows.get(value, styles.arrows_for(value))
        for level in scheme.levels:
            sized = QgsRuleBasedRenderer.Rule(None, 0, 0, level_filter(level),
                                              f"{value or 'Utan tema'}, {level.label.lower()}")
            zoom = styles.DEVELOPMENT_ZOOM_SCALE
            # Rule(symbol, mest inzoomade skala, mest utzoomade skala, …): kommunkartan syns bortom 1:50 000,
            # den mindre symbolen när man zoomat in förbi 1:50 000
            for factor, maximum, minimum, label in ((1.0, zoom, 0, "kommunkarta"),
                                                    (scheme.zoom_factor, 0, zoom, "inzoomad")):
                scaled = QgsRuleBasedRenderer.Rule(development_symbol(style, level, geometry, factor=factor),
                                                   maximum, minimum, "", label)
                if geometry == QgsWkbTypes.GeometryType.LineGeometry:
                    width = band_width(level, factor)
                    for placement, angle, text, wanted in (
                            (Qgis.MarkerLinePlacement.LastVertex, 90, "pil där linjen slutar", arrow_filter(True, arrows)),
                            (Qgis.MarkerLinePlacement.FirstVertex, 270, "pil där linjen börjar",
                             arrow_filter(False, arrows))):
                        if scheme.arrow_factor <= 0:
                            continue
                        scaled.appendChild(QgsRuleBasedRenderer.Rule(
                            QgsLineSymbol([_arrowhead(style.color, width, placement, angle, scheme.arrow_factor)]),
                            0, 0, wanted, text))
                sized.appendChild(scaled)
            theme.appendChild(sized)
        root.appendChild(theme)
    layer.setRenderer(QgsRuleBasedRenderer(root))


def arrow_filter(end: bool, theme_arrows: str) -> str:
    """Filtret för pilen i linjens slut (``end``) eller början, utifrån fältet ``rita_pilar`` och temats standard
    (``theme_arrows``) när fältet är tomt. Parenteser, eftersom QGIS sätter ihop filtren med AND i SLD."""
    own = (model.ARROW_END, model.ARROW_BOTH) if end else (model.ARROW_START, model.ARROW_BOTH)
    parts = [_equals(model.ARROW_FIELD, value) for value in own]
    # tomt fält: temats standard (pil i slutet, i båda ändar eller ingen)
    if (end and theme_arrows in (styles.END, styles.BOTH)) or theme_arrows == styles.BOTH:
        parts.append(_equals(model.ARROW_FIELD, None))
    return "(" + " OR ".join(parts) + ")"


def band_width(level: Level, factor: float = 1.0) -> float:
    return _mm(max(level.line_width * factor, styles.MIN_BAND))


def development_symbol(style: Style, level: Level, geometry, factor: float = 1.0):
    """Symbolen för ett tema och en nivå (för linjer bara bandet; pilspetsarna är egna regler). ``factor`` krymper
    den för inzoomad karta."""
    color = style.color
    scheme = styles.development()
    if geometry == QgsWkbTypes.GeometryType.PolygonGeometry:
        fill = QgsSimpleFillSymbolLayer.create({"color": _rgb(color, scheme.area_alpha), "outline_style": "no"})
        edge = level.edge_width * max(factor, 0.6)
        if not scheme.soft_edge:
            return QgsFillSymbol([fill, QgsSimpleLineSymbolLayer.create({
                "line_color": _rgb(color, min(scheme.band_alpha + 60, 255)), "line_width": str(_mm(edge)),
                "line_width_unit": "MM", "joinstyle": "round"})])
        soft = [QgsSimpleLineSymbolLayer.create({
            "line_color": _rgb(color, alpha), "line_width": str(_mm(edge * width)), "line_width_unit": "MM",
            "capstyle": "round", "joinstyle": "round"}) for width, alpha in styles.SOFT_EDGE]
        return QgsFillSymbol([fill, *soft])
    if geometry == QgsWkbTypes.GeometryType.LineGeometry:
        props = {"line_color": _rgb(color, scheme.band_alpha), "line_width": str(band_width(level, factor)),
                 "line_width_unit": "MM", "capstyle": "flat", "joinstyle": "round"}
        if scheme.dash:  # strecklängderna i förhållande till bandets bredd, så att strecken syns på breda band
            scale = band_width(level, factor)
            props.update({"use_custom_dash": "1", "customdash_unit": "MM",
                          "customdash": ";".join(f"{float(p) * scale:g}" for p in scheme.dash.split(";"))})
        return QgsLineSymbol([QgsSimpleLineSymbolLayer.create(props)])
    size = _mm(max(level.node_size * factor, styles.MIN_NODE))
    own = _svg_marker(style, styles.group_for(DEVELOPMENT), size)
    if own is not None:
        return own
    # nod: en ring kring en prick
    ring = QgsSimpleMarkerSymbolLayer.create({
        "name": "circle", "color": "0,0,0,0", "outline_color": _rgb(color, min(scheme.band_alpha + 60, 255)),
        "outline_width": str(_mm(size * 0.12)), "size": str(size)})
    dot = QgsSimpleMarkerSymbolLayer.create({
        "name": "circle", "color": _rgb(color), "outline_color": "255,255,255,255", "outline_width": "0.4",
        "size": str(_mm(max(size * 0.38, 1.6)))})
    return QgsMarkerSymbol([ring, dot])


def _mm(value: float) -> float:
    return round(value, 2)


def _arrowhead(color, band_width: float, placement, angle: int,
               factor: float = styles.ARROW_FACTOR) -> QgsMarkerLineSymbolLayer:
    """En fylld triangel i linjens ände, vriden längs linjen (90° pekar framåt, 270° bakåt)."""
    head = QgsMarkerLineSymbolLayer(True)
    head.setPlacements(placement)
    head.setSubSymbol(QgsMarkerSymbol.createSimple({
        "name": "triangle", "angle": str(angle), "color": _rgb(styles.darker(color, 0.85)), "outline_style": "no",
        "size": str(_mm(max(band_width * factor, styles.MIN_ARROW)))}))
    return head


# -- etiketter och skala ----------------------------------------------------------------------------------------------
def apply_labels(layer: QgsVectorLayer, category: model.Category, stages=()) -> None:
    """Innehållets namn i kartan (som områdesbeteckningar i en tryckt översiktsplan): mörk text med vit kant.
    Utvecklingsinriktningens namn syns alltid, övriga från 1:100 000."""
    if layer.fields().indexOf(NAME_FIELD) < 0:
        return
    group = styles.group_for(category.key) if category.key != DEVELOPMENT else None
    if group is not None and group.names == "none":  # plangeometrin: bara en gräns, namnet behövs inte i kartan
        layer.setLabelsEnabled(False)
        return
    text = QgsTextFormat()
    text.setSize(10 if category.key == DEVELOPMENT else 8.5)
    text.setColor(QColor(40, 40, 40))
    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    buffer.setSize(0.8)
    buffer.setColor(QColor(255, 255, 255))
    text.setBuffer(buffer)
    settings = QgsPalLayerSettings()
    # Uttrycken skrivs med if(… IS NULL, …) och ||: det är vad QGIS kan skriva i en stilfil (SLD) för GeoServer.
    # coalesce, trim och CASE hoppar QGIS 4.4 över där, och då får lagret i GeoServer ingen etikett alls.
    name = QgsExpression.quotedColumnRef(NAME_FIELD)
    if stages and category.key == LAND_USE and layer.fields().indexOf(STAGE_FIELD) >= 0:
        # namnet och etappen på var sin rad, så att utbyggnadsordningen går att läsa i kartan
        stage = QgsExpression.quotedColumnRef(STAGE_FIELD)
        settings.fieldName = (f"if({name} IS NULL, if({stage} IS NULL, '', {stage}), "
                              f"if({stage} IS NULL, {name}, {name} || '\n' || {stage}))")
        settings.isExpression = True
    elif group is not None and group.value_in_label:  # "Vänern – Turism och rörligt friluftsliv", eller bara värdet
        field = QgsExpression.quotedColumnRef(styles.field_for(category.key))
        settings.fieldName = f"if({name} IS NULL, {field}, {name} || ' – ' || {field})"
        settings.isExpression = True
    else:
        settings.fieldName = NAME_FIELD
    settings.setFormat(text)
    settings.labelPerPart = True  # innehåll i flera skilda delar får namnet på varje del där det får plats
    geometry = layer.geometryType()
    if geometry == QgsWkbTypes.GeometryType.PolygonGeometry and group is not None and group.names == "perimeter":
        settings.placement = Qgis.LabelPlacement.PerimeterCurved  # längs kanten, i bården
    elif geometry == QgsWkbTypes.GeometryType.PolygonGeometry:
        # Fast plats: en punkt inne i hela ytan, inte i den del som syns. Med ``Horizontal`` letade QGIS en plats i den
        # synliga delen av ytan, så namnet hoppade när man panorerade eller zoomade.
        settings.placement = Qgis.LabelPlacement.OverPoint
        settings.centroidInside = True
        settings.centroidWhole = True
    elif geometry == QgsWkbTypes.GeometryType.LineGeometry:
        settings.placement = Qgis.LabelPlacement.Curved
    else:
        settings.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint
    if category.key != DEVELOPMENT:
        settings.scaleVisibility = True
        settings.minimumScale = styles.LABEL_SCALE  # QGIS: den mest utzoomade skalan där etiketten syns
        settings.maximumScale = 0
    layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    layer.setLabelsEnabled(True)


def apply_scale(layer: QgsVectorLayer, category: model.Category) -> None:
    """Allt syns i alla skalor; linjer och punkter blir i stället mindre i steg när man zoomar ut (``SIZE_STEPS``)."""
    layer.setScaleBasedVisibility(False)


# -- att tilldela -----------------------------------------------------------------------------------------------------
DRAFT_GROUP = Group("1.5;1", 0.8, "circle", label="orange streckad, orange cirkel")


def apply_draft(layer: QgsVectorLayer) -> None:
    """Otilldelad geometri: orange, som innehåll utan vald innehållstyp, så att man ser vad som återstår."""
    layer.setRenderer(QgsSingleSymbolRenderer(symbol(Style(styles.UNASSIGNED_COLOR), DRAFT_GROUP,
                                                     layer.geometryType())))


# -- symboler ---------------------------------------------------------------------------------------------------------
def symbol(style: Style, group: Group, geometry):
    if geometry == QgsWkbTypes.GeometryType.PolygonGeometry:
        return _fill(style, group)
    if geometry == QgsWkbTypes.GeometryType.LineGeometry:
        return _line(style, group)
    return _marker(style, group)


def _rgb(color, alpha: int = 255) -> str:
    return ",".join(str(c) for c in color) + f",{min(alpha, 255)}"


def _stroke(color, group: Group, width: float | None = None) -> QgsSimpleLineSymbolLayer:
    props = {"line_color": _rgb(color), "line_width": str(width or group.width), "line_width_unit": "MM",
             "capstyle": "flat", "joinstyle": "miter"}
    if group.dash:
        props.update({"use_custom_dash": "1", "customdash": group.dash, "customdash_unit": "MM"})
    return QgsSimpleLineSymbolLayer.create(props)


def _fill(style: Style, group: Group) -> QgsFillSymbol:
    if style.filled:  # befintlig markanvändning: bara färg som täcker till 80 procent, ingen kant (användarens önskan)
        alpha = styles.LAND_USE_ALPHA if group.fill_alpha is None else group.fill_alpha
        fill = QgsSimpleFillSymbolLayer.create({"color": _rgb(style.color, alpha), "outline_style": "no"})
        if group.edge:  # en kant går att slå på i symbolhanteraren, i en mörkare ton av ytans färg
            return QgsFillSymbol([fill, _stroke(styles.darker(style.color, 0.65), group)])
        return QgsFillSymbol([fill])
    if group.band:
        return band_symbol(style, group, group.band, group.width)
    alpha = styles.OVERLAY_ALPHA if group.fill_alpha is None else group.fill_alpha
    fill = QgsSimpleFillSymbolLayer.create({"color": "0,0,0,0" if group.hollow else _rgb(style.color, alpha),
                                            "outline_style": "no"})
    return QgsFillSymbol([fill, _stroke(style.color, group)])


def band_symbol(style: Style, group: Group, band: float, edge: float) -> QgsFillSymbol:
    """En mycket svag fyllning, en bred halvgenomskinlig bård innanför kanten (positiv förskjutning = inåt) och en tunn
    kant."""
    alpha = styles.BAND_FILL_ALPHA if group.fill_alpha is None else group.fill_alpha
    fill = QgsSimpleFillSymbolLayer.create({"color": _rgb(style.color, alpha), "outline_style": "no"})
    inner = QgsSimpleLineSymbolLayer.create({
        "line_color": _rgb(style.color, styles.BAND_ALPHA), "line_width": str(band), "line_width_unit": "MM",
        "offset": str(band / 2), "offset_unit": "MM", "capstyle": "flat", "joinstyle": "miter"})
    return QgsFillSymbol([fill, inner, _stroke(style.color, group, width=edge)])


def _line(style: Style, group: Group, factor: float = 1.0) -> QgsLineSymbol:
    """``factor`` krymper linjen för utzoomad karta (se ``styles.SIZE_STEPS``)."""
    if style.filled:  # markanvändning: kraftig linje i en mörkare ton (färgerna är ljusa) med gruppens strecktyp
        width = max(1.2 * factor, styles.MIN_LINE_WIDTH)
        return QgsLineSymbol([_stroke(style.line or styles.darker(style.color, 0.65), group, width=width)])
    return QgsLineSymbol([_stroke(style.color, group, width=max(max(group.width, 0.6) * factor,
                                                                    styles.MIN_LINE_WIDTH))])


def _marker(style: Style, group: Group, factor: float = 1.0) -> QgsMarkerSymbol:
    """``factor`` krymper punkten för utzoomad karta (se ``styles.SIZE_STEPS``)."""
    base = group.point_size or styles.default_point_size(group.shape)
    own = _svg_marker(style, group, round(max(base * 1.4 * factor, styles.MIN_MARKER_SIZE * 1.4), 2))
    if own is not None:
        return own
    if group.hollow:
        fill, outline, outline_width = "0,0,0,0", _rgb(style.color), "0.6"
    elif group.ring:
        fill, outline, outline_width = _rgb(style.color), "255,255,255,255", "0.9"
    else:
        fill, outline, outline_width = _rgb(style.color), _rgb(styles.darker(style.color)), "0.3"
    if group.shape == "cross":  # korset är bara linjer: färgen sitter i kanten
        outline, outline_width = _rgb(style.color), "0.8"
    return QgsMarkerSymbol.createSimple({
        "name": group.shape, "angle": str(group.angle), "color": fill, "outline_color": outline,
        "outline_width": outline_width,
        "size": str(round(max(base * factor, styles.MIN_MARKER_SIZE), 2))})


def _svg_marker(style: Style, group: Group, size: float) -> Optional[QgsMarkerSymbol]:
    """Gruppens egna punktsymbol (SVG ur planens inställningar), i värdets färg om gruppen vill det. ``None`` om
    gruppen inte har någon. Reserven i SLD (en enkel punktform) får gruppens form och värdets färg."""
    text = styles.svg_text(group.svg)
    if text is None:
        return None
    text = svg_symbols.for_value(text, style.color, group.svg_color)
    layer = QgsSvgMarkerSymbolLayer(svg_symbols.qgis_path(text), size)
    layer.setFillColor(QColor(*style.color))
    layer.setStrokeColor(QColor(*styles.darker(style.color)))
    return QgsMarkerSymbol([layer])
