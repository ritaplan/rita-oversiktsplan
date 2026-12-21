"""Webbkarta: exporten (planhandlingens text och bilder, planens objekt med symboler, avsnitt och
teckenförklaring), kontrollen av dokumentets bokmärken och förhandsvisningens webbserver.

Testdokumentet görs här: tre rubriker med bokmärkena ``op_a1b2c3d4e5f6``, ``op_0f9e8d7c6b5a`` (Rubrik 2) och
``op_112233445566``, en bild under den första och tre sidor (Words sidbrytningar)."""
import importlib.util
import json
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qgis_app import get_app  # noqa: E402

get_app()

from qgis.core import QgsFeature, QgsGeometry  # noqa: E402
from qgis.PyQt.QtCore import QDateTime, Qt  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QDialog  # noqa: E402

from rita_oversiktsplan.core import (documents, model, planhandling, styles, svg_symbols, symbol_settings,  # noqa: E402
                                     utseende, webbkarta)
from rita_oversiktsplan.core.preview_server import PreviewServer  # noqa: E402
from rita_oversiktsplan.core.project import layer_in_group  # noqa: E402
from rita_oversiktsplan.gui import webbkarta_dialog  # noqa: E402
from rita_oversiktsplan.gui.webbkarta_dialog import WebbkartaDialog  # noqa: E402
from test_tools import ToolCase  # noqa: E402

NORRBY, GRONSTRAK, VAG = "op_a1b2c3d4e5f6", "op_0f9e8d7c6b5a", "op_112233445566"
CHANGED = QDateTime.fromString("2026-12-05T14:03:07Z", Qt.DateFormat.ISODate)  # GeoPackage sparar i UTC
HOUSES = "aaaaaaaa-0000-0000-0000-000000000001"
GREEN = "aaaaaaaa-0000-0000-0000-000000000002"
ROAD = "aaaaaaaa-0000-0000-0000-000000000003"
# Eskilstuna, SWEREF 99 TM
AREA = "MULTIPOLYGON(((587000 6580000, 589000 6580000, 589000 6582000, 587000 6582000, 587000 6580000)))"
FAR = "MULTIPOLYGON(((600000 6600000, 601000 6600000, 601000 6601000, 600000 6601000, 600000 6600000)))"
LINE = "MULTILINESTRING((587500 6580500, 588500 6581500))"
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c63f8cf"
                    "c0f01f0005000201a5f2d1c10000000049454e44ae426082")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _heading(text, style):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r><w:t>{text}</w:t></w:r></w:p>'


def _text(text):
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


