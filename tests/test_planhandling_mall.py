"""Utkastet till planhandling med hela ÖP-katalogen (tools/skapa_planhandling_mall.py) och det påhittade exemplet
(tools/skapa_exempel_planhandling.py). Ren Python."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import skapa_exempel_planhandling as exempel  # noqa: E402
import skapa_planhandling_mall as mall  # noqa: E402

from rita_oversiktsplan.core import opkatalog, planhandling  # noqa: E402

CONTENT = ("Utvecklingsinriktning", "Mark- och vattenanvändning", "Kompletterande mark- och vattenanvändning",
           "Riksintresse kommunens ställningstagande", "Miljökvalitetsnormer enligt 5 kap. MB", "Klimatrelaterade risker",
           "Mål, planer och program", "Konsekvenser", "Invändningar i länsstyrelsens granskningsyttrande",
           "Underlag")


class TemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.catalog = opkatalog.bundled()
        cls.types = [v.varde for v in cls.catalog.values("Avsnittstyp")]
        cls.path = mall.write(Path(cls.tmp.name) / "mall.docx", cls.catalog)
        cls.document = planhandling.read(cls.path, cls.types)
        cls.headings = {s.heading for s in cls.document.sections}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_value_in_the_catalogs_content_categories_has_a_heading(self):
        for category in CONTENT:
            for value in self.catalog.values(category):
                self.assertIn(value.varde, self.headings, category)

    def test_the_text_parts_without_values_have_a_chapter(self):
        for heading in ("Sammanfattning", "Översiktsplanens syfte", "Bostadsförsörjning", "Särskilt värdefull kulturmiljö",
                        "Övriga förhållanden av väsentlig betydelse", "Mellankommunala och regionala intressen",
                        "Avvikelse från regionplan", "Framtagandeprocess", "Övrig information"):
            self.assertIn(heading, self.headings)

    def test_tagga_planhandling_suggests_the_intended_section_types(self):
        by_heading = {}
        for section in self.document.sections:
            by_heading.setdefault(section.heading, section.suggested_type)
        self.assertEqual(by_heading["Sammanfattning"], "Sammanfattning")
        self.assertEqual(by_heading["Ställningstaganden"], "Ställningstagande")
        self.assertEqual(by_heading["Övriga förhållanden av väsentlig betydelse"], "Beskrivning")
        self.assertEqual(by_heading["Kommentar på länsstyrelsens invändning"], "Kommentar på länsstyrelsens invändning")
        self.assertEqual(by_heading["Miljökonsekvenser"], "Konsekvens")
        every_type = {s.suggested_type for s in self.document.sections}
        self.assertEqual(every_type, set(self.types))  # alla avsnittstyper förekommer

    def test_headings_use_three_levels(self):
        self.assertEqual({s.level for s in self.document.sections}, {1, 2, 3})


class ExampleTests(unittest.TestCase):
    def test_the_example_gets_bookmarks_and_the_intended_section_types(self):
        types = [v.varde for v in opkatalog.bundled().values("Avsnittstyp")]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = exempel.write(Path(folder) / "exempel.docx")
            document = planhandling.read(path, types)
            by_heading = {}
            for section in document.sections:
                by_heading.setdefault(section.heading, section.suggested_type)
            self.assertEqual(by_heading["Sammanfattning"], "Sammanfattning")
            self.assertEqual(by_heading["Översiktsplanens syfte"], "Översiktsplanens syfte")
            self.assertEqual(by_heading["Ställningstaganden"], "Ställningstagande")
            self.assertEqual(by_heading["Miljökonsekvenser"], "Konsekvens")
            self.assertEqual(by_heading["Framtagandeprocess"], "Framtagandeprocess")
            self.assertEqual({s.level for s in document.sections}, {1, 2, 3})
            every = set(range(len(document.sections)))
            names = planhandling.bookmark_names(document, every)
            copy = planhandling.write(document, Path(folder) / "exempel_bokmarken.docx", names)
            again = planhandling.read(copy, types)
            self.assertEqual(sorted(s.bookmark for s in again.sections if s.bookmark), sorted(names.values()))

    def test_the_example_has_a_cover_images_of_different_widths_and_a_page_per_chapter(self):
        from rita_oversiktsplan.core import planhandling_html
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = exempel.write(Path(folder) / "exempel.docx")
            document = planhandling.read(path, [])
            copy = planhandling.write(document, Path(folder) / "kopia.docx",
                                      planhandling.bookmark_names(document, {s.index for s in document.sections}))
            media = {}
            title, text, _ = planhandling_html.content(copy, media=media, pages=True)
        self.assertEqual(title, "Översiktsplan för Exempelstads kommun 2045")
        self.assertEqual(len(media), len(exempel.pictures()))  # försättsbilden och bilderna i texten
        self.assertTrue(all(data[1:4] == b"PNG" for data in media.values()))
        for share in ("100.0%", "50.0%", "66.7%"):
            self.assertIn(f'style="width: {share}"', text)
        # Grön- och blåstruktur står i två spalter: bilden som fyller sin spalt fyller texten på webben
        self.assertRegex(text, r'alt="Ån med träd[^"]*"[^>]*style="width: 100.0%"')
        self.assertIn('<p class="centrerad">Figur 1.', text)
        self.assertIn("<ul><li>", text)  # punktlistor
        self.assertIn("<ol><li>", text)  # numrerad lista
        self.assertIn("<em>Länsstyrelsens", text)  # kursiv
        chapters = sum(1 for level, _, _ in exempel.CONTENT if level == 1)
        self.assertEqual(text.count('class="sidbrytning"'), chapters)  # försättsbladet och ett kapitel per sida
        self.assertNotIn("Innehåll</p>", text)  # innehållsförteckningen visas inte på webben

    def test_the_example_has_a_chapter_for_everything_the_regulations_require(self):
        chapters = {heading for level, heading, _ in exempel.CONTENT if level == 1}
        for chapter in ("Sammanfattning", "Översiktsplanens syfte", "Mål, planer och program", "Utvecklingsinriktning",
                        "Mark- och vattenanvändning", "Bostadsförsörjning", "Riksintressen", "Miljökvalitetsnormer",
                        "Landsbygdsutveckling i strandnära lägen (LIS)", "Särskilt värdefull kulturmiljö",
                        "Klimatrelaterade risker", "Övriga förhållanden av väsentlig betydelse",
                        "Mellankommunala och regionala intressen", "Avvikelse från regionplan", "Konsekvenser",
                        "Länsstyrelsens invändningar", "Framtagandeprocess", "Övrig information"):
            self.assertIn(chapter, chapters)
        # varje rubrik har text under sig
        for level, heading, parts in exempel.CONTENT:
            self.assertTrue(parts, heading)

if __name__ == "__main__":
    unittest.main()
