"""Skapar en påhittad översiktsplan (GeoPackage) som hör ihop med exemplet på planhandling.

    & "C:\\Program Files\\QGIS 4.2.2\\bin\\python-qgis.bat" tools/skapa_exempelplan.py
    # skriver exempel/Exempelplan_Exempelstad.gpkg (en befintlig fil ersätts)

Planen motsvarar texten i ``exempel/Exempel_planhandling_Exempelstad.docx`` (se ``skapa_exempel_planhandling.py``).
Exempelstads kommun har fyra orter:

* **Exempelstad**, centralorten vid ån mellan Exempelsjön i norr och Storfjärden i sydost, med utvecklingsområdena
  Norrby, Västra Åsen, Stationsområdet, Centrum och Hamnen,
* **Bergsjö** i väster vid Bergsjön, med Bergsjö strand och Skolbacken,
* **Tallnäs** vid Storfjärdens norra strand, med Tallnäs udde,
* **Mossberga**, kyrkbyn i jordbruksbygden i söder.

Allt innehåll som texten handlar om finns som objekt med samma namn: mark- och vattenanvändning för hela kommunen,
utvecklingsinriktningen, riksintressen, miljökvalitetsnormer, LIS-områden, kulturmiljöer, klimatrisker, övriga
förhållanden, mellankommunala intressen, bostadsförsörjningen och länsstyrelsens invändning. Planen är antagen
(påhittat beslut 2028) och klarar exportens kontroll.

Kommunen (kod 9999), platserna och besluten är påhittade och ligger i ett skogsområde i Dalarna, så att de inte blandas
ihop med en riktig kommun; bakgrundskartan stämmer alltså inte. Planen har inga kopplingar till planhandlingen: dem gör
man själv i *Skapa bokmärken i planhandling*.

Kräver QGIS Python (geometrierna och planens standardvärden går via QGIS).
"""
from __future__ import annotations

import datetime
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = ROOT / "exempel" / "Exempelplan_Exempelstad.gpkg"
TITLE = "Översiktsplan för Exempelstads kommun 2045"
PABORJAT = datetime.date(2027, 1, 15)
ANTAGEN = datetime.date(2028, 6, 12)
LAGA_KRAFT = datetime.date(2028, 7, 10)
DIARIENUMMER = "KS 2027/0042"
X0, Y0 = 470_000, 6_780_000  # SWEREF 99 TM, skog i Dalarna; allt nedan är meter från den punkten

KOMMUN = [(-34000, -6000), (-26000, -20000), (-12000, -28000), (4000, -26000), (20000, -24000), (34000, -14000),
          (34000, 6000), (30000, 20000), (16000, 30000), (-2000, 30000), (-20000, 26000), (-32000, 16000)]
# Ån från Exempelsjön i norr till hamnen i sydost
RIVER = [(4000, 7900), (4300, 6200), (3900, 4600), (4400, 3000), (5600, 1600), (7400, 600), (8600, 0)]
VAGEN_TILL_HAMNEN = [(6900, 7300), (7900, 5400), (8300, 3300), (8700, 1300), (8900, 400)]
NORRBYLEDEN = [(-2000, 7200), (3000, 7350), (6900, 7300), (12000, 7600)]
VAG_999_VAST = [(-34000, 7000), (-27000, 7600), (-20500, 8200), (-12000, 7400), (-2000, 7200)]
VAG_999_OST = [(12000, 7600), (20000, 9500), (27000, 11500), (32500, 12500)]
VAG_888 = [(4600, 2600), (2600, -1500), (-1500, -7000), (-6200, -13600), (-9000, -20000), (-11500, -27500)]
TALLNASVAGEN = [(12000, 7600), (16000, 6200), (20000, 4600), (22600, 3700)]
ASBANAN = [(-34000, 4200), (-26000, 5600), (-20000, 7000), (-12000, 5200), (-3000, 4700), (3000, 4500),
           (5800, 4500), (9000, 4800), (14000, 6000), (22000, 10500), (31500, 16000)]
