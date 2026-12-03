"""Planens egna symboler: det man ändrat i symbolhanteraren, jämfört med pluginets förval i :mod:`styles`.

Inställningarna sparas i planens metadatatabell (nyckeln ``symboler``, JSON), som utbyggnadsordningen. De följer alltså
med planen: kollegor som öppnar den ser samma symboler, de följer med en plan i en databas vid ut- och incheckning, och
stilarna för GeoServer (SLD) skrivs med dem. Bara det som skiljer sig från förvalet sparas, så att en plan utan
ändringar får nya förval när pluginet uppdateras.

Bara webbsäkra val (se :mod:`styles`): färg per värde, och per grupp strecktyp, tjocklek, punktform, punktstorlek,
egen punktsymbol (SVG, kontrollerad av :mod:`svg_symbols` och sparad i inställningarna), ihålig, bård, fyllningens
täckning och (markanvändningen) kantlinje. För utvecklingsinriktningen dessutom schemat: storlek per sambandsnivå,
täckning, pilspetsar per tema, strecktyp och inzoomning. Samma JSON kan sparas som fil och läsas in i en annan plan.

Ren Python utom :func:`read`, :func:`write` och :func:`refresh`."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import styles, svg_symbols
from .styles import RGB, Overrides

KEY = "symboler"  # i planens metadatatabell
FORMAT = "rita-oversiktsplan-symboler"
VERSION = 1
FILE_SUFFIX = ".json"

_DASH_RE = re.compile(r"^\d+(\.\d+)?(;\d+(\.\d+)?)*$")
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
MIN_WIDTH, MAX_WIDTH = 0.1, 5.0  # mm
MIN_POINT, MAX_POINT = 1.0, 15.0  # mm
DEVELOPMENT = "utvecklingsinriktning"
# utvecklingsinriktningens storlekar per sambandsnivå: nyckel, fält i styles.Level, minsta och största värde i mm
LEVEL_SIZES = (("line_widths", "line_width", 0.3, 15.0), ("node_sizes", "node_size", 1.0, 30.0),
               ("edge_widths", "edge_width", 0.1, 5.0))
SHAPE_NAMES = {shape for _, shape, _ in styles.SHAPES}


def to_hex(color: RGB) -> str:
    return "#" + "".join(f"{int(c):02x}" for c in color)


def from_hex(text: str) -> RGB:
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def valid_dash(dash: str) -> bool:
    """Strecklängder i mm, "streck;mellanrum;…": tomt (heldragen) eller ett jämnt antal tal större än noll."""
    if dash == "":
        return True
    if not _DASH_RE.match(dash):
        return False
    parts = [float(p) for p in dash.split(";")]
    return len(parts) % 2 == 0 and all(p > 0 for p in parts)


def _number(value, low: float, high: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def clean_development(changes: dict) -> dict:
    """Utvecklingsinriktningens schema: bara giltiga ändringar som skiljer sig från förvalet."""
    default = styles.default_development()
    clean: dict = {}
    for key, name, low, high in LEVEL_SIZES:
        given = changes.get(key)
        if not isinstance(given, list) or len(given) != len(default.levels):
            continue
        sizes = [round(float(v), 2) if _number(v, low, high) and round(float(v), 2) != getattr(level, name) else None
                 for v, level in zip(given, default.levels)]
        if any(v is not None for v in sizes):
            clean[key] = sizes
    for key, low, high in (("band_alpha", 0, 255), ("area_alpha", 0, 255)):
        value = changes.get(key)
        if isinstance(value, int) and _number(value, low, high) and value != getattr(default, key):
            clean[key] = value
    for key, low, high in (("arrow_factor", 0.0, 5.0), ("zoom_factor", 0.1, 1.0)):
        value = changes.get(key)
        if _number(value, low, high) and round(float(value), 2) != getattr(default, key):
            clean[key] = round(float(value), 2)
    if isinstance(changes.get("soft_edge"), bool) and changes["soft_edge"] != default.soft_edge:
        clean["soft_edge"] = changes["soft_edge"]
    dash = changes.get("dash")
    if isinstance(dash, str) and valid_dash(dash.strip()) and dash.strip() != default.dash:
        clean["dash"] = dash.strip()
    arrows = changes.get("arrows")
    if isinstance(arrows, dict):
        kept = {str(theme): value for theme, value in arrows.items()
                if value in (styles.END, styles.BOTH, styles.NONE) and value != styles.arrows_for(theme)}
        if kept:
            clean["arrows"] = kept
    return clean


def clean_group(key: str, changes: dict) -> dict:
    """Bara giltiga ändringar som skiljer sig från förvalet (okända eller trasiga värden hoppas över, så att en
    handredigerad fil eller en fil från en senare version inte stoppar ritningen)."""
    if key not in styles.GROUPS or not isinstance(changes, dict):
        return {}
    default = styles.default_group(key)
    clean: dict = clean_development(changes) if key == DEVELOPMENT else {}
    svg = changes.get("svg")
    if isinstance(svg, str) and svg:
        clean["svg"] = svg
        if isinstance(changes.get("svg_color"), bool) and changes["svg_color"] != default.svg_color:
            clean["svg_color"] = changes["svg_color"]
    if key == DEVELOPMENT:  # schemat har egna storlekar; strecktypen ovan gäller banden
        return clean
    dash = changes.get("dash")
    if isinstance(dash, str) and valid_dash(dash.strip()) and dash.strip() != default.dash:
        clean["dash"] = dash.strip()
    width = changes.get("width")
    if isinstance(width, (int, float)) and not isinstance(width, bool) and MIN_WIDTH <= width <= MAX_WIDTH \
            and round(float(width), 2) != default.width:
        clean["width"] = round(float(width), 2)
    shape, angle = changes.get("shape", default.shape), changes.get("angle", default.angle)
    if shape in SHAPE_NAMES and isinstance(angle, int) and not isinstance(angle, bool) and 0 <= angle < 360 \
            and (shape, angle) != (default.shape, default.angle):
        clean["shape"], clean["angle"] = shape, angle
    for name, base in (("hollow", default.hollow), ("band", bool(default.band)), ("edge", default.edge)):
        value = changes.get(name)
        if isinstance(value, bool) and value != base:
            clean[name] = value
    alpha = changes.get("fill_alpha")
    if isinstance(alpha, int) and not isinstance(alpha, bool) and 0 <= alpha <= 255 \
            and alpha != styles.default_fill_alpha(key):
        clean["fill_alpha"] = alpha
    size = changes.get("point_size")
    if _number(size, MIN_POINT, MAX_POINT) and round(float(size), 1) != styles.default_point_size(
            clean.get("shape", default.shape)):
        clean["point_size"] = round(float(size), 1)
    return clean


def clean(overrides: Overrides) -> Overrides:
    """Inställningarna utan det som är som förvalet. Grupper som pekar på en egen symbol som inte finns tappar den,
    och symboler som ingen grupp använder tas bort."""
    groups = {}
    for key, changes in overrides.groups.items():
        changes = clean_group(key, changes)
        if changes.get("svg") is not None and changes["svg"] not in overrides.symbols:
            changes.pop("svg")
            changes.pop("svg_color", None)
        if changes:
            groups[key] = changes
    colors = {}
    for key, values in overrides.colors.items():
        kept = {value: tuple(color) for value, color in values.items()
                if (default := styles.default_style(key, value)) is None or tuple(color) != tuple(default.color)}
        if key in styles.GROUPS and kept:
            colors[key] = kept
    used = {changes["svg"] for changes in groups.values() if "svg" in changes}
    symbols = {name: text for name, text in overrides.symbols.items() if name in used}
    return Overrides(groups, colors, symbols)


def add_symbol(overrides: Overrides, name: str, text: str) -> str:
    """Lägger till en egen punktsymbol (kontrollerad med :func:`svg_symbols.sanitize`, som ger ``ValueError`` om den
    inte går att använda) och ger namnet den fick. Samma bild får samma namn; ett upptaget namn får en siffra."""
    text = svg_symbols.sanitize(text)
    for existing, other in overrides.symbols.items():
        if other == text:
            return existing
    base = svg_symbols.symbol_name(name)
    chosen, number = base, 2
    while chosen in overrides.symbols:
        chosen, number = f"{base} {number}", number + 1
    overrides.symbols[chosen] = text
    return chosen


def parse(text: str) -> Overrides:
    """Inställningarna ur metadatan eller en fil (tom eller trasig text ger inga ändringar)."""
    try:
        data = json.loads(text or "{}")
    except ValueError:
        return Overrides()
    if not isinstance(data, dict):
        return Overrides()
    groups = data.get("grupper") if isinstance(data.get("grupper"), dict) else {}
    colors: dict[str, dict[str, RGB]] = {}
    for key, values in (data.get("farger") if isinstance(data.get("farger"), dict) else {}).items():
        if isinstance(values, dict):
            colors[key] = {str(value): from_hex(color) for value, color in values.items()
                           if isinstance(color, str) and _HEX_RE.match(color)}
    symbols = {}
    for name, text in (data.get("svg") if isinstance(data.get("svg"), dict) else {}).items():
        try:
            symbols[str(name)] = svg_symbols.sanitize(text) if isinstance(text, str) else None
        except ValueError:
            continue  # en symbol som inte går igenom kontrollen (handredigerad fil) hoppas över
    symbols = {name: text for name, text in symbols.items() if text}
    return clean(Overrides({k: v for k, v in groups.items() if isinstance(v, dict)}, colors, symbols))


def dump(overrides: Overrides) -> str:
    overrides = clean(overrides)
    data = {"format": FORMAT, "version": VERSION, "grupper": overrides.groups,
            "farger": {key: {value: to_hex(color) for value, color in values.items()}
                       for key, values in overrides.colors.items()},
            "svg": overrides.symbols}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)


def save_file(path: str | Path, overrides: Overrides) -> None:
    Path(path).write_text(dump(overrides) + "\n", encoding="utf-8")


def load_file(path: str | Path) -> Overrides:
    """Läser en fil som sparats med :func:`save_file`. Ett fel om filen inte är pluginets symbolinställningar."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Kunde inte läsa {Path(path).name}: {exc}") from exc
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError(f"{Path(path).name} är inte symbolinställningar från Rita Översiktsplan.")
    return parse(text)


