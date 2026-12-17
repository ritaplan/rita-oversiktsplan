"""Exempelplanen (tools/skapa_exempelplan.py): den påhittade planen som hör ihop med exemplet på planhandling."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qgis_app import get_app  # noqa: E402

get_app()

from qgis.core import QgsProject  # noqa: E402

import exempeltext  # noqa: E402
import skapa_exempelplan  # noqa: E402

from rita_oversiktsplan.core import export_lm  # noqa: E402
from rita_oversiktsplan.core.project import active_plan_group, load_plan  # noqa: E402


class ExamplePlanTests(unittest.TestCase):
    def test_the_example_plan_has_the_places_in_the_text_and_passes_the_check(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = skapa_exempelplan.build(Path(folder) / "exempel.gpkg")
            project = QgsProject.instance()
            self.addCleanup(project.clear)
            load_plan(path, project)
            data, problems = export_lm.export(active_plan_group(project))
            self.assertEqual([p.text for p in problems if p.level == "fel"], [])
            names = {f["properties"].get("namn") for f in data["features"]}
            for place in ("Norrby", "Ågrönstråket", "Centrum", "Hamnen", "Vägen till hamnen", "Norrbyleden",
                          "Översvämning längs ån", "Jordbruksbygden", "Bergsjö strand", "Tallnäs udde", "Stormyren",
                          "Åsbanan", "Höglandet", "Storfjärdens skärgård", "Gamla sågverket"):
                self.assertIn(place, names)
            # orterna och utvecklingsområdena i planhandlingen finns i kartan med samma namn
            chapter = None
            for level, heading, _ in exempeltext.CONTENT:
                chapter = heading if level == 1 else chapter
                if (chapter == "Utvecklingsområden" and level > 1 and heading != "Landsbygden"
                        and not heading.startswith("Ställningstaganden")):
                    self.assertIn(heading, names)
            plan = next(f["properties"] for f in data["features"] if f["properties"].get("planensTitel"))
            self.assertEqual(plan["kommunkod"], "9999")
            self.assertEqual(plan["planhandelse"]["varde"], "Antagen")
            self.assertTrue(any(f["properties"].get("diarienummer") == skapa_exempelplan.DIARIENUMMER
                                for f in data["features"]))
            # exemplet visar befintlig, utvecklad och ny (och mark- och vattenanvändning utan status)
            statuses = {f["properties"]["namn"]: f["properties"]["anvandningsstatus"]  # flera objekt heter Norrby
                        for f in data["features"] if "anvandningsstatus" in f["properties"]}
            self.assertEqual(statuses["Norrby"], "ny")
            self.assertEqual(statuses["Hamnen"], "utvecklad")
            self.assertEqual(statuses["Exempelstads bostadsområden"], "befintlig")
            self.assertNotIn("Exempelsjön", statuses)
            self.assertEqual(set(skapa_exempelplan.STATUS_OF) - names, set())  # namnen finns i planen


if __name__ == "__main__":
    unittest.main()