IMAGE = ('<w:p><w:r><w:drawing><wp:inline><wp:extent cx="1905000" cy="952500"/>'
         '<wp:docPr id="1" name="Bild 1" descr="Karta över Norrby"/><a:graphic><a:graphicData>'
         '<a:blip r:embed="rIdBild"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def write_document(path: Path) -> Path:
    """Ett litet Word-dokument utan bokmärken: tre rubriker, text med namnet Norrby och en bild."""
    body = (_heading("Bostäder i Norrby", "Rubrik1") + _text("Norrby växer med 300 bostäder.") + IMAGE
            + _heading("Grönstråket längs ån", "Rubrik2")
            # Word bröt sidan mitt i stycket, och en manuell sidbrytning före nästa rubrik (som Word också markerar)
            + '<w:p><w:r><w:t xml:space="preserve">Stråket hålls </w:t></w:r><w:r><w:lastRenderedPageBreak/>'
              '<w:t>samman.</w:t></w:r></w:p>'
            + '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
            + '<w:p><w:pPr><w:pStyle w:val="Rubrik1"/></w:pPr><w:r><w:lastRenderedPageBreak/>'
              '<w:t>Ny väg till hamnen</w:t></w:r></w:p>'
            + _text("Vägen avlastar centrum.")
            # A4 med 2,5 cm marginaler: textytan är 9072 twips = 5 760 720 EMU bred
            + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:left="1417" w:right="1417"/></w:sectPr>')
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{W_NS}" '
                f'xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}"><w:body>{body}</w:body></w:document>')
    styles_xml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="{W_NS}">'
                  '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/>'
                  '</w:rPr></w:rPrDefault></w:docDefaults>'
                  '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/>'
                  '<w:pPr><w:spacing w:after="160" w:line="276" w:lineRule="auto"/></w:pPr></w:style>'
                  '<w:style w:type="paragraph" w:styleId="Rubrik1"><w:name w:val="heading 1"/>'
                  '<w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/></w:pPr>'
                  '<w:rPr><w:rFonts w:asciiTheme="majorHAnsi" w:hAnsiTheme="majorHAnsi"/><w:color w:val="2F5496"/>'
                  '<w:sz w:val="32"/></w:rPr></w:style>'
                  '<w:style w:type="paragraph" w:styleId="Rubrik2"><w:name w:val="heading 2"/>'
                  '<w:pPr><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:sz w:val="26"/></w:rPr></w:style></w:styles>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships '
            'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdBild" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            'Target="media/bild.png"/></Relationships>')
    types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types '
             'xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
             '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'wordprocessingml.document.main+xml"/></Types>')
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", types)
        archive.writestr("word/document.xml", document)
        archive.writestr("word/styles.xml", styles_xml)
        archive.writestr("word/_rels/document.xml.rels", rels)
        archive.writestr("word/media/bild.png", PNG)
        archive.writestr("word/theme/theme1.xml", f'<a:theme xmlns:a="{A_NS}"><a:themeElements><a:fontScheme>'
                         '<a:majorFont><a:latin typeface="Cambria"/></a:majorFont>'
                         '<a:minorFont><a:latin typeface="Calibri"/></a:minorFont>'
                         '</a:fontScheme></a:themeElements></a:theme>')
    return path


def bookmarked_document(folder: Path) -> Path:
    """Testdokumentet med bokmärkena, som Skapa bokmärken i planhandling sparar det."""
    document = planhandling.read(write_document(folder / "planhandling.docx"), [])
    names = dict(zip([s.index for s in document.sections], [NORRBY, GRONSTRAK, VAG]))
    return planhandling.write(document, folder / "planhandling_bokmarken.docx", names)


class PageNumberTests(unittest.TestCase):
    """Sidnumren följer Word även när innehållsförteckningen (som inte visas) tar flera sidor."""

    def test_the_pages_of_a_hidden_table_of_contents_are_counted(self):
        from rita_oversiktsplan.core.planhandling_html import BREAK, HIDDEN, _number_pages
        text = f"<p>Försättsblad</p>{BREAK}{HIDDEN}{BREAK}<p>Förord</p>{BREAK}<p>Sammanfattning</p>"
        html = _number_pages(text, word_pages=6)  # Word: försättsblad, tre sidor förteckning, förord, sammanfattning
        self.assertIn('data-sida="1" data-nasta="5"', html)
        self.assertIn('data-sida="5" data-nasta="6"', html)
        self.assertIn('<div class="sidslut" data-sida="6"', html)
        self.assertNotIn(HIDDEN, html)

    def test_without_words_page_count_the_pages_are_counted_as_shown(self):
        from rita_oversiktsplan.core.planhandling_html import BREAK, HIDDEN, _number_pages
        html = _number_pages(f"<p>a</p>{BREAK}{HIDDEN}<p>b</p>", word_pages=0)
        self.assertIn('data-sida="1" data-nasta="2"', html)
        self.assertIn('<div class="sidslut" data-sida="2"', html)

    def test_words_page_count_is_only_trusted_with_words_own_page_breaks(self):
        from rita_oversiktsplan.core.planhandling_html import _word_pages
        app = b"<Properties><Pages>42</Pages></Properties>"
        word = {"word/document.xml": b"<w:lastRenderedPageBreak/>", "docProps/app.xml": app}
        other = {"word/document.xml": b"<w:p/>", "docProps/app.xml": app}  # till exempel sparad i LibreOffice
        self.assertEqual(_word_pages(word), 42)
        self.assertEqual(_word_pages(other), 0)


class DocumentTests(unittest.TestCase):
    def test_an_image_in_a_column_gets_the_same_share_of_the_column_as_in_word(self):
        from rita_oversiktsplan.core.planhandling_html import content
        # avsnittet med bilden har två spalter: (9072 − 708) / 2 = 4182 twips; bilden 1905000 EMU = 3000 twips
        columns = ('<w:p><w:pPr><w:sectPr><w:type w:val="continuous"/><w:pgSz w:w="11906" w:h="16838"/>'
                   '<w:pgMar w:left="1417" w:right="1417"/><w:cols w:num="2" w:space="708"/></w:sectPr></w:pPr></w:p>')
        with tempfile.TemporaryDirectory() as folder:
            path = write_document(Path(folder) / "a.docx")
            with zipfile.ZipFile(path) as archive:
                parts = {name: archive.read(name) for name in archive.namelist()}
            parts["word/document.xml"] = parts["word/document.xml"].replace(
                IMAGE.encode("utf-8"), (IMAGE + columns).encode("utf-8"))
            with zipfile.ZipFile(path, "w") as archive:
                for name, data in parts.items():
                    archive.writestr(name, data)
            _, text, _ = content(path, media={})
        self.assertIn('style="width: 71.7%"', text)  # utan spalter: 33.1 % av hela textytan

    def test_extreme_formatting_is_kept_readable_on_a_screen(self):
        from rita_oversiktsplan.core.planhandling_html import formatting
        with tempfile.TemporaryDirectory() as folder:
            path = write_document(Path(folder) / "a.docx")
            with zipfile.ZipFile(path) as archive:
                parts = {name: archive.read(name) for name in archive.namelist()}
            parts["word/styles.xml"] = (parts["word/styles.xml"].decode("utf-8")
                                        .replace('w:line="276" w:lineRule="auto"', 'w:line="200" w:lineRule="exact"')
                                        .replace('<w:sz w:val="32"/>', '<w:sz w:val="200"/>').encode("utf-8"))
            with zipfile.ZipFile(path, "w") as archive:
                for name, data in parts.items():
                    archive.writestr(name, data)
            found = formatting(path)
        self.assertEqual(found["radavstand"], 1.25)  # 10 pt exakt för 11 pt text vore för tätt
        self.assertEqual(found["rubriker"]["1"]["storlek"], 3.5)

    def test_the_bookmarks_are_read_from_the_headings_in_order(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(webbkarta.document_bookmarks(bookmarked_document(Path(folder))), [NORRBY, GRONSTRAK, VAG])

    def test_the_summary_says_what_to_do_when_the_bookmarks_are_missing(self):
        check = webbkarta.DocumentCheck([], [NORRBY])
        self.assertFalse(check.ok)
        self.assertIn("Skapa bokmärken i planhandling", check.summary())
        self.assertIn("går inte att läsa", webbkarta.DocumentCheck([], [], error="trasig").summary())


class PageTests(unittest.TestCase):
    """Webbkartans sida: det som textkarta.js letar upp finns i index.html."""

    WEB = ROOT / "rita_oversiktsplan" / "webbkarta"

    def test_every_element_the_script_looks_for_is_on_the_page(self):
        import re
        page = (self.WEB / "index.html").read_text(encoding="utf-8")
        script = (self.WEB / "textkarta.js").read_text(encoding="utf-8")
        ids = set(re.findall(r'getElementById\("([^"]+)"\)', script))
        self.assertIn("lagerpanel", ids)
        for name in sorted(ids - {"planen-andrad"}):  # upplysningen skapas av skriptet
            self.assertIn(f'id="{name}"', page, name)

    def test_the_layer_button_opens_the_layer_panel_and_the_old_legend_is_gone(self):
        page = (self.WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="lager-knapp" aria-expanded="false" aria-controls="lagerpanel"', page)
        self.assertIn('id="aterstall-lager"', page)
        self.assertNotIn("teckenlista", page)
        # panelen står mellan texten och kartan
        self.assertLess(page.index('id="delare"'), page.index('id="lagerpanel"'))
        self.assertLess(page.index('id="lagerpanel"'), page.index('id="kartdel"'))

    def test_the_logo_and_colours_are_variables_the_script_can_change(self):
        page = (self.WEB / "index.html").read_text(encoding="utf-8")
        script = (self.WEB / "textkarta.js").read_text(encoding="utf-8")
        style = (self.WEB / "textkarta.css").read_text(encoding="utf-8")
        self.assertLess(page.index('id="logotyp"'), page.index('id="titel"'))  # logotypen till vänster om rubriken
        self.assertIn("applyAppearance(data.utseende)", script)
        for name in ("--gummiband", "--accent-ljus", "--accent-mork", "--fokus", "--topp-bakgrund", "--topp-text",
                     "--topp-hojd", "--topp-typsnitt", "--topp-rubrikstorlek",
                     "--logostorlek"):
            self.assertIn(f'setProperty("{name}"', script)
        # inga fasta toner av Gummiband utanför variablerna överst
        rules = style.split("}", 1)[1]
        for fixed in ("#e2553a", "#fbe9e5", "#a8341f", "226, 85, 58"):
            self.assertNotIn(fixed, rules.lower(), fixed)

    def test_the_divider_itself_folds_away_the_text_or_the_map(self):
        page = (self.WEB / "index.html").read_text(encoding="utf-8")
        script = (self.WEB / "textkarta.js").read_text(encoding="utf-8")
        style = (self.WEB / "textkarta.css").read_text(encoding="utf-8")
        self.assertNotIn("fallknappar", page)  # inga egna knappar: strecket gör det
        self.assertIn("downAt", script)  # ett klick på strecket fäller ut
        for name in ("text-infalld", "karta-infalld"):
            self.assertIn(name, script)
            self.assertIn(f".sida.{name}", style)
        # valet minns, och en infälld karta zoomar till avsnittet när den fälls ut
        self.assertIn('remember("infalld"', script)
        self.assertIn("textMap.refit()", script)


class PreviewTests(unittest.TestCase):
    def test_the_folder_is_served_on_this_computer_only_with_module_types(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "index.html").write_text("<p>hej</p>", encoding="utf-8")
            (Path(folder) / "a.mjs").write_text("export {}", encoding="utf-8")
            (Path(folder) / "vendor").mkdir()
            (Path(folder) / "vendor" / "b.js").write_text("", encoding="utf-8")
            server = PreviewServer()
            url = server.start(folder)
            try:
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                with urllib.request.urlopen(url) as answer:
                    self.assertEqual(answer.read(), b"<p>hej</p>")
                with urllib.request.urlopen(url.replace("index.html", "a.mjs")) as answer:
                    self.assertTrue(answer.headers["Content-Type"].startswith("text/javascript"))
                with self.assertRaises(urllib.error.HTTPError):  # ingen mapplistning
                    urllib.request.urlopen(url.replace("index.html", "vendor/"))
            finally:
                server.stop()
            self.assertFalse(server.running)

    def test_only_the_maps_own_files_are_served_from_a_chosen_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name in ("index.html", "plan.json", "logotyp.png", "hemligt.docx", "Avtal.pdf"):
                (folder / name).write_bytes(b"x")
            (folder / "bilder").mkdir()
            (folder / "bilder" / "bild1.png").write_bytes(PNG)
            (folder / "bilder" / "annat.png").write_bytes(PNG)
            server = PreviewServer()
            url = server.start(folder, webbkarta.served)
            try:
                for name in ("index.html", "plan.json", "logotyp.png", "bilder/bild1.png"):
                    with urllib.request.urlopen(url.replace("index.html", name)) as answer:
                        self.assertEqual(answer.status, 200, name)
                for name in ("hemligt.docx", "Avtal.pdf", "bilder/annat.png", "bilder/../hemligt.docx",
                             "%68emligt.docx"):
                    with self.assertRaises(urllib.error.HTTPError, msg=name):
                        urllib.request.urlopen(url.replace("index.html", name))
            finally:
                server.stop()

    def test_a_request_for_another_host_name_is_refused(self):
        """DNS-rebinding: en webbsida som låter sitt namn peka på 127.0.0.1 skickar sitt eget namn som Host."""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "index.html").write_text("<p>hej</p>", encoding="utf-8")
            server = PreviewServer()
            url = server.start(folder, webbkarta.served)
            try:
                with urllib.request.urlopen(url.replace("127.0.0.1", "localhost")) as answer:
                    self.assertEqual(answer.status, 200)
                request = urllib.request.Request(url, headers={"Host": "angripare.example:" + url.split(":")[2][:-11]})
                with self.assertRaises(urllib.error.HTTPError):
                    urllib.request.urlopen(request)
            finally:
                server.stop()

    def test_the_hajk_map_name_cannot_end_with_a_line_break(self):
        from rita_oversiktsplan.core import hajk
        hajk.check_map_name("oversiktsplan_2026")
        for name in ("oversiktsplan\n", "../karta", "a b", ""):
            with self.assertRaises(ValueError, msg=repr(name)):
                hajk.check_map_name(name)

    def test_served_names(self):
        self.assertTrue(all(webbkarta.served(name) for name in webbkarta.VIEWER_FILES))
        self.assertTrue(webbkarta.served("rubriktypsnitt.woff2"))
        self.assertFalse(webbkarta.served("logotyp.exe"))
        self.assertFalse(webbkarta.served("vendor/annat.js"))
        self.assertFalse(webbkarta.served(""))



class AppearanceExportTests(unittest.TestCase):
    """utseende.write: logotypen kopieras, en gammal tas bort, och bara det som skiljer sig från förvalet följer med."""

    def test_only_what_differs_from_the_default_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            logo = folder / "Vapen.JPEG"
            logo.write_bytes(b"\xff\xd8bild")
            web = folder / "webb"
            web.mkdir()
            (web / "logotyp.png").write_bytes(b"gammal")
            (web / "logotyp.txt").write_bytes(b"inte en bild: rors inte")
            look = utseende.write(utseende.Appearance("  Min   plan ", str(logo), utseende.BAR, "#1A7F5A"), web)
            self.assertEqual(look, {"rubrik": "Min plan", "logotyp": "logotyp.jpg", "accent": "#1a7f5a"})
            self.assertFalse((web / "logotyp.png").exists())
            self.assertTrue((web / "logotyp.txt").exists())
            self.assertEqual((web / "logotyp.jpg").read_bytes(), b"\xff\xd8bild")
            self.assertEqual(utseende.write(utseende.Appearance(), web), {})  # utan logotyp tas den gamla bort
            self.assertFalse((web / "logotyp.jpg").exists())
            self.assertEqual(utseende.write(None, web), {})

    def test_a_bad_logo_or_colour_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            self.assertIn("finns inte", utseende.logo_problem(str(folder / "borta.png")))
            (folder / "vapen.bmp").write_bytes(b"BM")
            self.assertIn("PNG, JPEG, SVG", utseende.logo_problem(str(folder / "vapen.bmp")))
            big = folder / "stor.png"
            big.write_bytes(b"0" * (utseende.LOGO_MAX_BYTES + 1))
            self.assertIn("2 MB", utseende.logo_problem(str(big)))
            self.assertIsNone(utseende.logo_problem(""))
            with self.assertRaises(ValueError):
                utseende.write(utseende.Appearance(logo=str(big)), folder)
            with self.assertRaises(ValueError):
                utseende.color("röd", utseende.ACCENT)
            self.assertEqual(utseende.color("#E2553A", utseende.ACCENT), "")  # förvalet = inget val
            with self.assertRaises(ValueError):
                utseende.write(utseende.Appearance(height=500), folder)
            with self.assertRaises(ValueError):
                utseende.write(utseende.Appearance(title_size=200), folder)
            with self.assertRaises(ValueError):
                utseende.write(utseende.Appearance(logo_size=5), folder)
            self.assertEqual(utseende.write(utseende.Appearance(height=utseende.HEIGHT), folder), {})

    def test_the_title_font_is_a_name_or_a_file_that_follows_the_map(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            web = folder / "webb"
            web.mkdir()
            font = folder / "Kommunsans-Bold.WOFF2"
            font.write_bytes(b"wOF2")
            look = utseende.write(utseende.Appearance(font="Kommun Sans", font_file=str(font)), web)
            self.assertEqual(look, {"typsnitt": {"namn": "Kommun Sans", "fil": "rubriktypsnitt.woff2"}})
            self.assertEqual((web / "rubriktypsnitt.woff2").read_bytes(), b"wOF2")
            look = utseende.write(utseende.Appearance(font="Georgia"), web)  # bara ett namn: filen tas bort
            self.assertEqual(look, {"typsnitt": {"namn": "Georgia"}})
            self.assertFalse((web / "rubriktypsnitt.woff2").exists())
            self.assertIsNone(utseende.font_problem("Åbo Sans 2", ""))
            self.assertIn("bara ha bokstäver", utseende.font_problem('Arial"; } body { x', ""))
            self.assertIn("WOFF2", utseende.font_problem("", str(folder / "typsnitt.zip")))
            with self.assertRaises(ValueError):
                utseende.write(utseende.Appearance(font_file=str(folder / "borta.ttf")), web)

    def test_a_title_colour_that_is_hard_to_read_gets_a_warning(self):
        self.assertIsNone(utseende.text_problem("", "#f6d55c"))  # automatisk
        self.assertIsNone(utseende.text_problem("#ffffff", ""))  # vitt på Tusch
        self.assertIn("4,5:1", utseende.text_problem("#ffffff", "#f6d55c"))
        self.assertAlmostEqual(utseende.contrast("#ffffff", "#000000"), 21.0)


class ExportTests(ToolCase):
    def add(self, table, wkt, identity, value, name=""):
        layer = layer_in_group(self.group, table)
        layer.startEditing()
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromWkt(wkt))
        feature["objektidentitet"] = identity
        feature[styles.field_for(table.split("_")[2])] = value
        feature["namn"] = name
        feature["versiongiltigfran"] = CHANGED  # som när objektet ritas i pluginet
        layer.addFeature(feature)
        self.assertTrue(layer.commitChanges(), layer.commitErrors())

    def setUp(self):
        super().setUp()
        self.add("innehall_op_markochvattenanvandning_polygon", AREA, HOUSES, "Bostadsbebyggelse", "Norrby")
        self.add("innehall_op_markochvattenanvandning_polygon", FAR, GREEN, "Grönområde", "Ån")
        self.add("innehall_op_utvecklingsinriktning_line", LINE, ROAD, "Kommunikation")
        self.docx = bookmarked_document(Path(self.tmp.name))
        documents.save(self.group, self.docx, [
            documents.SectionLinks(NORRBY, "Bostäder i Norrby", "Ställningstagande", {HOUSES}),
            documents.SectionLinks(GRONSTRAK, "Grönstråket längs ån", "Ställningstagande", {GREEN}),
            documents.SectionLinks(VAG, "Ny väg till hamnen", "Beskrivning", {ROAD, documents.plan_identity(self.group)}),
        ])

    def test_the_document_is_checked_against_the_plans_links(self):
        check = webbkarta.check_document(self.group, self.docx)
        self.assertTrue(check.ok)
        self.assertEqual(check.missing, [])
        self.assertIn("3 avsnitt med bokmärken", check.summary())
        other = write_document(Path(self.tmp.name) / "utan_bokmarken.docx")
        check = webbkarta.check_document(self.group, other)
        self.assertFalse(check.ok)  # ett dokument utan bokmärken (kopplingarna gäller ett annat dokument)
        self.assertEqual(check.bookmarks, [])

    def test_the_export_has_the_viewer_the_text_the_images_and_the_plan(self):
        folder = Path(self.tmp.name) / "webbkarta"
        folder.mkdir()
        (folder / "planhandling.pdf").write_bytes(b"%PDF")  # från en tidigare version: tas bort
        (folder / "bilder").mkdir()
        (folder / "bilder" / "bild7.png").write_bytes(b"gammal")
        (folder / "bilder" / "egen.png").write_bytes(b"egen")  # inte pluginets: rörs inte
        index = webbkarta.export(self.group, self.docx, folder)
        self.assertEqual(index, folder / "index.html")
        for name in webbkarta.VIEWER_FILES:
            self.assertTrue((folder / name).is_file(), name)
        self.assertFalse((folder / "planhandling.pdf").exists())
        self.assertFalse((folder / "bilder" / "bild7.png").exists())
        self.assertTrue((folder / "bilder" / "egen.png").exists())
        self.assertEqual((folder / "bilder" / "bild1.png").read_bytes(), PNG)
        # plan.js: samma data och text som ett skript, så att sidan går att öppna direkt från disken
        script = (folder / "plan.js").read_text(encoding="utf-8")
        self.assertTrue(script.startswith("window.RITA_DATA = "))
        embedded = json.loads(script[len("window.RITA_DATA = "):].rstrip().rstrip(";"))
        self.assertEqual(embedded["plan"], json.loads((folder / "plan.json").read_text(encoding="utf-8")))
        self.assertEqual(embedded["text"], (folder / "planhandling.html").read_text(encoding="utf-8"))
        page = index.read_text(encoding="utf-8")
        self.assertNotIn('type="module"', page)  # moduler körs inte från disken
        self.assertLess(page.index('src="plan.js"'), page.index('src="textkarta.js"'))
        text = (folder / "planhandling.html").read_text(encoding="utf-8")
        for bookmark in (NORRBY, GRONSTRAK, VAG):
            self.assertIn(f'<section id="{bookmark}"', text)
        self.assertIn('data-avsnittstyp="Ställningstagande"', text)
        # bilden är 5 cm bred i Word, en tredjedel av textytan: lika stor andel av textens bredd på webben
        self.assertIn('<img src="bilder/bild1.png" alt="Karta över Norrby" width="200" height="100" '
                      'style="width: 33.1%"', text)
        self.assertIn("Norrby växer med 300 bostäder.", text)
        # samma sidindelning som i Word: stycket delas där sidan bröts, och två brytningar på samma ställe blir en
        self.assertIn('<p>Stråket hålls</p><div class="sidbrytning" data-sida="1" data-nasta="2" aria-hidden="true"></div>'
                      '<p>samman.</p>',
                      text)
        self.assertEqual(text.count('class="sidbrytning"'), 2)
        self.assertLess(text.index('data-sida="2"'), text.index(f'<section id="{VAG}"'))
        self.assertIn('<div class="sidslut" data-sida="3"', text)
        data = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(data["titel"], "ÖP 2040")
        self.assertEqual(data["text"], "planhandling.html")
        self.assertNotIn("pdf", data)
        self.assertEqual(data["typsnitt"], {"text": "Calibri", "rubrik": "Cambria"})  # rubriken: temats typsnitt
        # formateringen som förhållanden till brödtexten (11 pt): 1,15 radavstånd, 8 pt efter stycke, rubriker 16/13 pt
        self.assertEqual(data["formatering"], {"radavstand": 1.38, "styckeavstand": 0.727, "rubriker": {
            "1": {"storlek": 1.455, "farg": "#2f5496"}, "2": {"storlek": 1.182}}})
        self.assertEqual([s["bokmarke"] for s in data["avsnitt"]], [NORRBY, GRONSTRAK, VAG])  # dokumentets ordning
        self.assertEqual([s["niva"] for s in data["avsnitt"]], [1, 2, 1])
        self.assertEqual(data["avsnitt"][0]["rubrik"], "Bostäder i Norrby")
        road = data["avsnitt"][2]
        self.assertEqual(road["objekt"], [ROAD])  # hela planen räknas inte som ett objekt i kartan
        self.assertTrue(road["helaPlanen"])
        features = {f["properties"]["id"]: f for f in data["objekt"]["features"]}
        self.assertEqual(set(features), {HOUSES, GREEN, ROAD})
        house = features[HOUSES]
        self.assertEqual(house["geometry"]["type"], "MultiPolygon")
        x, y = house["geometry"]["coordinates"][0][0][0]
        self.assertTrue(1_000_000 < x < 2_000_000 and 7_000_000 < y < 9_000_000, (x, y))  # EPSG:3857
        self.assertEqual(house["properties"]["varde"], "Bostadsbebyggelse")
        fill = next(p for p in house["properties"]["symbol"] if p["typ"] == "yta")
        self.assertEqual(fill["farg"][:3], list(styles.style_for("markochvattenanvandning", "Bostadsbebyggelse").color))
        parts = [p["typ"] for p in features[ROAD]["properties"]["symbol"]]
        self.assertIn("linje", parts)
        self.assertIn("pil", parts)  # utvecklingsinriktningens pil i linjens slut
        self.assertEqual(parts.count("linje"), 1, "bara kommunkartans band, inte det inzoomade")
        legend = {(e["gruppnamn"], e["varde"]) for e in data["teckenforklaring"]}
        self.assertIn(("Mark- och vattenanvändning", "Bostadsbebyggelse"), legend)
        self.assertEqual(len(data["utbredning"]), 4)

    def test_the_usage_status_is_explained_once_and_the_legend_keeps_the_plain_colour(self):
        data = webbkarta.plan_data(self.group, self.docx)
        self.assertNotIn("anvandningsstatus", data)  # planen har ingen status: ingen förklaring
        layer = layer_in_group(self.group, "innehall_op_markochvattenanvandning_polygon")
        layer.startEditing()
        for feature in layer.getFeatures():
            if feature["objektidentitet"] == HOUSES:
                layer.changeAttributeValue(feature.id(), layer.fields().indexOf(model.STATUS_FIELD), "Ny")  # skrivet i attributtabellen
            else:
                layer.changeAttributeValue(feature.id(), layer.fields().indexOf("utbyggnadsordning"), "Etapp 1")
        self.assertTrue(layer.commitChanges(), layer.commitErrors())
        data = webbkarta.plan_data(self.group, self.docx)
        self.assertEqual([e["status"] for e in data["anvandningsstatus"]], ["ny"])  # etapp utan status = ny
        explained = data["anvandningsstatus"][0]
        self.assertEqual(explained["geometri"], "yta")
        fill = next(p for p in explained["symbol"] if p["typ"] == "yta")
        self.assertEqual(len({*fill["farg"][:3]}), 1)  # neutral grå
        features = {f["properties"]["id"]: f["properties"] for f in data["objekt"]["features"]}
        self.assertEqual((features[HOUSES]["status"], features[GREEN]["status"]), ("ny", "ny"))
        house = next(e for e in data["teckenforklaring"] if e["varde"] == "Bostadsbebyggelse")
        fill = next(p for p in house["symbol"] if p["typ"] == "yta")
        self.assertEqual(fill["farg"][:3], list(styles.style_for("markochvattenanvandning", "Bostadsbebyggelse").color))
        self.assertNotIn("linje", [p["typ"] for p in house["symbol"]])  # ingen kant (som ny hade)

    def test_a_linked_section_missing_in_the_document_comes_last(self):
        documents.save(self.group, self.docx, [
            documents.SectionLinks(VAG, "Ny väg till hamnen", "Beskrivning", {ROAD}),
            documents.SectionLinks("op_ffffffffffff", "Borttagen rubrik", "Beskrivning", {GREEN}),
        ])
        sections = webbkarta.plan_data(self.group, self.docx, planhandling_toc(self.docx))["avsnitt"]
        self.assertEqual([s["bokmarke"] for s in sections], [NORRBY, GRONSTRAK, VAG, "op_ffffffffffff"])
        self.assertEqual(sections[-1]["rubrik"], "Borttagen rubrik")
        self.assertEqual(sections[0]["objekt"], [])

    def test_the_plans_own_symbols_follow_to_the_web(self):
        icon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><circle cx="5" cy="5" r="4"/></svg>'
        overrides = styles.Overrides({"markochvattenanvandning": {"fill_alpha": 100}},
                                     {"markochvattenanvandning": {"Bostadsbebyggelse": (10, 20, 30)}})
        symbol_settings.write(self.group, overrides)
        symbol_settings.refresh(self.group)
        data = webbkarta.plan_data(self.group, self.docx)
        house = next(f for f in data["objekt"]["features"] if f["properties"]["id"] == HOUSES)
        fill = next(p for p in house["properties"]["symbol"] if p["typ"] == "yta")
        self.assertEqual(fill["farg"], [10, 20, 30, round(100 / 255, 3)])
        self.assertEqual(svg_symbols.file_name(icon)[:5], "rita_")

    def test_the_preview_button_shows_the_map_in_the_browser_and_keeps_the_dialog_open(self):
        def preview(dialog):
            self.assertIn("3 avsnitt med bokmärken", dialog.status.text())
            dialog.preview_button.click()
            self.assertEqual(dialog.preview_result.text(), "Webbkartan visas i webbläsaren.")
            return QDialog.DialogCode.Rejected
        with mock.patch.object(WebbkartaDialog, "exec", new=preview), \
                mock.patch("rita_oversiktsplan.plugin.QDesktopServices.openUrl") as opened, \
                mock.patch("rita_oversiktsplan.plugin.QgsSettings", FakeSettings), \
                mock.patch.object(type(self.plugin), "_warn") as warned:
            self.assertIsNone(self.plugin.open_webbkarta())
        self.addCleanup(self.plugin.preview.stop)
        warned.assert_not_called()
        url = opened.call_args.args[0].toString()
        with urllib.request.urlopen(url.replace("index.html", "plan.json")) as answer:
            self.assertEqual(json.loads(answer.read())["titel"], "ÖP 2040")
        with urllib.request.urlopen(url.replace("index.html", "planhandling.html")) as answer:
            self.assertIn(NORRBY, answer.read().decode("utf-8"))

    def _export(self, package, folder, choose=None):
        def accept(dialog):
            if choose is not None:
                choose(dialog)
            dialog.radios[package].setChecked(True)
            dialog.folder.setText(str(folder))
            if package == webbkarta_dialog.ORIGO:
                dialog.wms.setText("/geoserver/op/wms")
                dialog.workspace.setText("op")
            if package == webbkarta_dialog.HAJK:
                dialog.hajk.setText("/karta/hajk")
                dialog.hajk_map.setText("op2040")
                dialog.hajk_workspace.setText("op")
            self.assertTrue(dialog.buttons.button(dialog.buttons.StandardButton.Ok).isEnabled())
            return QDialog.DialogCode.Accepted
        with mock.patch.object(WebbkartaDialog, "exec", new=accept), \
                mock.patch("rita_oversiktsplan.plugin.QDesktopServices.openUrl") as opened, \
                mock.patch("rita_oversiktsplan.plugin.QgsSettings", FakeSettings), \
                mock.patch.object(type(self.plugin), "_info") as told, \
                mock.patch.object(type(self.plugin), "_warn") as warned:
            index = self.plugin.open_webbkarta()
        warned.assert_not_called()
        self.addCleanup(self.plugin.preview.stop)
        opened.assert_called_once()  # exporten visas direkt
        return index, told.call_args.args[0], opened.call_args.args[0]

    def test_the_export_button_saves_a_standalone_web_map(self):
        folder = Path(self.tmp.name) / "ut"
        index, told, url = self._export(webbkarta_dialog.STANDALONE, folder)
        self.assertEqual(index, folder / "index.html")
        with urllib.request.urlopen(url.toString().replace("index.html", "plan.json")) as answer:  # visas i webbläsaren
            self.assertEqual(json.loads(answer.read())["titel"], "ÖP 2040")
        self.assertEqual(json.loads((folder / "plan.json").read_text(encoding="utf-8"))["titel"], "ÖP 2040")
        self.assertIn(NORRBY, (folder / "planhandling.html").read_text(encoding="utf-8"))
        self.assertIn("Lägg mappen på en webbserver", told)
        page = index.read_text(encoding="utf-8")  # sökrutan högst upp i innehållsförteckningen
        self.assertLess(page.index('id="sokruta"'), page.index('id="avsnittslista"'))
        self.assertIn('id="sokresultat"', page)
        self.assertIn("function setUpSearch", (folder / "textkarta.js").read_text(encoding="utf-8"))

    def test_the_appearance_follows_the_export_and_is_remembered(self):
        logo = Path(self.tmp.name) / "kommunvapen.svg"
        logo.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10"/>'
                        '</svg>', encoding="utf-8")
        seen = []

        def choose(dialog):
            seen.append(dialog.appearance())
            self.assertEqual(dialog.title.placeholderText(), "ÖP 2040")  # planens titel om ingen egen rubrik
            dialog.title.setText("Översiktsplan för Exempelstad")
            dialog.logo.setText(str(logo))
            dialog.bar_color.setColor(QColor("#003366"))
            dialog.accent_color.setColor(QColor("#1a7f5a"))
            dialog.text_color.setColor(QColor("#f6d55c"))
            dialog.bar_height.setValue(64)
            dialog.font_name.setCurrentText("Georgia")
            dialog.title_size.setValue(30)
            dialog.logo_size.setValue(40)
        FakeSettings.values = {}
        self.addCleanup(setattr, FakeSettings, "values", {})  # logotypen ligger i en mapp som tas bort efteråt
        folder = Path(self.tmp.name) / "utseende"
        self._export(webbkarta_dialog.HAJK, folder, choose)
        self.assertEqual(seen, [utseende.Appearance()])  # första gången: inga val
        web = folder / "webb"
        look = json.loads((web / "plan.json").read_text(encoding="utf-8"))["utseende"]
        self.assertEqual(look, {"rubrik": "Översiktsplan för Exempelstad", "logotyp": "logotyp.svg",
                                "topp": "#003366", "accent": "#1a7f5a", "text": "#f6d55c", "hojd": 64,
                                "typsnitt": {"namn": "Georgia"}, "rubrikstorlek": 30, "logostorlek": 40})
        self.assertEqual((web / "logotyp.svg").read_bytes(), logo.read_bytes())
        self.assertIn('id="logotyp"', (web / "index.html").read_text(encoding="utf-8"))  # också i Hajk-sidan
        # nästa gång står valen kvar, och rubriken hör till planen
        self._export(webbkarta_dialog.STANDALONE, Path(self.tmp.name) / "igen", lambda d: seen.append(d.appearance()))
        self.assertEqual(seen[-1], utseende.Appearance("Översiktsplan för Exempelstad", str(logo), "#003366",
                                                       "#1a7f5a", 64, "#f6d55c", "Georgia", "", 30, 40))
        identity = documents.plan_identity(self.group)
        self.assertEqual(FakeSettings.values[f"rita_oversiktsplan/webbkarta_rubrik/{identity}"],
                         "Översiktsplan för Exempelstad")

    def assert_layer_info(self, setup, web):
        """Per lager: gruppen, geometrin och fältet, så att sidan kan släcka värden ur teckenförklaringen."""
        plan = json.loads((web / "plan.json").read_text(encoding="utf-8"))
        legend = {(e["grupp"], e["geometri"]) for e in plan["teckenforklaring"]}
        self.assertEqual(set(setup["lagerinfo"]), set(setup["ordning"]))
        for name, info in setup["lagerinfo"].items():
            self.assertTrue(info["falt"], name)
            if info["grupp"] != "plangeometri":
                self.assertIn((info["grupp"], info["geometri"]), legend, name)

    def test_the_origo_package_has_the_page_and_what_geoserver_needs(self):
        folder = Path(self.tmp.name) / "origo"
        index, told, url = self._export(webbkarta_dialog.ORIGO, folder)
        self.assertEqual(Path(url.toLocalFile()), folder)  # mappen visas i Utforskaren
        web, config = folder / "webb", folder / "geoserver"
        self.assertEqual(index, web / "index.html")
        page = index.read_text(encoding="utf-8")
        self.assertIn("data-annan-karta", page)
        self.assertIn('src="js/origo.min.js"', page)
        self.assertLess(page.index('src="textkarta.js"'), page.index('src="origo.js"'))  # origo.js efter textkartan
        self.assertIn('<div id="app-wrapper">', page)
        self.assertIn('id="sokruta"', page)  # sökningen finns också i Origo-sidan
        for name in ("origo.js", "origo.css", "textkarta.js", "plan.json", "planhandling.html"):
            self.assertTrue((web / name).is_file(), name)
        settings = json.loads((web / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["source"], {"op": {"url": "/geoserver/op/wms"}})
        self.assertEqual(settings["projectionCode"], "EPSG:3006")
        layers = json.loads((config / "geoserver-lager.json").read_text(encoding="utf-8"))
        self.assertTrue(layers)
        for layer in layers:  # en stil per lager, och lagret heter som tabellen (planen ligger i en fil)
            self.assertEqual(layer["lager"], layer["tabell"])
            self.assertTrue((config / f"{layer['lager']}.sld").is_file(), layer["lager"])
        themes = json.loads((web / "teman.json").read_text(encoding="utf-8"))
        self.assertEqual(themes["ordning"], [f"op:{layer['lager']}" for layer in layers])
        self.assert_layer_info(themes, web)
        self.assertTrue((config / "konfigurera_geoserver.py").is_file())
        readme = (folder / "LASMIG.txt").read_text(encoding="utf-8")
        self.assertIn("GEOSERVER_ARBETSYTA=op", readme)
        self.assertIn("GeoPackage", readme)  # planen behöver läggas i PostGIS först
        self.assertFalse(any(path.suffix == ".sld" for path in web.rglob("*")))  # stilarna hör inte till webbsidan
        self.assertIn("LASMIG.txt", told)
        self.assertEqual(FakeSettings.values["rita_oversiktsplan/webbkarta_wms"], "/geoserver/op/wms")
        # OpenStreetMap som bakgrund, och kontrollen mot GeoServer (WFS bredvid WMS-adressen)
        self.assertEqual([l["type"] for l in settings["layers"] if l["group"] == "background"], ["OSM"])
        self.assertEqual(themes["bakgrund"], {"typ": "osm"})
        check = themes["kontroll"]
        self.assertEqual(check["wfs"], "/geoserver/op/ows")
        self.assertEqual(sorted(check["lager"]), sorted(themes["ordning"]))
        for table in check["lager"].values():
            self.assertGreater(table["antal"], 0)
        self.assertEqual(check["lager"]["op:innehall_op_markochvattenanvandning_polygon"],
                         {"antal": 2, "senast": "2026-12-05T14:03:07"})  # sekunder, utan tidszon: som i databasen
        self.assertIn("exporterad", json.loads((web / "plan.json").read_text(encoding="utf-8")))
        self.assertIn("Kartan: SWEREF 99 TM (EPSG:3006), bakgrund OpenStreetMap", readme)

    def test_the_origo_package_can_have_a_local_zone_and_a_wms_background(self):
        from rita_oversiktsplan.core import kartval, origo
        folder = Path(self.tmp.name) / "origo_zon"
        background = kartval.background(kartval.WMS, "https://karta.example/wms", "topowebb", "© Lantmäteriet")
        origo.export(self.group, self.docx, folder, "/geoserver/op/wms", "op", "EPSG:3011", background)
        settings = json.loads((folder / "webb" / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["projectionCode"], "EPSG:3011")
        self.assertEqual([d["code"] for d in settings["proj4Defs"]], ["EPSG:3011"])
        self.assertIn("+lon_0=18", settings["proj4Defs"][0]["projection"])
        self.assertEqual(settings["source"]["bakgrund"], {"url": "https://karta.example/wms"})
        backgrounds = [l for l in settings["layers"] if l["group"] == "background"]
        self.assertEqual([(l["type"], l["name"], l["source"], l["attribution"]) for l in backgrounds],
                         [("WMS", "topowebb", "bakgrund", "© Lantmäteriet")])
        themes = json.loads((folder / "webb" / "teman.json").read_text(encoding="utf-8"))
        self.assertEqual(themes["bakgrund"], {"typ": "wms", "url": "https://karta.example/wms", "lager": "topowebb"})
        readme = (folder / "LASMIG.txt").read_text(encoding="utf-8")
        self.assertIn("SWEREF 99 18 00 (EPSG:3011)", readme)
        self.assertIn("måste kunna rita i EPSG:3011", readme)
        with self.assertRaises(ValueError):  # bara de svenska koordinatsystemen
            origo.export(self.group, self.docx, folder, "/geoserver/op/wms", "op", "EPSG:3857")

    def test_what_qgis_skips_in_the_styles_is_reported(self):
        from qgis.core import QgsPalLayerSettings, QgsVectorLayerSimpleLabeling
        from rita_oversiktsplan.core import origo
        layer = layer_in_group(self.group, "innehall_op_markochvattenanvandning_polygon")  # har innehåll
        labeling, enabled = layer.labeling().clone() if layer.labeling() else None, layer.labelsEnabled()

        def restore():
            layer.setLabeling(labeling)
            layer.setLabelsEnabled(enabled)
        self.addCleanup(restore)
        settings = QgsPalLayerSettings()
        settings.isExpression = True
        settings.fieldName = "coalesce(\"namn\", 'utan namn')"  # SLD kan inte uttrycka coalesce
        layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
        layer.setLabelsEnabled(True)
        problems = []
        origo.write_styles(self.group, Path(self.tmp.name) / "stilar", problems=problems)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(f"{layer.name()}: "))
        self.assertIn("coalesce", problems[0])
        # pluginet varnar, och paketet skriver det i LASMIG.txt
        with mock.patch.object(type(self.plugin), "_ask_folder", return_value=str(Path(self.tmp.name) / "sld")), \
                mock.patch.object(type(self.plugin), "_info"), \
                mock.patch.object(type(self.plugin), "_warn") as warned:
            self.plugin.export_sld(self.group)
        self.assertIn("saknas i GeoServer", warned.call_args.args[0])
        self.assertIn("coalesce", warned.call_args.args[0])
        problems = []
        origo.export(self.group, self.docx, Path(self.tmp.name) / "origo_fel", "/geoserver/op/wms", "op",
                     problems=problems)
        self.assertEqual(len(problems), 1)
        readme = (Path(self.tmp.name) / "origo_fel" / "LASMIG.txt").read_text(encoding="utf-8")
        self.assertIn("QGIS kunde inte föra över allt", readme)
        self.assertIn(problems[0], readme)

    def test_the_hajk_package_has_the_page_the_hajk_map_and_what_geoserver_needs(self):
        from rita_oversiktsplan.core import hajk
        folder = Path(self.tmp.name) / "hajk"
        index, told, url = self._export(webbkarta_dialog.HAJK, folder)
        self.assertEqual(Path(url.toLocalFile()), folder)  # mappen visas i Utforskaren
        web, maps, config = folder / "webb", folder / "hajk", folder / "geoserver"
        self.assertEqual(index, web / "index.html")
        page = index.read_text(encoding="utf-8")
        self.assertIn("data-annan-karta", page)
        # proj4 före textkartan och hajk.js efter, med en version i adressen mot webbläsarens cache
        self.assertLess(page.index('src="proj4.js?v='), page.index('src="textkarta.js"'))
        self.assertLess(page.index('src="textkarta.js"'), page.index(f'src="{hajk.versioned("hajk.js")}"'))
        self.assertIn('href="hajk.css?v=', page)
        self.assertIn('src="vendor/ol.js"', page)  # textkartan ritar med webbkartans OpenLayers
        self.assertIn('id="sokruta"', page)
        for name in ("hajk.js", "hajk.css", "proj4.js", "LICENSE-proj4.md", "textkarta.js", "plan.json"):
            self.assertTrue((web / name).is_file(), name)
        setup = json.loads((web / "hajk.json").read_text(encoding="utf-8"))
        self.assertEqual(setup["karta"], "/karta/hajk/?m=op2040&clean=true")
        self.assertEqual([p["code"] for p in setup["projektioner"]], ["EPSG:3006"])
        layers = json.loads((config / "geoserver-lager.json").read_text(encoding="utf-8"))
        self.assertEqual(setup["ordning"], [f"op:{layer['lager']}" for layer in layers])
        self.assert_layer_info(setup, web)
        for layer in layers:
            self.assertTrue((config / f"{layer['lager']}.sld").is_file(), layer["lager"])
        self.assertTrue((config / "konfigurera_geoserver.py").is_file())
        layer = json.loads((maps / "lager.json").read_text(encoding="utf-8"))
        self.assertEqual(layer["id"], "op2040_plan")
        self.assertEqual(layer["url"], "/karta/hajk/api/v2/proxy/geoserver/op/wms")  # genom Hajks proxy
        self.assertTrue(layer["singleTile"])
        settings = json.loads((maps / "op2040.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["map"]["projection"], "EPSG:3006")
        options = settings["tools"][0]["options"]
        self.assertEqual([l["id"] for g in options["groups"] for l in g["layers"]], ["op2040_plan"])
        self.assertLess(options["groups"][0]["layers"][0]["drawOrder"], 100)  # under textkartans markering
        readme = (folder / "LASMIG.txt").read_text(encoding="utf-8")
        for text in ("GEOSERVER_ARBETSYTA=op", "PROXY_GEOSERVER", "installera_i_hajk.py --app-data"):
            self.assertIn(text, readme)
        self.assertFalse(any(path.suffix in (".sld", ".py") for path in web.rglob("*")))  # bara sidan i webb/
        self.assertIn("LASMIG.txt", told)
        self.assertEqual(FakeSettings.values["rita_oversiktsplan/webbkarta_hajk_karta"], "op2040")

        # installera_i_hajk.py lägger in kartan och lagret i Hajks App_Data, och kan köras om
        app_data = Path(self.tmp.name) / "App_Data"
        app_data.mkdir()
        (app_data / "layers.json").write_text(json.dumps({"wmslayers": [{"id": "annat"}], "wfslayers": []}),
                                              encoding="utf-8")
        spec = importlib.util.spec_from_file_location("installera_i_hajk", maps / "installera_i_hajk.py")
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        for _ in range(2):
            self.assertEqual(script.install(app_data, maps), ("op2040", "op2040_plan"))
        store = json.loads((app_data / "layers.json").read_text(encoding="utf-8"))
        self.assertEqual([l["id"] for l in store["wmslayers"]], ["annat", "op2040_plan"])
        self.assertTrue((app_data / "op2040.json").is_file())

        # OpenStreetMap som bakgrund, och kontrollen mot GeoServer genom Hajks proxy
        self.assertEqual(setup["bakgrund"], {"typ": "osm"})
        self.assertTrue(options["enableOSM"])
        self.assertEqual(setup["kontroll"]["wfs"], "/karta/hajk/api/v2/proxy/geoserver/op/ows")
        self.assertEqual(sorted(setup["kontroll"]["lager"]), sorted(setup["ordning"]))

        # en ny export med ett annat namn på kartan lämnar bara den nya kartan i hajk/
        hajk.export(self.group, self.docx, folder, "/hajk/", "ny", "op")
        self.assertEqual(sorted(p.name for p in maps.glob("*.json")), ["lager.json", "ny.json"])
        with self.assertRaises(ValueError):
            hajk.export(self.group, self.docx, folder, "/hajk/", "../ny", "op")

        # en lokal zon och en bakgrund från WMS: lagret för bakgrunden följer med till Hajk
        from rita_oversiktsplan.core import kartval
        background = kartval.background(kartval.WMS, "https://karta.example/wms", "topowebb", "© Lantmäteriet")
        hajk.export(self.group, self.docx, folder, "/hajk/", "zon", "op", "EPSG:3011", background)
        self.assertEqual(sorted(p.name for p in maps.glob("*.json")), ["lager.json", "zon.json"])
        settings = json.loads((maps / "zon.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["map"]["projection"], "EPSG:3011")
        options = settings["tools"][0]["options"]
        self.assertFalse(options["enableOSM"])
        self.assertEqual([b["id"] for b in options["baselayers"]], ["zon_bakgrund"])
        stored = json.loads((maps / "lager.json").read_text(encoding="utf-8"))
        self.assertEqual([(l["id"], l["projection"]) for l in stored],
                         [("zon_plan", "EPSG:3011"), ("zon_bakgrund", "EPSG:3011")])
        self.assertEqual((stored[1]["url"], stored[1]["layers"], stored[1]["attribution"]),
                         ("https://karta.example/wms", ["topowebb"], "© Lantmäteriet"))
        setup = json.loads((web / "hajk.json").read_text(encoding="utf-8"))
        self.assertEqual([p["code"] for p in setup["projektioner"]], ["EPSG:3011"])
        self.assertEqual(setup["bakgrund"], {"typ": "wms", "url": "https://karta.example/wms", "lager": "topowebb"})
        self.assertEqual(script.install(app_data, maps), ("zon", "zon_plan, zon_bakgrund"))
        store = json.loads((app_data / "layers.json").read_text(encoding="utf-8"))
        self.assertEqual([l["id"] for l in store["wmslayers"]], ["annat", "op2040_plan", "zon_plan", "zon_bakgrund"])
        hajk.export(self.group, self.docx, folder, "/hajk/", "igen", "op")  # förra kartan hittas också i en lista
        self.assertEqual(sorted(p.name for p in maps.glob("*.json")), ["igen.json", "lager.json"])


class FakeSettings:
    """QgsSettings utan att röra användarens profil."""
    values: dict = {}

    def value(self, key, default=None, type=None):
        return self.values.get(key, default)

    def setValue(self, key, value):
        self.values[key] = value


def planhandling_toc(docx):
    from rita_oversiktsplan.core import planhandling_html
    return planhandling_html.content(docx)[2]


class DialogTests(unittest.TestCase):
    def test_the_folder_is_suggested_and_the_document_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / "plan_bokmarken.docx"
            docx.write_bytes(b"")
            checked = []
            dialog = WebbkartaDialog([docx], lambda d: checked.append(d) or "Allt stämmer.")
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(checked[-1], docx)
            self.assertEqual(dialog.folder_path(), Path(folder) / "webbkarta")
            self.assertEqual(dialog.status.text(), "Allt stämmer.")
            self.assertTrue(dialog.buttons.button(dialog.buttons.StandardButton.Ok).isEnabled())
            dialog.folder.setText("")
            self.assertFalse(dialog.buttons.button(dialog.buttons.StandardButton.Ok).isEnabled())

    def test_the_hajk_package_asks_for_hajk_the_map_name_and_the_workspace(self):
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / "plan_bokmarken.docx"
            docx.write_bytes(b"")
            dialog = WebbkartaDialog([docx], lambda d: "", workspace="op")
            self.addCleanup(dialog.deleteLater)
            ok = dialog.buttons.button(dialog.buttons.StandardButton.Ok)
            self.assertTrue(dialog.hajk_fields.isHidden())
            dialog.radios[webbkarta_dialog.HAJK].setChecked(True)
            self.assertFalse(dialog.hajk_fields.isHidden())
            self.assertTrue(dialog.origo_fields.isHidden())
            self.assertEqual(dialog.folder_path(), Path(folder) / "webbkarta_hajk")
            self.assertEqual((dialog.hajk_address(), dialog.hajk_map_name(), dialog.workspace_name()),
                             ("/hajk/", "oversiktsplan", "op"))
            self.assertTrue(ok.isEnabled())
            dialog.hajk_map.setText("")
            self.assertFalse(ok.isEnabled())  # kartan behöver ett namn
            dialog.hajk_map.setText("op2040")
            dialog.hajk.setText("")
            self.assertFalse(ok.isEnabled())  # och Hajks adress
            dialog.hajk.setText("/hajk/")
            dialog.hajk_workspace.setText("")
            self.assertFalse(ok.isEnabled())
            dialog.hajk_workspace.setText("op")
            self.assertTrue(ok.isEnabled())

    def test_the_packages_are_standalone_origo_and_hajk(self):
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / "plan_bokmarken.docx"
            docx.write_bytes(b"")
            dialog = WebbkartaDialog([docx], lambda d: "")
            self.addCleanup(dialog.deleteLater)
            ok = dialog.buttons.button(dialog.buttons.StandardButton.Ok)
            self.assertEqual(ok.text(), "Exportera")
            self.assertEqual(dialog.package(), webbkarta_dialog.STANDALONE)
            self.assertTrue(dialog.origo_fields.isHidden())
            self.assertTrue(dialog.radios[webbkarta_dialog.HAJK].isEnabled())
            dialog.radios[webbkarta_dialog.ORIGO].setChecked(True)
            self.assertEqual(dialog.package(), webbkarta_dialog.ORIGO)
            self.assertFalse(dialog.origo_fields.isHidden())
            self.assertEqual(dialog.folder_path(), Path(folder) / "webbkarta_origo")  # följer paketet
            self.assertEqual(dialog.wms_url(), "/geoserver/oversiktsplan/wms")
            dialog.wms.setText("")
            self.assertFalse(ok.isEnabled())  # Origo kräver en WMS-adress
            dialog.wms.setText("https://karta.example/geoserver/op/wms")
            self.assertTrue(ok.isEnabled())
            dialog.folder.setText("C:/egen")
            dialog.folder.textEdited.emit("C:/egen")
            dialog.radios[webbkarta_dialog.STANDALONE].setChecked(True)
            self.assertEqual(dialog.folder_path(), Path("C:/egen"))  # en egen mapp ändras inte

    def test_origo_and_hajk_ask_for_the_coordinate_system_and_the_background(self):
        from rita_oversiktsplan.core import kartval
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / "plan_bokmarken.docx"
            docx.write_bytes(b"")
            dialog = WebbkartaDialog([docx], lambda d: "", projection="EPSG:3010")
            self.addCleanup(dialog.deleteLater)
            ok = dialog.buttons.button(dialog.buttons.StandardButton.Ok)
            self.assertTrue(dialog.map_fields.isHidden())  # den fristående kartan har OpenStreetMap i EPSG:3857
            dialog.radios[webbkarta_dialog.ORIGO].setChecked(True)
            self.assertFalse(dialog.map_fields.isHidden())
            self.assertEqual(dialog.projection_code(), "EPSG:3010")  # planens koordinatsystem
            self.assertEqual(dialog.background(), kartval.Background())
            self.assertTrue(dialog.background_url.isHidden())
            dialog.background_kind.setCurrentIndex(dialog.background_kind.findData(kartval.WMS))
            self.assertFalse(dialog.background_url.isHidden())
            self.assertFalse(ok.isEnabled())  # en WMS behöver adress och lager
            dialog.background_url.setText(" https://karta.example/wms ")
            dialog.background_layer.setText("topowebb")
            self.assertTrue(ok.isEnabled())
            self.assertEqual(dialog.background(), kartval.Background(kartval.WMS, "https://karta.example/wms",
                                                                     "topowebb"))
            dialog.radios[webbkarta_dialog.HAJK].setChecked(True)
            self.assertFalse(dialog.map_fields.isHidden())
            layout = dialog._export_layout  # fälten står under det valda paketets fält
            self.assertEqual(layout.indexOf(dialog.map_fields), layout.indexOf(dialog.hajk_fields) + 1)

    def test_the_map_choices(self):
        from rita_oversiktsplan.core import kartval
        self.assertEqual(kartval.projection_for("EPSG:3015"), "EPSG:3015")
        self.assertEqual(kartval.projection_for("EPSG:3857"), "EPSG:3006")
        self.assertEqual(len(kartval.NAMES), 13)
        for code in kartval.NAMES:
            chosen = kartval.projection(code)
            extent = chosen["extent"]
            self.assertTrue(extent[0] < chosen["center"][0] < extent[2] and extent[1] < chosen["center"][1] < extent[3])
        with self.assertRaises(ValueError):
            kartval.projection("EPSG:3021")
        with self.assertRaises(ValueError):
            kartval.background(kartval.WMS, "https://karta.example/wms", "")
        self.assertEqual(kartval.wfs_for("/hajk/api/v2/proxy/geoserver/op/wms"), "/hajk/api/v2/proxy/geoserver/op/ows")
        self.assertIsNone(kartval.wfs_for("https://karta.example/geoserver/gwc/service/wmts"))
        self.assertEqual(kartval.Background().credit(), kartval.OSM_ATTRIBUTION)

    def test_the_preview_button_reports_errors_in_the_dialog(self):
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / "plan_bokmarken.docx"
            docx.write_bytes(b"")
            dialog = WebbkartaDialog([docx], lambda d: "", preview=lambda d, a: "Kunde inte göra webbkartan: fel")
            self.addCleanup(dialog.deleteLater)
            self.assertTrue(dialog.preview_button.isEnabled())
            dialog.preview_button.click()
            self.assertEqual(dialog.preview_result.text(), "Kunde inte göra webbkartan: fel")
            without = WebbkartaDialog([docx], lambda d: "")
            self.addCleanup(without.deleteLater)
            self.assertFalse(without.preview_button.isEnabled())  # utan förhandsvisning

    def test_the_appearance_box_is_folded_until_something_is_chosen(self):
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / "plan_bokmarken.docx"
            docx.write_bytes(b"")
            dialog = WebbkartaDialog([docx], lambda d: "", plan_title="ÖP 2040")
            self.addCleanup(dialog.deleteLater)
            self.assertTrue(dialog.appearance_box.isCollapsed())
            self.assertEqual(dialog.appearance(), utseende.Appearance())
            self.assertEqual(dialog.title.placeholderText(), "ÖP 2040")
            ok = dialog.buttons.button(dialog.buttons.StandardButton.Ok)
            self.assertTrue(ok.isEnabled())
            dialog.logo.setText(str(Path(folder) / "borta.png"))  # en logotyp som inte finns stoppar exporten
            self.assertFalse(ok.isEnabled())
            self.assertFalse(dialog.preview_button.isEnabled())
            self.assertIn("finns inte", dialog.logo_status.text())
            dialog.logo.clear()
            self.assertTrue(ok.isEnabled())
            dialog.accent_color.setColor(QColor("#1A7F5A"))
            self.assertEqual(dialog.appearance().accent, "#1a7f5a")
            self.assertEqual((dialog.appearance().text, dialog.appearance().height), ("", 0))  # automatisk, förval
            self.assertEqual((dialog.appearance().font, dialog.appearance().font_file), ("", ""))  # sidans typsnitt
            dialog.font_name.setCurrentText("Georgia")
            self.assertEqual(dialog.appearance().font, "Georgia")
            dialog.font_file.setText(str(Path(folder) / "borta.woff2"))  # en fil som inte finns stoppar exporten
            self.assertFalse(ok.isEnabled())
            self.assertIn("finns inte", dialog.font_status.text())
            dialog.font_file.clear()
            self.assertTrue(ok.isEnabled())
            self.assertTrue(dialog.text_status.isHidden())
            dialog.bar_color.setColor(QColor("#f6d55c"))
            dialog.text_color.setColor(QColor("#ffffff"))  # vitt på gult: varnar, men stoppar inte
            self.assertIn("svår att läsa", dialog.text_status.text())
            self.assertFalse(dialog.text_status.isHidden())
            self.assertTrue(ok.isEnabled())
            chosen = WebbkartaDialog([docx], lambda d: "", appearance=utseende.Appearance(bar="#003366"))
            self.addCleanup(chosen.deleteLater)
            self.assertFalse(chosen.appearance_box.isCollapsed())
            self.assertEqual(chosen.appearance().bar, "#003366")
            dialog.title.setText("Egen")
            dialog.text_color.setColor(QColor("#ffffff"))
            dialog.bar_height.setValue(80)
            dialog.title_size.setValue(20)
            dialog.logo_size.setValue(30)
            self.assertEqual((dialog.appearance().title_size, dialog.appearance().logo_size), (20, 30))
            dialog.reset_appearance()  # knappen Återställ standard
            self.assertEqual(dialog.appearance(), utseende.Appearance())
            self.assertTrue(dialog.text_status.isHidden())

    def test_a_document_that_is_gone_cannot_be_used(self):
        with tempfile.TemporaryDirectory() as folder:
            dialog = WebbkartaDialog([Path(folder) / "borta.docx"], lambda d: "")
            self.addCleanup(dialog.deleteLater)
            self.assertIn("finns inte längre", dialog.status.text())
            self.assertFalse(dialog.buttons.button(dialog.buttons.StandardButton.Ok).isEnabled())

    def test_without_linked_documents_nothing_can_be_made(self):
        dialog = WebbkartaDialog([], lambda d: "")
        self.addCleanup(dialog.deleteLater)
        self.assertIn("Skapa bokmärken", dialog.status.text())
        self.assertFalse(dialog.buttons.button(dialog.buttons.StandardButton.Ok).isEnabled())

    def test_the_note_says_to_link_the_document_first_and_its_link_opens_the_bookmark_tool(self):
        opened = []
        dialog = WebbkartaDialog([], lambda d: "", open_bookmarks=lambda: opened.append(True))
        self.addCleanup(dialog.deleteLater)
        self.assertIn("Koppla planhandlingen först", dialog.note.text())
        self.assertIn("Skapa bokmärken i planhandling</a>", dialog.note.text())
        dialog.note.linkActivated.emit("bokmarken")
        self.assertEqual(opened, [True])
        self.assertEqual(dialog.result(), dialog.DialogCode.Rejected)


if __name__ == "__main__":
    unittest.main()