# -- planen (QGIS) -----------------------------------------------------------------------------------------------------
def read(group) -> Overrides:
    from .project import plan_storage
    return parse(plan_storage(group).read_meta().get(KEY, ""))


def plan_values(group) -> dict[str, list[str]]:
    """Värdena per grupp i planens ÖP-katalog (utvecklingsinriktningen: temana, de kompletterande), som i kartan."""
    from . import model
    from .project import plan_storage
    storage = plan_storage(group)
    lookups = {lookup.name: storage.read_lookup(lookup) for lookup in model.LOOKUPS}
    values = {}
    for category in model.CATEGORIES:
        if category.key not in styles.GROUPS:
            continue
        name = category.kompletterande if category.key == "utvecklingsinriktning" else category.lookup
        values[category.key] = lookups.get(name) or list(styles.STYLES.get(category.key, {}))
    return values


def write(group, overrides: Overrides) -> None:
    from .project import plan_storage
    plan_storage(group).write_meta({KEY: dump(overrides)})


def refresh(group, overrides: Overrides | None = None) -> None:
    """Ritar om planens innehållslager med planens symboler (efter en ändring i symbolhanteraren)."""
    from . import model, symbology, utbyggnad
    from .project import layer_in_group, plan_storage
    storage = plan_storage(group)
    overrides = read(group) if overrides is None else overrides
    lookups = {lookup.name: storage.read_lookup(lookup) for lookup in model.LOOKUPS}
    stages = utbyggnad.parse(storage.read_meta().get(utbyggnad.KEY, ""))
    with styles.overridden(overrides):
        for layer_def in model.CONTENT_LAYERS:
            layer = layer_in_group(group, layer_def.name)
            if layer is None:
                continue
            labels_on = layer.labelsEnabled()  # Dölj texter ska fortsätta gälla
            symbology.apply(layer, layer_def.category, lookups, stages)
            if layer.labeling() is not None and not labels_on:
                layer.setLabelsEnabled(False)
            layer.triggerRepaint()
