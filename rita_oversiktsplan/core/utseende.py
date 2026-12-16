"""Webbkartans utseende: en egen rubrik och logotyp i toppfältet, toppfältets färg, höjd och rubrikens färg och typsnitt, och accentfärgen.

Ren Python (ingen QGIS). Utan val ser webbkartan ut som förut, med Rita-märkets färger: toppfältet i Tusch och
accenten i Gummiband. Valen följer med i plan.json som ``utseende`` (se :func:`write`), och textkarta.js räknar
fram de ljusa och mörka varianterna av accentfärgen och textfärgen i toppfältet, så att texten går att läsa."""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

LOGO_NAME = "logotyp"  # filen i webbkartans mapp: logotyp.png, logotyp.svg …
LOGO_TYPES = (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif")
LOGO_MAX_BYTES = 2_000_000
BAR = "#16181a"  # Tusch: toppfältet som förval
ACCENT = "#e2553a"  # Gummiband: accenten som förval
HEIGHT = 38  # toppfältets höjd i punkter (px) som förval: 2,4rem
MIN_HEIGHT, MAX_HEIGHT = 32, 160
MIN_LOGO_SIZE, MAX_LOGO_SIZE = 16, 150  # logotypens höjd i punkter; 0 = fältets höjd
MIN_TITLE_SIZE, MAX_TITLE_SIZE = 12, 48  # rubrikens storlek i punkter; 0 = efter fältets höjd
FONT_NAME = "rubriktypsnitt"  # en egen typsnittsfil i webbkartans mapp: rubriktypsnitt.woff2 …
FONT_TYPES = (".woff2", ".woff", ".ttf", ".otf")
FONT_MAX_BYTES = 2_000_000
# typsnitt som de flesta datorer har; ett annat namn fungerar bara hos den som har typsnittet (annars systemets)
FONTS = ("Arial", "Calibri", "Georgia", "Segoe UI", "Tahoma", "Times New Roman", "Trebuchet MS", "Verdana")
_FONT = re.compile(r"[\w .\-]{1,60}")  # bara bokstäver, siffror, mellanslag, punkt och bindestreck
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


@dataclass(frozen=True)
class Appearance:
    """``title`` ersätter planens titel i toppfältet, ``logo`` är sökvägen till en bildfil, ``bar`` och ``accent``
    färger som ``#rrggbb`` (``text`` = rubrikens färg i toppfältet; tom = vit eller svart, det som syns bäst) och
    ``font`` rubrikens typsnitt (ett namn) och ``font_file`` en typsnittsfil som följer med webbkartan, och
    ``title_size`` rubrikens storlek och ``logo_size`` logotypens höjd i punkter, och ``height`` toppfältets höjd i punkter. Tomt (0) = förvalet."""
    title: str = ""
    logo: str = ""
    bar: str = ""
    accent: str = ""
    height: int = 0
    text: str = ""
    font: str = ""
    font_file: str = ""
    title_size: int = 0
    logo_size: int = 0


def color(value: str, default: str) -> str:
    """Färgen som ``#rrggbb`` med små bokstäver, eller tom när den är förvalet (eller tom)."""
    value = (value or "").strip().lower()
    if not value:
        return ""
    if not _HEX.fullmatch(value):
        raise ValueError(f"Färgen {value!r} är inte en färg som #rrggbb.")
    return "" if value == default else value


def _luminance(value: str) -> float:
    def channel(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(value[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    """Kontrasten mellan två färger ``#rrggbb`` enligt WCAG 2 (1–21)."""
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def text_problem(text: str, bar: str) -> Optional[str]:
    """En varning när rubrikens färg är svår att läsa mot toppfältet (under 4,5:1), annars None."""
    if not text:
        return None
    ratio = contrast(text, bar or BAR)
    if ratio < 4.5:
        return (f"Rubriken blir svår att läsa: kontrasten mot toppfältet är {ratio:.1f}:1, minst 4,5:1 behövs. "
                "Välj en ljusare eller mörkare färg, eller Automatisk.")
    return None


def font_problem(name: str, path: str) -> Optional[str]:
    """Varför typsnittet inte går att använda, eller None (också när inget är valt)."""
    name = (name or "").strip()
    if name and not _FONT.fullmatch(name):
        return "Typsnittets namn får bara ha bokstäver, siffror, mellanslag, punkt och bindestreck."
    if not (path or "").strip():
        return None
    file = Path(path.strip())
    if file.suffix.lower() not in FONT_TYPES:
        return "Typsnittsfilen måste vara WOFF2, WOFF, TTF eller OTF."
    if not file.is_file():
        return f"Typsnittsfilen finns inte: {file}"
    if file.stat().st_size > FONT_MAX_BYTES:
        return "Typsnittsfilen är större än 2 MB."
    return None


def logo_problem(path: str) -> Optional[str]:
    """Varför logotypen inte går att använda, eller None (också när ingen är vald)."""
    if not (path or "").strip():
        return None
    file = Path(path.strip())
    if file.suffix.lower() not in LOGO_TYPES:
        return "Logotypen måste vara en bild: PNG, JPEG, SVG, WebP eller GIF."
    if not file.is_file():
        return f"Logotypen finns inte: {file}"
    if file.stat().st_size > LOGO_MAX_BYTES:
        return "Logotypen är större än 2 MB. Spara en mindre bild: den visas bara några centimeter stor."
    return None


def write(appearance: Optional[Appearance], folder: str | Path) -> dict:
    """Kopierar logotypen till ``folder`` (en logotyp från en tidigare export tas bort) och ger ``utseende`` för
    plan.json: bara det som skiljer sig från förvalet."""
    folder = Path(folder)
    for old in [*folder.glob(f"{LOGO_NAME}.*"), *folder.glob(f"{FONT_NAME}.*")]:
        if old.is_file() and old.suffix.lower() in LOGO_TYPES + FONT_TYPES:
            old.unlink()
    if appearance is None:
        return {}
    problem = logo_problem(appearance.logo) or font_problem(appearance.font, appearance.font_file)
    if problem:
        raise ValueError(problem)
    result = {}
    title = " ".join(appearance.title.split())
    if title:
        result["rubrik"] = title
    if appearance.logo.strip():
        source = Path(appearance.logo.strip())
        name = LOGO_NAME + source.suffix.lower().replace(".jpeg", ".jpg")
        shutil.copyfile(source, folder / name)
        result["logotyp"] = name
    bar = color(appearance.bar, BAR)
    if bar:
        result["topp"] = bar
    accent = color(appearance.accent, ACCENT)
    if accent:
        result["accent"] = accent
    text = (appearance.text or "").strip().lower()
    if text:
        if not _HEX.fullmatch(text):
            raise ValueError(f"Färgen {text!r} är inte en färg som #rrggbb.")
        result["text"] = text
    font = " ".join((appearance.font or "").split())
    if appearance.font_file.strip():
        source = Path(appearance.font_file.strip())
        name = FONT_NAME + source.suffix.lower()
        shutil.copyfile(source, folder / name)
        result["typsnitt"] = {"namn": font or source.stem, "fil": name}
    elif font:
        result["typsnitt"] = {"namn": font}
    if appearance.logo_size:
        if not MIN_LOGO_SIZE <= appearance.logo_size <= MAX_LOGO_SIZE:
            raise ValueError(f"Logotypens storlek ska vara {MIN_LOGO_SIZE}–{MAX_LOGO_SIZE} punkter.")
        result["logostorlek"] = int(appearance.logo_size)
    if appearance.title_size:
        if not MIN_TITLE_SIZE <= appearance.title_size <= MAX_TITLE_SIZE:
            raise ValueError(f"Rubrikens storlek ska vara {MIN_TITLE_SIZE}–{MAX_TITLE_SIZE} punkter.")
        result["rubrikstorlek"] = int(appearance.title_size)
    if appearance.height and appearance.height != HEIGHT:
        if not MIN_HEIGHT <= appearance.height <= MAX_HEIGHT:
            raise ValueError(f"Toppfältets höjd ska vara {MIN_HEIGHT}–{MAX_HEIGHT} punkter.")
        result["hojd"] = int(appearance.height)
    return result
