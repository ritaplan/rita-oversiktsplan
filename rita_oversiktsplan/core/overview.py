"""Översikten över planens innehåll: en rad per innehållstyp med antalet objekt som har den, och var de finns."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Hashable, Iterator

from . import model
from .content import plain
from .project import draft_layers, layer_in_group

UNASSIGNED = "Att tilldela"
DRAFT_NAMES = {"polygon": "Ytor", "line": "Linjer", "point": "Punkter"}
MAX_NAMES = 12  # så många objektnamn räknas upp på en rad


@dataclass(frozen=True)
class Entry:
    """En rad i översikten. ``key`` pekar ut samma rad när planen läses om."""
    key: Hashable
    group: str
    name: str
    detail: str
    count: int


def _content(group) -> Iterator[tuple]:
    """(nyckel, kategori, lager, objekt) för allt innehåll. Nyckeln är gruppen, innehållstypen och den kompletterande typen."""
    for layer_def in model.CONTENT_LAYERS:
        layer = layer_in_group(group, layer_def.name)
        if layer is None:
            continue
        extra = layer.fields().indexOf("kompletterandeInnehallstyp") >= 0
        for feature in layer.getFeatures():
            key = (layer_def.category.key, str(plain(feature["innehallstyp_varde"]) or ""),
                   str(plain(feature["kompletterandeInnehallstyp"]) or "") if extra else "")
            yield key, layer_def.category, layer, feature


def _names(names: list[str], without_geometry: int) -> str:
    shown = list(dict.fromkeys(n for n in names if n))
    text = ", ".join(shown[:MAX_NAMES]) + (f" och {len(shown) - MAX_NAMES} till" if len(shown) > MAX_NAMES else "")
    note = f"{without_geometry} utan geometri" if without_geometry else ""
    return f"{text} ({note})" if text and note else text or note


def read(group) -> list[Entry]:
    result = []
    for suffix, layer in draft_layers(group).items():
        if layer is not None and layer.featureCount() > 0:
            result.append(Entry((UNASSIGNED, suffix, ""), UNASSIGNED, DRAFT_NAMES[suffix], "Har inget innehåll än",
                                layer.featureCount()))
    names: dict[tuple, list[str]] = {}
    missing: dict[tuple, int] = {}
    for key, _, _, feature in _content(group):
        names.setdefault(key, []).append(str(plain(feature["namn"]) or ""))
        missing[key] = missing.get(key, 0) + (not feature.hasGeometry())
    for category in model.CATEGORIES:
        for key in sorted((k for k in names if k[0] == category.key), key=lambda k: (k[1].lower(), k[2].lower())):
            title = (key[1] or "Innehållstyp ej vald") + (f" ({key[2]})" if key[2] else "")
            result.append(Entry(key, category.alias, title, _names(names[key], missing[key]), len(names[key])))
    return result


def locate(group, key: tuple) -> list[tuple]:
    """(lager, objektens id) för en rad. Läses när man klickar: objektens id ändras när planen sparas."""
    if key[0] == UNASSIGNED:
        layer = draft_layers(group).get(key[1])
        return [(layer, list(layer.allFeatureIds()))] if layer is not None else []
    found: dict[str, tuple] = {}
    for other, _, layer, feature in _content(group):
        if other == key:
            found.setdefault(layer.id(), (layer, []))[1].append(feature.id())
    return list(found.values())
