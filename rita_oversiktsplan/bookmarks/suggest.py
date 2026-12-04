"""Föreslagna kopplingar mellan planhandlingens avsnitt och planens innehåll, utifrån rubrikerna. Ren Python.

En översiktsplans rubriker heter ofta som värdena i ÖP-katalogen ("Bostadsbebyggelse", "Risk för översvämning") eller
som platserna i planen ("Norrby", "Hamnen"). Förslagen bygger bara på rubrikerna, inte på brödtexten: att en plats
nämns i ett stycke om något annat ska inte ge en koppling. I tur och ordning:

1. Rubriken heter som ett värde i ÖP-katalogen: allt innehåll med det värdet.
2. Rubriken nämner ett objekts namn: de objekten (och bara de som också har värdet om rubriken nämner ett värde).
3. Rubriken innehåller ett värde (minst två ord eller tio tecken, så att korta ord som "Vatten" inte ger träffar i
   "Vatten och avlopp"): allt innehåll med det värdet.
4. En allmän rubrik som "Ställningstaganden" (rubriken pekade ut en avsnittstyp) ärver rubriken ovanför.

Står rubriken under en rubrik som heter som en innehållskategori ("Utvecklingsinriktning", "Mark- och
vattenanvändning", "Konsekvenser"), väljs bara innehåll i den kategorin: "Vatten" under Konsekvenser är inte
mark- och vattenanvändningens vatten. Kapitelrubriker som bara heter som en kategori ger
inga förslag (de skulle annars kopplas till nästan hela planen), utom när kategorin också är ett värde
("Bostadsförsörjning")."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from ..core import model
from ..core import planhandling as ph

PLAN_KIND = "plan"  # samma som session.PLAN_KIND (importeras inte för att undvika en cirkel)
MIN_CONTAINED = 10  # ett värde som står inne i en längre rubrik måste vara minst så långt, eller flera ord
MIN_NAME = 3


@dataclass
class Suggestion:
    identities: set[str] = field(default_factory=set)
    reason: str = ""


def norm(text: str) -> str:
    """Rubrik eller värde för jämförelse: gemener, utan numrering först och skiljetecken sist."""
    text = re.sub(r"^\s*(\d+(\.\d+)*\.?|[a-z]\))\s+", "", text.casefold())
    text = text.replace("–", "-").replace("—", "-")
    return " ".join(text.split()).strip(" .:;,")


def same(a: str, b: str) -> bool:
    """Samma ord, eller en böjningsform: "grönområde" och "grönområden", "verksamhet" och "verksamheter"."""
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short) >= 5 and long_.startswith(short) and len(long_) - len(short) <= 3 and " " not in long_[len(short):]


def contains(text: str, part: str) -> bool:
    """``part`` står som hela ord i ``text``."""
    return bool(part) and re.search(r"(?<!\w)" + re.escape(part) + r"(?!\w)", text) is not None


# Kapitelrubriker som heter som en innehållskategori även när planen saknar innehåll i den (till exempel Konsekvenser).
# Lagrets namn och ÖP-katalogens namn är samma kategori ("LIS" och "Landsbygdsutveckling i strandnära läge").
CHAPTERS = tuple(dict.fromkeys(name for c in model.CATEGORIES for name in (c.alias, c.catalog)))
_SAME_CATEGORY = {}
for _c in model.CATEGORIES:
    _SAME_CATEGORY.setdefault(norm(_c.alias), _c.key)
    _SAME_CATEGORY.setdefault(norm(_c.catalog), _c.key)


def _category_key(name: str) -> str:
    return _SAME_CATEGORY.get(norm(name), norm(name))


def _within(objects: list, category: Optional[str]) -> list:
    """Innehållet i kategorin om rubriken står under en kategori (kanske inget), annars allt."""
    if category is None:
        return objects
    wanted = _category_key(category)
    return [o for o in objects if _category_key(o.category) == wanted]


def _label(objects: list) -> str:
    values = sorted({o.value for o in objects if o.value})
    return ", ".join(f"”{v}”" for v in values[:3]) + (" m.fl." if len(values) > 3 else "")


def suggest(sections: list[ph.Section], objects: list, links: Optional[dict[int, set[str]]] = None,
            skip: frozenset[int] | set[int] = frozenset()) -> dict[int, Suggestion]:
    """Förslag per avsnitt (index). ``objects`` är planens objekt (``session.PlanObject``). Avsnitt som redan har
    kopplingar i ``links`` (sparade eller gjorda för hand) och avsnitten i ``skip`` får inga förslag; vid arv räknas
    de befintliga kopplingarna före förslagen."""
    links = links or {}
    content = [o for o in objects if o.kind != PLAN_KIND and o.value]
    categories = {norm(name): name for name in CHAPTERS}
    categories.update({norm(o.category): o.category for o in content})
    values = {}
    for o in content:
        values.setdefault(norm(o.value), []).append(o)
    named = [o for o in content if len(norm(o.name)) >= MIN_NAME]
    found: dict[int, Suggestion] = {}

    def parent_of(position: int) -> Optional[ph.Section]:
        level = sections[position].level
        for earlier in reversed(sections[:position]):
            if earlier.level < level:
                return earlier
        return None

    def context(position: int) -> Optional[str]:
        """Kategorin för närmaste rubrik ovanför som heter som en innehållskategori."""
        for heading in reversed(sections[position].path[:-1]):
            key = norm(heading)
            for name, category in categories.items():
                if same(key, name):
                    return category
        return None

    for position, section in enumerate(sections):
        key = norm(section.heading)
        category = context(position)
        suggestion = None

        exact = [o for value, objs in values.items() if same(key, value) for o in objs]
        if exact:
            chosen = _within(exact, category)
            suggestion = Suggestion({o.identity for o in chosen},
                                    f"Rubriken heter som ÖP-katalogens värde {_label(chosen)}.")
        if suggestion is None:
            hits = [o for o in named if contains(key, norm(o.name))]
            longest = {norm(o.name) for o in hits}
            hits = [o for o in hits if not any(n != norm(o.name) and contains(n, norm(o.name)) for n in longest)]
            if hits:
                with_value = [o for o in hits if contains(key, norm(o.value))]
                chosen = _within(with_value or hits, category)
                names = sorted({o.name for o in chosen})
                suggestion = Suggestion({o.identity for o in chosen},
                                        "Rubriken nämner " + ", ".join(f"”{n}”" for n in names) + ".")
        if suggestion is None:
            inside = [o for value, objs in values.items()
                      if (" " in value or len(value) >= MIN_CONTAINED) and contains(key, value) for o in objs]
            if inside:
                chosen = _within(inside, category)
                suggestion = Suggestion({o.identity for o in chosen},
                                        f"Rubriken innehåller ÖP-katalogens värde {_label(chosen)}.")
        if suggestion is None and section.reason in (ph.LIKE, ph.WORD):
            parent = parent_of(position)
            source = None
            if parent is not None:
                source = links.get(parent.index) or (found[parent.index].identities if parent.index in found else None)
            if source:
                suggestion = Suggestion(set(source), f"Samma innehåll som rubriken ovanför ({parent.heading}).")
        if suggestion is not None and suggestion.identities:  # tomt: kapitlets kategori har inget sådant innehåll
            found[section.index] = suggestion
    return {index: s for index, s in found.items() if index not in skip and not links.get(index)}