CYKELSTRAKET = [(-19800, 8600), (-14000, 9400), (-8000, 9000), (-2000, 8200), (2500, 7900), (4100, 7600)]
STORFJARDSLEDEN = [(9200, -1000), (12500, -4200), (15000, -9500), (19500, -13000), (24000, -16000)]
GRONA_KILEN = [(-2500, 2500), (-500, 4200), (1500, 5200), (3300, 5600)]
STORFJARDEN = [(7000, -1200), (7600, 200), (9800, 900), (13000, -400), (17000, 1000), (21000, 1800), (24500, 1200),
               (28000, -1000), (34000, -2000), (34000, -14000), (28000, -17500), (21000, -16500), (15500, -12000),
               (12500, -6500), (9000, -3500)]


# Användningsstatus i mark- och vattenanvändningen (efter preciseringen), så att exemplet visar befintlig, utvecklad
# och ny. Vatten, skog, natur, landsbygd och vindkraft har ingen status.
STATUS = {
    "befintlig": ("Exempelstads bostadsområden", "Exempelstads reningsverk", "Mossberga", "Jordbruksbygden", "Åsen",
                  "Ågrönstråket", "Väg 999 väster om staden", "Väg 999 öster om staden", "Väg 888", "Åsbanan",
                  "Farleden till hamnen", "Sjöbadet", "Bergsjöbadet", "Mossberga skola"),
    "utvecklad": ("Centrum", "Hamnen", "Tallnäs", "Bergsjö", "Stationsområdet", "Tallnäsvägen", "Bergsjö station"),
    "ny": ("Norrby", "Västra Åsen", "Norrby verksamhetsområde", "Bergsjö strand", "Skolbacken", "Tallnäs udde",
           "Norrbyleden", "Exempelstads resecentrum"),
}
STATUS_OF = {name: status for status, names in STATUS.items() for name in names}


