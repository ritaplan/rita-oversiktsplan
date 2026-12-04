"""Föreslagna kopplingar i Skapa bokmärken i planhandling (bookmarks/suggest.py och sessionen), med exemplet på
planhandling och en låtsasplan med samma innehåll som exempelplanen. Ren Python."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import skapa_exempel_planhandling as exempel  # noqa: E402

from rita_oversiktsplan.bookmarks import session as ss  # noqa: E402
from rita_oversiktsplan.bookmarks import suggest  # noqa: E402
from rita_oversiktsplan.core import opkatalog, planhandling  # noqa: E402

MVA, UI, RISK, BF = "Mark- och vattenanvändning", "Utvecklingsinriktning", "Klimatrelaterade risker", "Bostadsförsörjning"
OBJECTS = [
    ss.PlanObject("plan", "Översiktsplan", "", "Översiktsplan 2045", ss.PLAN_KIND),
    ss.PlanObject("vatten", MVA, "Vatten", "Exempelsjön, ån och hamnviken", "polygon"),
    ss.PlanObject("gron", MVA, "Grönområde", "Ågrönstråket", "polygon"),
    ss.PlanObject("norrby", MVA, "Bostadsbebyggelse", "Norrby", "polygon"),
    ss.PlanObject("verks", MVA, "Verksamheter", "Norrby verksamhetsområde", "polygon"),
    ss.PlanObject("centrum", MVA, "Funktionsblandad bebyggelse", "Centrum", "polygon"),
    ss.PlanObject("hamnen", MVA, "Funktionsblandad bebyggelse", "Hamnen", "polygon"),
    ss.PlanObject("jord", MVA, "Jordbruk", "Jordbruksmarken söder om staden", "polygon"),
    ss.PlanObject("land", MVA, "Landsbygd", "", "polygon"),
    ss.PlanObject("leden", MVA, "Vägtrafik", "Norrbyleden", "line"),
    ss.PlanObject("vagen", UI, "Kommunikation", "Vägen till hamnen", "line"),
    ss.PlanObject("astrak", UI, "Grön- och blåstruktur", "Ågrönstråket", "line"),
    ss.PlanObject("nod", UI, "Bebyggelsestruktur", "Norrby centrum", "point"),
    ss.PlanObject("nod2", UI, "Bebyggelsestruktur", "Centrum", "point"),
    ss.PlanObject("flod", RISK, "Risk för översvämning", "Översvämning längs ån", "polygon"),
    ss.PlanObject("bf1", BF, "Bostadsförsörjning", "Norrby", "polygon"),
    ss.PlanObject("bf2", BF, "Bostadsförsörjning", "Centrum", "polygon"),
]


class Host(ss.Host):
    name = "Testvärd"

    def __init__(self, saved=None):
        self.saved = saved or {}

    def load_plan(self):
        types = [v.varde for v in opkatalog.bundled().values("Avsnittstyp")]
        return ss.PlanData("Översiktsplan 2045", "Exempelstad", "prov.gpkg", types, list(OBJECTS))

    def read_links(self, docx):
        return self.saved

    def save(self, docx, sections):
        pass


class SuggestionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.docx = exempel.write(Path(self.tmp.name) / "exempel.docx")

    def open(self, host=None):
        session = ss.Session(host or Host())
        session.load_plan()
        session.load_docx(self.docx)
        return session

    def links(self, session):
        """Rubrik (med rubriken ovanför för Ställningstaganden) → kopplade objekt."""
        result = {}
        for section in session.sections:
            key = " › ".join(section.path[-2:]) if section.heading == "Ställningstaganden" else section.heading
            result[key] = session.links[section.index]
        return result

    def test_headings_named_like_catalog_values_get_that_content(self):
        links = self.links(self.open())
        self.assertEqual(links["Bostadsbebyggelse"], {"norrby"})
        self.assertEqual(links["Funktionsblandad bebyggelse"], {"centrum", "hamnen"})
        self.assertEqual(links["Risk för översvämning"], {"flod"})
        self.assertEqual(links["Bostadsförsörjning"], {"bf1", "bf2"})
        self.assertEqual(links["Vägtrafik"], {"leden"})

    def test_the_heading_above_decides_between_development_and_land_use(self):
        links = self.links(self.open())
        self.assertEqual(links["Kommunikation"], {"vagen"})
        self.assertEqual(links["Grön- och blåstruktur"], {"astrak"})
        self.assertEqual(links["Bebyggelsestruktur"], {"nod", "nod2"})

    def test_statements_inherit_the_heading_above_and_chapters_get_nothing(self):
        links = self.links(self.open())
        self.assertEqual(links["Grönområde › Ställningstaganden"], {"gron"})
        self.assertEqual(links["Risk för översvämning › Ställningstaganden"], {"flod"})
        for chapter in ("Mark- och vattenanvändning", "Utvecklingsinriktning", "Sammanfattning", "Konsekvenser"):
            self.assertEqual(links[chapter], set(), chapter)

    def test_suggestions_say_why_and_become_yours_when_changed_or_accepted(self):
        session = self.open()
        index = next(s.index for s in session.sections if s.heading == "Bostadsbebyggelse")
        self.assertIn("Bostadsbebyggelse", session.suggestion(index))
        self.assertFalse(session.dirty)
        self.assertTrue(any("föreslagna kopplingar" in f.text for f in session.findings()))
        session.unlink(index, "norrby")
        self.assertIsNone(session.suggestion(index))
        other = next(s.index for s in session.sections if s.heading == "Verksamheter")
        session.accept_suggestion(other)
        self.assertIsNone(session.suggestion(other))
        self.assertEqual(session.links[other], {"verks"})

    def test_saved_links_are_never_replaced_but_are_inherited(self):
        first = self.open()
        names = planhandling.bookmark_names(first.document, {s.index for s in first.sections})
        tagged = planhandling.write(first.document, Path(self.tmp.name) / "exempel_bokmarken.docx", names)
        green = next(s.index for s in first.sections if s.heading == "Grönområde")
        session = self.open_file(tagged, Host({names[green]: ss.SavedSection("Beskrivning", {"astrak"})}))
        links = self.links(session)
        self.assertEqual(links["Grönområde"], {"astrak"})  # det sparade, inte förslaget
        self.assertIsNone(session.suggestion(green))
        self.assertEqual(links["Grönområde › Ställningstaganden"], {"astrak"})

    def open_file(self, path, host):
        session = ss.Session(host)
        session.load_plan()
        session.load_docx(path)
        return session


class MatchingTests(unittest.TestCase):
    def test_inflected_forms_and_numbering_match(self):
        self.assertTrue(suggest.same(suggest.norm("3.2 Grönområden"), "grönområde"))
        self.assertTrue(suggest.same(suggest.norm("Verksamheter:"), suggest.norm("Verksamhet")))
        self.assertFalse(suggest.same("vatten", "vattenbruk"))

    def test_short_values_are_not_found_inside_longer_headings(self):
        self.assertFalse(suggest.contains(suggest.norm("Vatten och avlopp"), "vattenbruk"))
        objects = [ss.PlanObject("v", MVA, "Vatten", "", "polygon")]
        sections = [type("S", (), {"index": 0, "level": 1, "heading": "Vatten och avlopp", "path": ("Vatten och avlopp",),
                                   "reason": "default"})()]
        self.assertEqual(suggest.suggest(sections, objects), {})

    def test_a_chapter_named_like_a_category_without_content_gives_nothing(self):
        objects = [ss.PlanObject("v", MVA, "Vatten", "", "polygon")]
        sections = [type("S", (), {"index": i, "level": level, "heading": heading, "path": path, "reason": "default"})()
                    for i, (level, heading, path) in enumerate([
                        (1, "Konsekvenser", ("Konsekvenser",)),
                        (2, "Vatten", ("Konsekvenser", "Vatten")),
                        (1, "Mark- och vattenanvändning", ("Mark- och vattenanvändning",)),
                        (2, "Vatten", ("Mark- och vattenanvändning", "Vatten"))])]
        found = suggest.suggest(sections, objects)
        self.assertNotIn(1, found)  # konsekvenserna för vattnet, inte vattenområdet
        self.assertEqual(found[3].identities, {"v"})


if __name__ == "__main__":
    unittest.main()
