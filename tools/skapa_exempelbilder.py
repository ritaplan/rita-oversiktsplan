"""Skapar bilderna i exemplet på planhandling: kartor ur exempelplanen, diagram och illustrationer.

    $env:QT_QPA_PLATFORM = "windows"   # riktiga typsnitt i kartans texter (offscreen ritar rutor)
    & "C:\\Program Files\\QGIS 4.2.2\\bin\\python-qgis.bat" tools/skapa_exempelbilder.py
    # skriver tools/exempelbilder/*.png; skapa sedan exemplet igen med skapa_exempel_planhandling.py

Kartorna ritas ur ``exempel/Exempelplan_Exempelstad.gpkg`` (skapa den först med ``skapa_exempelplan.py``) med
pluginets symboler, utan bakgrundskarta, med rubrik, skalstock och norrpil. Diagrammen och illustrationerna ritas med
QPainter. Bilderna har olika bredd i dokumentet (hela textbredden, två tredjedelar, hälften, en tredjedel), så att man
ser hur bilder skalar i webbkartan. Allt är påhittat, som resten av exemplet. Kräver QGIS Python.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = Path(__file__).resolve().parent / "exempelbilder"
PLAN = ROOT / "exempel" / "Exempelplan_Exempelstad.gpkg"
TUSCH, GUMMIBAND, RITPAPPER, HJALPLINJE = "#16181a", "#e2553a", "#f5f5f2", "#c9c9c2"
GRA = "#5d6267"

MVA = "innehall_op_markochvattenanvandning_"
UI = "innehall_op_utvecklingsinriktning_"
# (fil, rubrik, tabeller som ritas, område att visa (None = hela kommunen), förstoring av området)
MAPS = (
    ("karta_utvecklingsinriktning.png", "Utvecklingsinriktning 2045", (UI, MVA), None, 1.0),
    ("karta_markanvandning.png", "Mark- och vattenanvändning", (MVA,), None, 1.0),
    ("karta_exempelstad.png", "Exempelstad: utvecklingsområden", (UI + "polygon", UI + "point", MVA), "Exempelstad",
     1.15),
    ("karta_bergsjo.png", "Bergsjö", (UI + "polygon", MVA), "Bergsjö", 1.6),
    ("karta_riksintressen.png", "Riksintressen", ("innehall_op_riksintressenop_", MVA + "polygon"), None, 1.0),
    ("karta_lis_kulturmiljo.png", "LIS-områden och särskilt värdefulla kulturmiljöer",
     ("innehall_op_lis_", "innehall_op_sarskiltvardefulla", MVA + "polygon"), None, 1.0),
    ("karta_klimat.png", "Klimatrelaterade risker i Exempelstad", ("innehall_op_klimatrelateradrisk_", MVA),
     "Exempelstad", 1.15),
)


def _image(width: int, height: int, background: str = "#ffffff"):
    from qgis.PyQt.QtGui import QColor, QImage
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(QColor(background))
    return image


def _painter(image):
    from qgis.PyQt.QtGui import QPainter
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    return painter


def _font(size: float, bold: bool = False):
    from qgis.PyQt.QtGui import QFont
    font = QFont("Segoe UI")
    font.setPixelSize(round(size))
    font.setBold(bold)
    return font


# -- kartor -----------------------------------------------------------------------------------------------------------
def _nice_length(metres: float) -> int:
    """Ett jämnt avstånd (1, 2 eller 5 gånger tiopotens) som är högst ``metres``."""
    power = 10 ** math.floor(math.log10(metres))
    return int(max(f * power for f in (1, 2, 5) if f * power <= metres))


def _decorate(image, title: str, metres_per_pixel: float) -> None:
    """Rubrik uppe till vänster, norrpil uppe till höger och skalstock nere till vänster."""
    from qgis.PyQt.QtCore import QPointF, QRectF, Qt
    from qgis.PyQt.QtGui import QColor, QPen, QPolygonF
    painter = _painter(image)
    width, height = image.width(), image.height()
    painter.setFont(_font(30, True))
    box = painter.boundingRect(QRectF(0, 0, width, 60), Qt.AlignmentFlag.AlignLeft, title)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 230))
    painter.drawRoundedRect(QRectF(24, 24, box.width() + 40, box.height() + 24), 6, 6)
    painter.setPen(QColor(TUSCH))
    painter.drawText(QRectF(44, 36, box.width() + 4, box.height()), Qt.AlignmentFlag.AlignLeft, title)
    # norrpil
    x, y = width - 70, 50
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 230))
    painter.drawEllipse(QPointF(x, y + 26), 40, 40)
    painter.setBrush(QColor(TUSCH))
    painter.drawPolygon(QPolygonF([QPointF(x, y), QPointF(x + 14, y + 44), QPointF(x, y + 34),
                                   QPointF(x - 14, y + 44)]))
    painter.setFont(_font(20, True))
    painter.drawText(QRectF(x - 20, y + 42, 40, 26), Qt.AlignmentFlag.AlignHCenter, "N")
    # skalstock
    metres = _nice_length(metres_per_pixel * width * 0.22)
    bar = metres / metres_per_pixel
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 230))
    painter.drawRoundedRect(QRectF(24, height - 84, bar + 48, 60), 6, 6)
    for i in range(4):
        painter.setBrush(QColor(TUSCH if i % 2 == 0 else "#ffffff"))
        painter.drawRect(QRectF(48 + i * bar / 4, height - 52, bar / 4, 9))
    painter.setPen(QPen(QColor(TUSCH), 1.5))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(QRectF(48, height - 52, bar, 9))
    painter.setFont(_font(19))
    label = f"{metres // 1000} km" if metres >= 1000 else f"{metres} m"
    painter.drawText(QRectF(48, height - 80, bar, 24), Qt.AlignmentFlag.AlignLeft, "0")
    painter.drawText(QRectF(48, height - 80, bar, 24), Qt.AlignmentFlag.AlignRight, label)
    painter.end()


def plan_maps(plan: Path = PLAN, width: int = 1600, height: int = 1150) -> list[Path]:
    """Kartorna i ``MAPS`` ur exempelplanen, med pluginets symboler."""
    from qgis.core import QgsMapRendererSequentialJob, QgsMapSettings, QgsProject, QgsRectangle
    from qgis.PyQt.QtCore import QSize
    from qgis.PyQt.QtGui import QColor
    from rita_oversiktsplan.core.project import active_plan_group, layer_in_group, load_plan

    project = QgsProject.instance()
    load_plan(plan, project)
    group = active_plan_group(project)
    ordered = [node.layer() for node in group.findLayers() if node.layer() is not None]
    tables = {layer.id(): layer.source().split("layername=")[-1].split("|")[0] for layer in ordered}
    areas = {f["namn"]: f.geometry().boundingBox() for f in layer_in_group(group, "innehall_op_omrade").getFeatures()}
    whole = layer_in_group(group, "innehall_op_plangeometri").extent()
    made = []
    for file, title, prefixes, area, zoom in MAPS:
        layers = [layer for layer in ordered if layer.featureCount() and tables[layer.id()] != "innehall_op_omrade"
                  and any(tables[layer.id()].startswith(p) for p in prefixes)]
        extent = QgsRectangle(areas[area] if area else whole)
        extent.scale(zoom if area else 1.04)
        settings = QgsMapSettings()
        settings.setLayers(layers)
        settings.setDestinationCrs(layers[0].crs())
        settings.setOutputSize(QSize(width, height))
        settings.setBackgroundColor(QColor(RITPAPPER))
        settings.setOutputDpi(144)
        settings.setExtent(extent)
        job = QgsMapRendererSequentialJob(settings)
        job.start()
        job.waitForFinished()
        image = job.renderedImage()
        _decorate(image, title, settings.mapUnitsPerPixel())
        image.save(str(OUT / file))
        made.append(OUT / file)
    project.clear()
    return made


# -- diagram ----------------------------------------------------------------------------------------------------------
def _bars(path: Path, title: str, labels: list[str], values: list[float], highlight: list[bool], top_value: float,
          step_value: float, note: str, width: int = 1100, height: int = 620, label_every: int = 1) -> Path:
    from qgis.PyQt.QtCore import QRectF, Qt
    from qgis.PyQt.QtGui import QColor, QPen
    image = _image(width, height)
    painter = _painter(image)
    left, right, top, bottom = 110, 30, 76, 84
    painter.setPen(QColor(TUSCH))
    painter.setFont(_font(30, True))
    painter.drawText(QRectF(left, 12, width, 50), Qt.AlignmentFlag.AlignLeft, title)
    plot_h = height - top - bottom
    painter.setFont(_font(20))
    value = 0.0
    while value <= top_value:
        y = top + plot_h * (1 - value / top_value)
        painter.setPen(QPen(QColor(HJALPLINJE), 1))
        painter.drawLine(left, round(y), width - right, round(y))
        painter.setPen(QColor(GRA))
        painter.drawText(QRectF(0, y - 14, left - 14, 28), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         f"{value:,.0f}".replace(",", " "))
        value += step_value
    step = (width - left - right) / len(labels)
    for index, (label, value, red) in enumerate(zip(labels, values, highlight)):
        x = left + index * step + step * 0.16
        bar_h = plot_h * value / top_value
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(GUMMIBAND if red else GRA))
        painter.drawRoundedRect(QRectF(x, top + plot_h - bar_h, step * 0.68, bar_h), 3, 3)
        if index % label_every == 0:
            painter.setPen(QColor(TUSCH))
            painter.drawText(QRectF(x - 30, top + plot_h + 10, step * 0.68 + 60, 30), Qt.AlignmentFlag.AlignHCenter,
                             label)
    painter.setFont(_font(19))
    painter.setPen(QColor(GRA))
    painter.drawText(QRectF(left, height - 38, width, 30), Qt.AlignmentFlag.AlignLeft, note)
    painter.end()
    image.save(str(path))
    return path


def population(path: Path) -> Path:
    years = [2000, 2005, 2010, 2015, 2020, 2025, 2030, 2035, 2040, 2045]
    people = [27_900, 28_200, 28_600, 29_300, 30_100, 30_900, 32_200, 33_600, 35_000, 36_500]
    return _bars(path, "Invånare i Exempelstads kommun 2000–2045", [str(y) for y in years], people,
                 [y > 2025 for y in years], 40_000, 10_000, "Grått: utfall.  Rött: prognos med planens bostadsbyggande.")


def housing(path: Path) -> Path:
    years = list(range(2015, 2046))
    built = [140, 95, 180, 210, 160, 120, 230, 260, 150, 110, 170]
    planned = [280] * 5 + [300] * 10 + [260] * 6
    values = built + planned[: len(years) - len(built)]
    return _bars(path, "Färdigställda bostäder per år 2015–2045", [str(y) for y in years], values,
                 [y > 2025 for y in years], 400, 100, "Grått: utfall.  Rött: planens bostadsbyggande (riktlinjer för "
                 "bostadsförsörjning).", label_every=5)


def age_groups(path: Path, width: int = 1100, height: int = 620) -> Path:
    """Liggande staplar: andel av befolkningen per åldersgrupp 2025 och 2045."""
    from qgis.PyQt.QtCore import QRectF, Qt
    from qgis.PyQt.QtGui import QColor
    groups = ["0–5 år", "6–15 år", "16–19 år", "20–64 år", "65–79 år", "80 år och äldre"]
    now = [6.4, 11.8, 4.6, 53.9, 17.0, 6.3]
    later = [6.6, 11.2, 4.5, 52.1, 16.4, 9.2]
    image = _image(width, height)
    painter = _painter(image)
    painter.setPen(QColor(TUSCH))
    painter.setFont(_font(30, True))
    painter.drawText(QRectF(40, 12, width, 50), Qt.AlignmentFlag.AlignLeft, "Befolkningen efter ålder, andel i procent")
    left, top, row = 230, 84, (height - 150) / len(groups)
    scale = (width - left - 120) / 60
    painter.setFont(_font(20))
    for index, (group, a, b) in enumerate(zip(groups, now, later)):
        y = top + index * row
        painter.setPen(QColor(TUSCH))
        painter.drawText(QRectF(20, y, left - 36, row * 0.8), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         group)
        for offset, value, color in ((0.08, a, GRA), (0.42, b, GUMMIBAND)):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(QRectF(left, y + row * offset, value * scale, row * 0.32), 3, 3)
            painter.setPen(QColor(TUSCH))
            painter.drawText(QRectF(left + value * scale + 8, y + row * offset - 4, 90, row * 0.4),
                             Qt.AlignmentFlag.AlignVCenter, f"{value:.1f}".replace(".", ","))
    painter.setFont(_font(19))
    painter.setPen(QColor(GRA))
    painter.drawText(QRectF(left, height - 44, width, 30), Qt.AlignmentFlag.AlignLeft,
                     "Grått: 2025.  Rött: prognos 2045.")
    painter.end()
    image.save(str(path))
    return path


# -- illustrationer ---------------------------------------------------------------------------------------------------
def street_section(path: Path, width: int = 900, height: int = 420) -> Path:
    """Vägen till hamnen i genomskärning: gång och cykel, grönremsa, körbana, grönremsa."""
    from qgis.PyQt.QtCore import QPointF, QRectF, Qt
    from qgis.PyQt.QtGui import QColor, QPen, QPolygonF
    image = _image(width, height, RITPAPPER)
    painter = _painter(image)
    ground = 300
    parts = [("Gång och cykel\n4 m", 4, "#d9d4c7"), ("Grönremsa\n3 m", 3, "#b9d8a8"), ("Körbana\n7 m", 7, "#8f938f"),
             ("Grönremsa\n3 m", 3, "#b9d8a8")]
    total = sum(p[1] for p in parts)
    x = 60.0
    scale = (width - 120) / total
    painter.setFont(_font(19))
    for label, metres, color in parts:
        w = metres * scale
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawRect(QRectF(x, ground, w, 22))
        if "Grön" in label:  # ett träd mitt i remsan
            painter.setBrush(QColor("#6b8f4e"))
            painter.drawEllipse(QPointF(x + w / 2, ground - 120), 52, 60)
            painter.setBrush(QColor("#6b5b45"))
            painter.drawRect(QRectF(x + w / 2 - 6, ground - 70, 12, 70))
        if label.startswith("Körbana"):  # mittlinje
            painter.setPen(QPen(QColor("#ffffff"), 3, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(x + 8, ground + 11), QPointF(x + w - 8, ground + 11))
        painter.setPen(QColor(TUSCH))
        painter.drawText(QRectF(x, ground + 32, w, 60), Qt.AlignmentFlag.AlignHCenter, label)
        x += w
    painter.setPen(QPen(QColor(TUSCH), 2))
    painter.drawLine(QPointF(40, ground + 22), QPointF(width - 40, ground + 22))
    painter.setPen(QPen(QColor(TUSCH), 4))  # en cyklist som en enkel figur
    painter.setBrush(Qt.BrushStyle.NoBrush)
    cx = 60 + 2 * scale
    painter.drawEllipse(QPointF(cx - 22, ground - 16), 15, 15)
    painter.drawEllipse(QPointF(cx + 22, ground - 16), 15, 15)
    painter.drawPolyline(QPolygonF([QPointF(cx - 22, ground - 16), QPointF(cx - 2, ground - 44),
                                    QPointF(cx + 22, ground - 16)]))
    painter.drawLine(QPointF(cx - 2, ground - 44), QPointF(cx + 4, ground - 78))
    painter.setBrush(QColor(TUSCH))
    painter.drawEllipse(QPointF(cx + 6, ground - 90), 9, 9)
    painter.setFont(_font(26, True))
    painter.drawText(QRectF(40, 20, width, 40), Qt.AlignmentFlag.AlignLeft, "Vägen till hamnen, sektion")
    painter.end()
    image.save(str(path))
    return path


def _sky(painter, width, height, horizon, top="#bcd9ee", bottom="#eef5f8"):
    from qgis.PyQt.QtGui import QColor, QLinearGradient
    sky = QLinearGradient(0, 0, 0, horizon)
    sky.setColorAt(0, QColor(top))
    sky.setColorAt(1, QColor(bottom))
    painter.fillRect(0, 0, width, round(horizon) + 1, sky)


def _tree(painter, x, y, r, color="#4f7a3a"):
    from qgis.PyQt.QtCore import QPointF
    from qgis.PyQt.QtGui import QColor
    from qgis.PyQt.QtCore import Qt
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#6b5b45"))
    painter.drawRect(round(x - r * 0.12), round(y - r * 0.6), max(2, round(r * 0.24)), round(r * 0.7))
    painter.setBrush(QColor(color))
    painter.drawEllipse(QPointF(x, y - r * 1.4), r, r * 1.2)


def _spruce(painter, x, y, h, color="#2f5132"):
    from qgis.PyQt.QtCore import QPointF, Qt
    from qgis.PyQt.QtGui import QColor, QPolygonF
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawPolygon(QPolygonF([QPointF(x, y - h), QPointF(x + h * 0.22, y), QPointF(x - h * 0.22, y)]))


def green_corridor(path: Path, width: int = 600, height: int = 400) -> Path:
    """En stämningsbild: ån med träd på båda sidor och en gångväg."""
    from qgis.PyQt.QtCore import QPointF, Qt
    from qgis.PyQt.QtGui import QColor, QPainterPath, QPen
    image = _image(width, height)
    painter = _painter(image)
    _sky(painter, width, height, height * 0.55)
    painter.fillRect(0, round(height * 0.5), width, height, QColor("#9cc283"))
    river = QPainterPath(QPointF(width * 0.42, height * 0.5))
    river.cubicTo(QPointF(width * 0.55, height * 0.65), QPointF(width * 0.2, height * 0.8), QPointF(width * 0.25, height))
    river.lineTo(QPointF(width * 0.75, height))
    river.cubicTo(QPointF(width * 0.6, height * 0.8), QPointF(width * 0.75, height * 0.62), QPointF(width * 0.5, height * 0.5))
    river.closeSubpath()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#6fa9d6"))
    painter.drawPath(river)
    walk = QPainterPath(QPointF(width * 0.6, height * 0.5))
    walk.cubicTo(QPointF(width * 0.8, height * 0.7), QPointF(width * 0.85, height * 0.85), QPointF(width * 0.98, height))
    painter.setPen(QPen(QColor("#e8dfc8"), 16))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(walk)
    for index in range(14):  # träd längs ån, mindre längre bort
        side = -1 if index % 2 else 1
        depth = index / 13
        x = width * (0.46 + side * (0.08 + 0.38 * (1 - depth)) * (0.6 + 0.4 * math.sin(index)))
        y = height * (0.5 + 0.45 * (1 - depth))
        _tree(painter, x, y, 14 + 46 * (1 - depth), "#4f7a3a" if index % 3 else "#6b8f4e")
    painter.end()
    image.save(str(path))
    return path


def _houses(painter, x0, base, count, rng, colors, max_h, min_w=40, max_w=90):
    """En rad hus med sadeltak eller platta tak från ``x0`` och åt höger; returnerar var raden slutar."""
    from qgis.PyQt.QtCore import QPointF, QRectF, Qt
    from qgis.PyQt.QtGui import QColor, QPolygonF
    x = x0
    for _ in range(count):
        w = rng.uniform(min_w, max_w)
        h = rng.uniform(max_h * 0.45, max_h)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(rng.choice(colors)))
        painter.drawRect(QRectF(x, base - h, w, h))
        if rng.random() < 0.6:
            painter.setBrush(QColor("#3c3f42"))
            painter.drawPolygon(QPolygonF([QPointF(x - 3, base - h), QPointF(x + w / 2, base - h - w * 0.35),
                                           QPointF(x + w + 3, base - h)]))
        painter.setBrush(QColor(255, 255, 255, 150))
        floors = max(1, int(h // 26))
        for floor in range(floors):
            for col in range(max(1, int(w // 22))):
                painter.drawRect(QRectF(x + 7 + col * 22, base - h + 8 + floor * 26, 9, 12))
        x += w + rng.uniform(2, 10)
    return x


def cover(path: Path, width: int = 1600, height: int = 1000) -> Path:
    """Försättsbladets bild: Exempelstad vid ån och Storfjärden en sommarkväll, skogsåsar bakom."""
    from qgis.PyQt.QtCore import QPointF, Qt
    from qgis.PyQt.QtGui import QColor, QLinearGradient, QPainterPath, QPolygonF
    rng = random.Random(45)
    image = _image(width, height)
    painter = _painter(image)
    horizon = height * 0.52
    _sky(painter, width, height, horizon, "#f3c9a0", "#fbe9d2")
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#fff4dc"))
    painter.drawEllipse(QPointF(width * 0.72, horizon * 0.62), 70, 70)
    for depth, color in ((0.0, "#8aa39a"), (0.5, "#5f7d6b"), (1.0, "#3f5e4b")):  # åsar, ljusare längre bort
        ridge = QPainterPath(QPointF(0, height))
        base = horizon - 90 + depth * 70
        for i in range(0, width + 41, 40):
            ridge.lineTo(QPointF(i, base - 55 * math.sin(i / (230 + depth * 90) + depth * 2) - rng.uniform(0, 12)))
        ridge.lineTo(QPointF(width, height))
        painter.setBrush(QColor(color))
        painter.drawPath(ridge)
    water = QLinearGradient(0, horizon, 0, height)
    water.setColorAt(0, QColor("#9cc3d8"))
    water.setColorAt(1, QColor("#5d93b5"))
    painter.fillRect(0, round(horizon + 40), width, height, water)
    for i in range(40):  # glitter
        painter.setBrush(QColor(255, 244, 220, 140))
        painter.drawRect(round(width * 0.72 + rng.uniform(-120, 120)), round(horizon + 60 + i * 9), round(rng.uniform(10, 60)), 2)
    shore = horizon + 40
    painter.setBrush(QColor("#4b6a52"))
    painter.drawPolygon(QPolygonF([QPointF(0, shore - 30), QPointF(width * 0.62, shore - 20),
                                   QPointF(width * 0.66, shore + 8), QPointF(0, shore + 14)]))
    x = _houses(painter, 40, shore - 6, 10, rng, ["#e8d9c4", "#d9b99b", "#c98f6b", "#e6e1d6", "#b9573e"], 110)
    painter.setBrush(QColor("#f0ece4"))  # kyrktornet
    painter.drawRect(round(x + 10), round(shore - 200), 36, 194)
    painter.setBrush(QColor("#3c3f42"))
    painter.drawPolygon(QPolygonF([QPointF(x + 6, shore - 200), QPointF(x + 28, shore - 290), QPointF(x + 50, shore - 200)]))
    _houses(painter, x + 70, shore - 6, 9, rng, ["#e8d9c4", "#9fb5c4", "#c98f6b", "#e6e1d6"], 140, 50, 110)
    for i in range(18):
        _spruce(painter, rng.uniform(0, width * 0.64), shore + 10, rng.uniform(40, 90))
    for i in range(4):  # segelbåtar
        bx, by = width * (0.7 + 0.07 * i), shore + 70 + 40 * (i % 2)
        painter.setBrush(QColor("#ffffff"))
        painter.drawPolygon(QPolygonF([QPointF(bx, by - 70), QPointF(bx + 30, by - 6), QPointF(bx, by - 6)]))
        painter.setBrush(QColor(TUSCH))
        painter.drawRect(round(bx - 22), round(by - 6), 60, 8)
    painter.end()
    image.save(str(path))
    return path


def harbour(path: Path, width: int = 1200, height: int = 640) -> Path:
    """Skiss av hamnen efter omvandlingen: kvarter längs kajen, träd och ett torg vid vattnet."""
    from qgis.PyQt.QtCore import QRectF, Qt
    from qgis.PyQt.QtGui import QColor
    rng = random.Random(7)
    image = _image(width, height)
    painter = _painter(image)
    horizon = height * 0.62
    _sky(painter, width, height, horizon)
    painter.fillRect(0, round(horizon), width, height, QColor("#7fb0cf"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#d8d2c4"))
    painter.drawRect(QRectF(0, horizon - 14, width, 26))
    _houses(painter, 20, horizon - 14, 12, rng, ["#e6e1d6", "#d9b99b", "#c7d3da", "#b9573e", "#efe6d0"], 230, 60, 120)
    for i in range(9):
        _tree(painter, 60 + i * 130 + rng.uniform(-20, 20), horizon - 10, rng.uniform(24, 34))
    for i in range(6):  # småbåtar vid kajen
        painter.setBrush(QColor("#ffffff" if i % 2 else "#f2d8b5"))
        painter.drawRoundedRect(QRectF(120 + i * 170, horizon + 40 + (i % 3) * 30, 90, 16), 6, 6)
    painter.setFont(_font(26, True))
    painter.setPen(QColor(TUSCH))
    painter.drawText(QRectF(30, 20, width, 40), Qt.AlignmentFlag.AlignLeft, "Hamnen 2045, skiss")
    painter.end()
    image.save(str(path))
    return path


def main() -> None:
    from qgis.core import QgsApplication
    app = QgsApplication([], True)
    app.initQgis()
    from qgis.gui import QgsGui
    QgsGui.editorWidgetRegistry().initEditors()
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    made = plan_maps(Path(sys.argv[1]) if len(sys.argv) > 1 else PLAN)  # en annan plan: som argument
    made += [population(OUT / "befolkning.png"), housing(OUT / "bostadsbyggande.png"),
             age_groups(OUT / "aldersgrupper.png"), street_section(OUT / "gatusektion.png"),
             green_corridor(OUT / "agronstraket.png"), cover(OUT / "omslag.png"), harbour(OUT / "hamnen.png")]
    for path in made:
        print(f"Skapade {path}")
    app.exitQgis()


if __name__ == "__main__":
    main()