def build(path: Path) -> Path:
    """Skriver planen till ``path`` (en befintlig fil ersätts). Kräver en startad QGIS-app (se ``main``)."""
    from qgis.core import QgsGeometry, QgsPointXY, QgsProject, QgsVectorLayerUtils

    from rita_oversiktsplan.core import content, geopackage, model, underlag
    from rita_oversiktsplan.core.project import active_plan_group, layer_in_group, load_plan

    def pt(x, y):
        return QgsPointXY(X0 + x, Y0 + y)

    def point(x, y):
        return QgsGeometry.fromPointXY(pt(x, y))

    def line(points, smooth=True):
        geometry = QgsGeometry.fromPolylineXY([pt(x, y) for x, y in points])
        return geometry.smooth(3, 0.25) if smooth else geometry

    def polygon(points, smooth=True):
        geometry = QgsGeometry.fromPolygonXY([[pt(x, y) for x, y in points]])
        return geometry.smooth(3, 0.25) if smooth else geometry

    def ellipse(cx, cy, rx, ry, n=48, wobble=0.0):
        return polygon([(cx + rx * (1 + wobble * math.sin(3 * a)) * math.cos(a),
                         cy + ry * (1 + wobble * math.cos(2 * a)) * math.sin(a))
                        for a in (2 * math.pi * i / n for i in range(n))], smooth=False)

    def clean(geometry):
        """Tar bort smala spikar och flisor där ytor nästan möts (ÖP-X05) och små rester."""
        geometry = geometry.buffer(-3, 4).buffer(3, 4)
        parts = [p for p in geometry.asGeometryCollection() if p.area() > 20_000]
        return QgsGeometry.collectGeometry(parts) if parts else geometry

    def minus(geometry, *others):
        for other in others:
            geometry = geometry.difference(other)
        return clean(geometry)

    # -- vatten -------------------------------------------------------------------------------------------------
    kommun = polygon(KOMMUN, smooth=False)
    river_line = line(RIVER)
    exempelsjon = ellipse(4200, 9600, 3200, 1700, wobble=0.08)
    bergsjon = ellipse(-23000, 11800, 3600, 2100, wobble=0.12)
    storfjarden = polygon(STORFJARDEN).intersection(kommun)
    tjarn = ellipse(-6000, 21000, 900, 600)
    water = exempelsjon.combine(bergsjon).combine(storfjarden).combine(river_line.buffer(30, 8)).combine(tjarn)

    # -- Exempelstad ----------------------------------------------------------------------------------------------
    green = minus(river_line.buffer(260, 8), water)
    norrby = minus(polygon([(4500, 5300), (6600, 5100), (6900, 6400), (6400, 7000), (4700, 6900)]), green, water)
    verksamheter = polygon([(7200, 5600), (8800, 5700), (9000, 7000), (7300, 7000)])
    stationsomradet = minus(polygon([(4600, 4050), (7000, 4000), (7100, 4950), (4700, 5000)], smooth=False),
                            green, norrby)
    centrum = minus(ellipse(5400, 3100, 950, 750), green, stationsomradet)
    hamnen = minus(polygon([(6700, 300), (8400, 700), (9400, 1900), (8300, 2700), (6500, 1600)]), water)
    vastra_asen = minus(polygon([(1200, 4700), (3300, 4600), (3500, 6600), (1500, 6900), (900, 5800)]), green)
    asen = minus(polygon([(-4500, 800), (1000, 1200), (2600, 3800), (900, 4500), (1200, 7000), (-2500, 6600),
                          (-4800, 3500)]), vastra_asen)
    reningsverket = polygon([(5600, -900), (6600, -700), (6500, 0), (5500, -200)], smooth=False)
    nya = (norrby.combine(verksamheter).combine(stationsomradet).combine(centrum).combine(hamnen)
           .combine(vastra_asen))
    # den befintliga staden runt omkring utvecklingsområdena
    stadens_yta = polygon([(1600, 1000), (4000, 300), (6400, 300), (9600, 1800), (9400, 4300), (9400, 7300),
                           (6500, 7250), (4400, 7300), (1500, 7200), (2400, 4300)])
    bostader_exempelstad = minus(stadens_yta, nya, green, water, asen, reningsverket)
    stad = nya.combine(bostader_exempelstad)

    # -- de andra orterna ---------------------------------------------------------------------------------------
    bergsjo = minus(ellipse(-20000, 8400, 1500, 1050, wobble=0.1), bergsjon)
    bergsjo_strand = minus(polygon([(-21600, 9600), (-19800, 9500), (-19300, 10700), (-20800, 10600)]), bergsjon,
                           bergsjo)
    skolbacken = minus(polygon([(-18700, 7400), (-17400, 7500), (-17300, 8600), (-18600, 8700)]), bergsjo)
    tallnas = minus(ellipse(22500, 3600, 1300, 900, wobble=0.1), water)
    tallnas_udde = minus(polygon([(23600, 2200), (25400, 1900), (25900, 3200), (24300, 3700)]), water, tallnas)
    mossberga = ellipse(-6100, -13700, 800, 600, wobble=0.1)
    orter = bergsjo.combine(bergsjo_strand).combine(skolbacken).combine(tallnas).combine(tallnas_udde) \
        .combine(mossberga)

    # -- landskapet -----------------------------------------------------------------------------------------------
    built = stad.combine(orter).combine(reningsverket)
    stormyren = ellipse(-12500, 16500, 3200, 2200, wobble=0.15)
    vindkraft = polygon([(-9000, 21500), (3000, 21000), (6000, 28500), (-4000, 29500), (-12000, 26000)])
    vindkraft = minus(vindkraft.intersection(kommun), water)
    jordbruk = minus(polygon([(-14000, -22000), (-3000, -24000), (7500, -8000), (8000, -2500), (5500, 800),
                              (2500, 900), (-3000, 0), (-8000, -6000), (-14000, -12000)]), water, green, built, asen)
    landsbygd = minus(
        ellipse(-19000, 8000, 7500, 4200, wobble=0.18).combine(ellipse(19500, 5500, 6500, 3600, wobble=0.15))
        .combine(ellipse(-9500, -18000, 5000, 6500, wobble=0.2)).combine(ellipse(-28000, 6000, 4000, 2600,
                                                                                     wobble=0.2)),
        water, green, built, asen, jordbruk, stormyren, vindkraft)
    landsbygd = landsbygd.intersection(kommun)
    skogsbruk = minus(kommun, water, green, built, asen, jordbruk, landsbygd, stormyren, vindkraft)

    # -- planen ---------------------------------------------------------------------------------------------------
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work = Path(folder) / "plan.gpkg"
        plan = geopackage.NewPlan("9999", "Exempelstad", TITLE, PABORJAT,
                                  plan_area=({"type": "Polygon", "coordinates": [
                                      [[X0 + x, Y0 + y] for x, y in KOMMUN + KOMMUN[:1]]]},))
        geopackage.create_geopackage(work, plan)
        project = QgsProject.instance()
        load_plan(work, project)
        group = active_plan_group(project)
        info = content.read_plan_info(group)
        info.planhandelse, info.planhandelse_datum = "Antagen", ANTAGEN
        info.beslut = content.Decision(DIARIENUMMER, fattat=ANTAGEN, laga_kraft=LAGA_KRAFT)
        content.write_plan_info(group, info, update_content=True)
        underlag.save_underlag(group, [
            underlag.Underlag("Planeringsstrategi", "Planeringsstrategi för Exempelstads kommun",
                              datum=datetime.date(2025, 3, 24)),
            underlag.Underlag("Planeringsunderlag", "Översvämningskartering för ån och Storfjärden",
                              datum=datetime.date(2026, 5, 4)),
            underlag.Underlag("Miljökonsekvensbeskrivning", "Hållbarhetsbedömning av översiktsplanen",
                              datum=datetime.date(2028, 2, 1)),
            underlag.Underlag("Länsstyrelsens granskningsyttrande", "Länsstyrelsens granskningsyttrande",
                              datum=datetime.date(2028, 3, 20))])
        start = content.new_content_values(group)
        touched = []

        def add(table, geometry, value, name="", precisering="", complement=None, **extra):
            layer = layer_in_group(group, table)
            if not layer.isEditable():
                layer.startEditing()
                touched.append(layer)
            values = dict(start, namn=name or None, precisering=precisering or None, **extra)
            if table.startswith("innehall_op_markochvattenanvandning") and name in STATUS_OF:
                values[model.STATUS_FIELD] = STATUS_OF[name]
            if table.startswith("innehall_op_utvecklingsinriktning"):
                values.update(innehallstyp_varde="Utvecklingsinriktning", kompletterandeInnehallstyp=value)
            else:
                values["innehallstyp_varde"] = value
                if complement:
                    values["kompletterandeInnehallstyp"] = complement
            fields = layer.fields()
            attributes = {fields.indexOf(k): v for k, v in values.items() if fields.indexOf(k) >= 0}
            feature = QgsVectorLayerUtils.createFeature(layer, geometry, attributes)
            assert layer.addFeature(feature), (table, name)

        # Område: orterna
        for name, geometry in (("Exempelstad", stad.convexHull().buffer(300, 8)), ("Bergsjö", bergsjo.combine(
                bergsjo_strand).combine(skolbacken).convexHull().buffer(200, 8)),
                ("Tallnäs", tallnas.combine(tallnas_udde).convexHull().buffer(200, 8)),
                ("Mossberga", mossberga.buffer(200, 8))):
            add("innehall_op_omrade", geometry, "Område", name)

        # Mark- och vattenanvändning
        mva = "innehall_op_markochvattenanvandning_polygon"
        add(mva, exempelsjon, "Vatten", "Exempelsjön")
        add(mva, river_line.buffer(30, 8), "Vatten", "Ån")
        add(mva, storfjarden, "Vatten", "Storfjärden", "Storfjärden med hamnviken. Sjöfart till hamnen.")
        add(mva, bergsjon, "Vatten", "Bergsjön")
        add(mva, tjarn, "Vatten", "Svarttjärn")
        add(mva, green, "Grönområde", "Ågrönstråket", "Sammanhängande grönstråk längs ån från Exempelsjön till "
            "hamnen. Plats för vattnet vid höga flöden.", "Park")
        add(mva, asen, "Friluftsliv och rekreation", "Åsen", "Tätortsnära friluftsområde med motionsspår och "
            "skidspår.", "Idrotts- och sportanläggning")
        add(mva, norrby, "Bostadsbebyggelse", "Norrby", "Förtätning och ny stadsdel, omkring 1 200 bostäder.")
        add(mva, vastra_asen, "Bostadsbebyggelse", "Västra Åsen", "Ny stadsdel i etapper efter 2035, omkring "
            "700 bostäder.")
        add(mva, bostader_exempelstad, "Bostadsbebyggelse", "Exempelstads bostadsområden", "Befintliga "
            "bostadsområden; kompletteringar prövas i detaljplan.")
        add(mva, verksamheter, "Verksamheter", "Norrby verksamhetsområde", "Logistik, lager och lättare industri.",
            "Företagsområde")
        add(mva, stationsomradet, "Funktionsblandad bebyggelse", "Stationsområdet", "Resecentrum, kontor och "
            "omkring 500 bostäder.", "Resecentrum")
        add(mva, centrum, "Funktionsblandad bebyggelse", "Centrum", "Handel, service, kultur och omkring 800 "
            "bostäder.", "Handel")
        add(mva, hamnen, "Funktionsblandad bebyggelse", "Hamnen", "Omvandling när vägen till hamnen är byggd; "
            "600 bostäder.", "Hamn")
        add(mva, reningsverket, "Teknisk infrastruktur", "Exempelstads reningsverk", "", "Avloppshantering")
        add(mva, bergsjo, "Funktionsblandad bebyggelse", "Bergsjö", "Bergsjö tätort med skola, handel och "
            "station.")
        add(mva, bergsjo_strand, "Bostadsbebyggelse", "Bergsjö strand", "Omkring 120 bostäder nära Bergsjön.")
        add(mva, skolbacken, "Bostadsbebyggelse", "Skolbacken", "Omkring 80 bostäder och en ny förskola.", "Skola")
        add(mva, tallnas, "Bostadsbebyggelse", "Tallnäs", "Tallnäs med fritidshus som blir permanentbostäder.")
        add(mva, tallnas_udde, "Bostadsbebyggelse", "Tallnäs udde", "Omkring 60 bostäder och en småbåtshamn.",
            "Småbåtshamn")
        add(mva, mossberga, "Landsbygd", "Mossberga", "Kyrkbyn i jordbruksbygden.")
        add(mva, jordbruk, "Jordbruk", "Jordbruksbygden", "Brukningsvärd jordbruksmark söder om Exempelstad och "
            "kring Mossberga.")
        add(mva, landsbygd, "Landsbygd", "Landsbygden", "Landsbygd där ny bebyggelse kan prövas nära väg och "
            "kollektivtrafik.")
        add(mva, stormyren, "Natur- och kulturlandskap", "Stormyren", "Natura 2000-område och riksintresse för "
            "naturvård.", "Naturmiljö")
        add(mva, vindkraft, "Energiproduktion", "Höglandet", "Lämpligt område för vindkraft.", "Vindkraft")
        add(mva, skogsbruk, "Skogsbruk", "Skogslandet")

        mva_line = "innehall_op_markochvattenanvandning_line"
        add(mva_line, line(NORRBYLEDEN), "Vägtrafik", "Norrbyleden")
        add(mva_line, line(VAG_999_VAST), "Vägtrafik", "Väg 999 väster om staden")
        add(mva_line, line(VAG_999_OST), "Vägtrafik", "Väg 999 öster om staden")
        add(mva_line, line(VAG_888), "Vägtrafik", "Väg 888")
        add(mva_line, line(TALLNASVAGEN), "Vägtrafik", "Tallnäsvägen")
        add(mva_line, line(ASBANAN), "Järnväg", "Åsbanan")
        add(mva_line, line(STORFJARDSLEDEN), "Sjöfart", "Farleden till hamnen", complement="Farled")

        mva_point = "innehall_op_markochvattenanvandning_point"
        add(mva_point, point(5800, 4500), "Service", "Exempelstads resecentrum", complement="Resecentrum")
        add(mva_point, point(-20100, 8000), "Service", "Bergsjö station", complement="Resecentrum")
        add(mva_point, point(3200, 9000), "Friluftsliv och rekreation", "Sjöbadet", complement="Badplats")
        add(mva_point, point(-20900, 10000), "Friluftsliv och rekreation", "Bergsjöbadet", complement="Badplats")
        add(mva_point, point(-6200, -13400), "Service", "Mossberga skola", complement="Skola")

        # Utvecklingsinriktning
        ui = "innehall_op_utvecklingsinriktning_"
        for name, geometry, text in (
                ("Norrby", norrby, "Utvecklingsområde: förtätning och ny stadsdel."),
                ("Västra Åsen", vastra_asen, "Utvecklingsområde: ny stadsdel efter 2035."),
                ("Stationsområdet", stationsomradet, "Utvecklingsområde: resecentrum och blandad stad."),
                ("Hamnen", hamnen, "Utvecklingsområde: omvandling av hamnen."),
                ("Bergsjö strand", bergsjo_strand, "Utvecklingsområde i Bergsjö."),
                ("Tallnäs udde", tallnas_udde, "Utvecklingsområde i Tallnäs.")):
            add(ui + "polygon", geometry, "Bebyggelsestruktur", name, text, sambandsniva_varde="Lokal")
        add(ui + "point", point(5400, 3300), "Bebyggelsestruktur", "Exempelstad", "Regional kärna: centralorten.",
            sambandsniva_varde="Regional")
        add(ui + "point", point(-20000, 8400), "Bebyggelsestruktur", "Bergsjö", "Kommunal nod med station.",
            sambandsniva_varde="Kommunal")
        add(ui + "point", point(22500, 3600), "Bebyggelsestruktur", "Tallnäs", sambandsniva_varde="Lokal")
        add(ui + "point", point(-6100, -13700), "Bebyggelsestruktur", "Mossberga", sambandsniva_varde="Lokal")
        add(ui + "point", point(5600, 6300), "Bebyggelsestruktur", "Norrby centrum", "Lokal nod med handel, skola "
            "och bytespunkt.", sambandsniva_varde="Lokal")
        add(ui + "line", line(ASBANAN), "Kommunikation", "Åsbanan", "Halvtimmestrafik till regionens centrum.",
            sambandsniva_varde="Regional")
        add(ui + "line", line(VAG_999_VAST + NORRBYLEDEN[1:] + VAG_999_OST[1:]), "Kommunikation", "Väg 999",
            sambandsniva_varde="Regional")
        add(ui + "line", line(VAGEN_TILL_HAMNEN), "Kommunikation", "Vägen till hamnen",
            "Ny väg förbi centrum, före 2035.", sambandsniva_varde="Kommunal")
        add(ui + "line", line(CYKELSTRAKET), "Kommunikation", "Cykelstråket Bergsjö–Exempelstad",
            sambandsniva_varde="Kommunal")
        add(ui + "line", river_line, "Grön- och blåstruktur", "Ågrönstråket", sambandsniva_varde="Kommunal")
        add(ui + "line", line(GRONA_KILEN), "Grön- och blåstruktur", "Gröna kilen", "Från Åsen in till ån.",
            sambandsniva_varde="Lokal")
        add(ui + "line", line([(10500, 1500), (14000, 2600), (18000, 2400), (21500, 2900)]), "Grön- och blåstruktur", "Storfjärdsstigen", "Vandringsled längs Storfjärden.",
            sambandsniva_varde="Regional")

        # Riksintressen, kommunens ställningstagande
        ri = "innehall_op_riksintressenop_"
        skargarden = minus(ellipse(26000, -8000, 7000, 5000, wobble=0.1).intersection(storfjarden.buffer(800, 8))
                           .intersection(kommun))
        add(ri + "polygon", skargarden, "Naturvård", "Storfjärdens skärgård",
            "Kommunen delar bedömningen av riksintresset.")
        add(ri + "polygon", clean(storfjarden.buffer(600, 8).intersection(kommun)), "Friluftsliv", "Storfjärden",
            "Riksintresset tillgodoses; LIS och hamnen prövas så att det inte skadas påtagligt.")
        add(ri + "polygon", minus(ellipse(4900, 2000, 900, 700), water), "Kulturmiljövård",
            "Exempelstads bruksmiljö", "Riksintresset ska ges skydd i detaljplan.")
        add(ri + "polygon", stormyren, "Natura 2000, vilda djur och växter", "Stormyren")
        add(ri + "line", line(ASBANAN), "Anläggning för kommunikation, trafikslagen", "Åsbanan",
            "Kommunen vill ha dubbelspår mellan Bergsjö och Exempelstad.")
        add(ri + "line", line(VAG_999_VAST + NORRBYLEDEN[1:] + VAG_999_OST[1:]),
            "Anläggning för kommunikation, trafikslagen", "Väg 999")

        # Miljökvalitetsnormer
        mkn = "innehall_op_miljokvalitetsnormer_polygon"
        add(mkn, river_line.buffer(30, 8), "Vattenkvalitet", "Ån", "Måttlig ekologisk status; mål god status 2033.")
        add(mkn, exempelsjon, "Vattenkvalitet", "Exempelsjön", "God ekologisk status.")
        add(mkn, storfjarden, "Vattenkvalitet", "Storfjärden", "Måttlig ekologisk status (övergödning).")
        add(mkn, bergsjon, "Vattenkvalitet", "Bergsjön", "God ekologisk status.")
        add(mkn, clean(line(NORRBYLEDEN).buffer(150, 8)), "Utomhusluft", "Norrbyleden",
            "Normerna klaras; beräkningar vid ny bebyggelse nära leden.")

        # LIS
        lis = "innehall_op_lis_polygon"
        add(lis, minus(bergsjo_strand.buffer(250, 8), bergsjon), "Landsbygdsutveckling i strandnära läge",
            "Bergsjö strand", "Bostäder nära Bergsjön.")
        add(lis, minus(tallnas_udde.buffer(250, 8), water), "Landsbygdsutveckling i strandnära läge",
            "Tallnäs udde", "Bostäder, småbåtshamn och turism.")
        add(lis, minus(ellipse(15400, -10000, 1200, 800), water), "Landsbygdsutveckling i strandnära läge",
            "Ängsviken", "Turismanläggning och några bostäder.")

        # Särskilt värdefull kulturmiljö
        kultur = "innehall_op_sarskiltvardefullabyggnadsverkallmannaplatserochbebyggelseomraden_polygon"
        add(kultur, minus(ellipse(4900, 2000, 700, 520), water),
            "Särskilt värdefulla byggnadsverk, allmänna platser och bebyggelseområden", "Bruksgatan",
            "Brukets arbetarbostäder och herrgård från 1700- och 1800-talen.")
        add(kultur, mossberga.buffer(250, 8),
            "Särskilt värdefulla byggnadsverk, allmänna platser och bebyggelseområden", "Mossberga kyrkby",
            "Kyrkan, prästgården och bygatan.")
        add(kultur, minus(ellipse(-21200, 7700, 500, 350), bergsjon),
            "Särskilt värdefulla byggnadsverk, allmänna platser och bebyggelseområden", "Gruvbyn i Bergsjö",
            "Gruvlavar och arbetarbostäder från gruvtiden.")

        # Klimatrelaterade risker
        klimat = "innehall_op_klimatrelateradrisk_polygon"
        add(klimat, minus(line([(4250, 5900), (3950, 4600), (4300, 3200)]).buffer(140, 8), water),
            "Risk för översvämning", "Översvämning längs ån", "Område som översvämmas vid beräknat högsta flöde.")
        add(klimat, minus(storfjarden.buffer(120, 8).intersection(ellipse(10000, 0, 5000, 3000)), water),
            "Risk för översvämning", "Översvämning vid Storfjärden", "Stranden vid hamnen under nivån för "
            "beräknat högsta vattenstånd.")
        add(klimat, minus(line([(3700, 6400), (3500, 5400)]).buffer(160, 8), water), "Risk för skred",
            "Lerslänten vid Norra strand", "Lera i slänten mot ån. Geoteknisk utredning krävs.")
        add(klimat, minus(ellipse(-24800, 10300, 700, 300), bergsjon), "Risk för ras", "Bergsjöbranten",
            "Brant berg mot Bergsjön.")
        add(klimat, minus(tallnas.buffer(150, 8).intersection(storfjarden.buffer(150, 8)), water), "Risk för erosion",
            "Stranden vid Tallnäs", "Stranden eroderar när vattenståndet är högt.")

        # Övriga förhållanden av väsentlig betydelse
        ovriga = "innehall_op_ovrigaforhallandeavvasentligbetydelse_"
        add(ovriga + "polygon", minus(ellipse(7700, 1000, 500, 350), water),
            "Övriga förhållanden av väsentlig betydelse", "Gamla sågverket", "Förorenad mark; ska saneras före "
            "bostadsbyggande.")
        add(ovriga + "polygon", reningsverket.buffer(300, 8).difference(reningsverket),
            "Övriga förhållanden av väsentlig betydelse", "Skyddsavstånd kring reningsverket",
            "300 meter till bostäder.")
        add(ovriga + "line", line(VAG_999_VAST + NORRBYLEDEN[1:] + VAG_999_OST[1:]),
            "Övriga förhållanden av väsentlig betydelse", "Transportled för farligt gods", "Väg 999.")

        # Mellankommunala och regionala intressen
        mk = "innehall_op_mellankommunalaochregionalaintressen_"
        add(mk + "polygon", storfjarden, "Mellankommunala och regionala intressen", "Storfjärden",
            "Gemensamt vatten med grannkommunen i öster.", sambandsniva_varde="Regional")
        add(mk + "polygon", vindkraft, "Mellankommunala och regionala intressen", "Höglandet",
            "Vindkraft nära kommungränsen i norr.", sambandsniva_varde="Regional")
        add(mk + "line", line(ASBANAN), "Mellankommunala och regionala intressen", "Åsbanan",
            "Regional tågtrafik.", sambandsniva_varde="Regional")
        add(mk + "line", line(CYKELSTRAKET), "Mellankommunala och regionala intressen",
            "Cykelstråket Bergsjö–Exempelstad", "Del av den regionala cykelplanen.", sambandsniva_varde="Regional")

        # Bostadsförsörjning
        bf = "innehall_op_bostadsforsorjning_polygon"
        for name, geometry, text in (
                ("Norrby", norrby, "1 200 bostäder till 2045, varav 400 hyresrätter."),
                ("Västra Åsen", vastra_asen, "700 bostäder till 2045, varav 200 hyresrätter."),
                ("Stationsområdet", stationsomradet, "500 bostäder till 2045, varav 250 hyresrätter."),
                ("Centrum", centrum, "800 bostäder till 2045, varav 300 hyresrätter."),
                ("Hamnen", hamnen, "600 bostäder till 2045, varav 200 hyresrätter."),
                ("Bergsjö strand", bergsjo_strand, "120 bostäder till 2045."),
                ("Skolbacken", skolbacken, "80 bostäder till 2045, varav 40 hyresrätter."),
                ("Tallnäs udde", tallnas_udde, "60 bostäder till 2045.")):
            add(bf, geometry, "Bostadsförsörjning", name, text)

        # Länsstyrelsens invändning i granskningsyttrandet
        add("innehall_op_lansstyrelsensinvandning_polygon", hamnen, "Invändning hälsa och säkerhet", "Hamnen",
            "Översvämningsrisken i hamnen var inte tillräckligt utredd i granskningsförslaget.")

        for layer in touched:
            assert layer.commitChanges(), (layer.name(), layer.commitErrors())
        project.clear()
        if path.exists():
            path.unlink()
        path.parent.mkdir(parents=True, exist_ok=True)
        # VACUUM INTO ger en ren fil utan WAL-delar
        import sqlite3
        with sqlite3.connect(work) as db:
            db.execute("VACUUM INTO ?", (str(path),))
    return path


def main() -> None:
    from qgis.core import QgsApplication
    from qgis.gui import QgsGui

    app = QgsApplication([], False)
    app.initQgis()
    QgsGui.editorWidgetRegistry().initEditors()
    print(f"Skapade {build(OUT)}")
    app.exitQgis()


if __name__ == "__main__":
    main()
