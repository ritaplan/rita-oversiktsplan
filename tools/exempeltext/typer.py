"""Byggstenarna i exemplets text. Ett stycke är en vanlig sträng (``**fet**`` markerar fet stil)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Image:
    """En bild i ``tools/exempelbilder``: bredd som andel av textbredden, alternativtext och bildtext."""
    file: str
    share: float
    alt: str
    caption: str

    def __hash__(self) -> int:
        return id(self)


@dataclass
class Bullets:
    """En punktlista."""
    items: list[str]


@dataclass
class Numbered:
    """En numrerad lista."""
    items: list[str]


@dataclass
class Table:
    """En tabell; första raden är rubrikrad. Rubriken står ovanför, källan under."""
    rows: list[list[str]]
    caption: str = ""
    source: str = ""


@dataclass
class Columns:
    """Delar som står i spalter (ett eget avsnitt i Word). En bilds andel gäller spaltens bredd."""
    parts: list
    count: int = 2


@dataclass
class Cover:
    kommun: str
    title: str
    subtitle: str
    image: Image
    stage: str
    lines: list[str] = field(default_factory=list)
