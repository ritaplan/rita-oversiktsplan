"""Utbyggnadsordning: planens etapper under Planens uppgifter, valbara i Tilldela innehåll och formuläret, och
etappen som text under namnet i kartan (symbolerna följer användningsstatusen, se test_databasmodell_10)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qgis_app import get_app  # noqa: E402

get_app()

from qgis.core import QgsProject, QgsRuleBasedRenderer, QgsSldExportContext  # noqa: E402

from rita_oversiktsplan.core import content, model, styles, utbyggnad  # noqa: E402
from rita_oversiktsplan.core.project import load_plan  # noqa: E402
from rita_oversiktsplan.core.utbyggnad import Stage  # noqa: E402
from rita_oversiktsplan.gui.assign_dialog import AssignDialog  # noqa: E402
from rita_oversiktsplan.gui.plan_info_dialog import PlanInfoDialog  # noqa: E402
from test_tools import ToolCase  # noqa: E402

STAGES = [Stage("Etapp 1", "2027–2035"), Stage("Etapp 2", "2035–2045"), Stage("Reserv")]
MVA = "innehall_op_markochvattenanvandning_polygon"


class StageTests(unittest.TestCase):
    def test_a_stage_is_its_name_and_period(self):
        self.assertEqual([s.label for s in STAGES], ["Etapp 1 (2027–2035)", "Etapp 2 (2035–2045)", "Reserv"])

    def test_the_stages_survive_the_metadata(self):
        self.assertEqual(utbyggnad.parse(utbyggnad.dump(STAGES)), STAGES)
        self.assertEqual(utbyggnad.parse(""), [])
        self.assertEqual(utbyggnad.parse("inte json"), [])

    def test_two_stages_cannot_have_the_same_text(self):
        with self.assertRaisesRegex(ValueError, "Etapp 1"):
            utbyggnad.check([Stage("Etapp 1"), Stage("Etapp 1")])

    def test_a_renamed_stage_is_found_by_its_place_in_the_old_list(self):
        new = [(1, Stage("Etapp 2", "2035–2040")), (0, STAGES[0]), (None, Stage("Etapp 3"))]
        self.assertEqual(utbyggnad.renames(STAGES, new), {"Etapp 2 (2035–2045)": "Etapp 2 (2035–2040)"})

    def test_new_land_use_is_stronger_and_existing_paler_than_the_colour(self):
        color = (255, 255, 206)
        self.assertLess(sum(styles.new_color(color)), sum(color))
        self.assertGreater(sum(styles.existing_color(color)), sum(color))


class PlanStageTests(ToolCase):
    def setUp(self):
        super().setUp()
        utbyggnad.write(self.group, STAGES)
        utbyggnad.refresh(self.group)

    def test_a_stage_has_no_symbol_of_its_own_but_makes_the_area_new(self):
        renderer = self.layers[MVA].renderer()
        self.assertIsInstance(renderer, QgsRuleBasedRenderer)
        bostad = next(r for r in renderer.rootRule().children() if r.label() == "Bostadsbebyggelse")
        labels = [c.label() for c in bostad.children()]
        self.assertEqual(labels, ["Utan användningsstatus", "Befintlig", "Utvecklad", "Ny"])
        self.assertFalse(any(s.label in labels for s in STAGES))
        self.assertIn("utbyggnadsordning", bostad.children()[3].filterExpression())

    def test_the_stage_is_written_under_the_name_in_the_map(self):
        labeling = self.layers[MVA].labeling()
        settings = labeling.settings()
        self.assertTrue(settings.isExpression)
        self.assertIn("utbyggnadsordning", settings.fieldName)

    def test_the_form_offers_the_stages(self):
        layer = self.layers[MVA]
        setup = layer.editorWidgetSetup(layer.fields().indexOf("utbyggnadsordning"))
        self.assertEqual(setup.type(), "ValueMap")
        labels = [list(entry.values())[0] for entry in setup.config()["map"]]
        self.assertIn("Etapp 1 (2027–2035)", labels)

    def test_a_renamed_stage_follows_into_the_content(self):
        self.assigned(values={"innehallstyp_varde": "Bostadsbebyggelse", "namn": "Norr",
                              "utbyggnadsordning": "Etapp 2 (2035–2045)"}).layer.commitChanges(False)
        new = [(0, STAGES[0]), (1, Stage("Etapp 2", "2035–2040")), (2, STAGES[2])]
        utbyggnad.write(self.group, [s for _, s in new])
        self.assertEqual(utbyggnad.rename_in_plan(self.group, utbyggnad.renames(STAGES, new)), 1)
        layer = self.layers[MVA]
        self.assertEqual(next(layer.getFeatures())["utbyggnadsordning"], "Etapp 2 (2035–2040)")

    def test_the_stages_are_there_when_the_plan_is_opened_again(self):
        self.assertEqual(utbyggnad.read(self.group), STAGES)
        project = QgsProject()
        self.addCleanup(project.clear)
        layers = load_plan(self.path, project)
        self.assertIsInstance(layers[MVA].renderer(), QgsRuleBasedRenderer)

    def test_without_stages_the_stage_is_free_text(self):
        utbyggnad.write(self.group, [])
        utbyggnad.refresh(self.group)
        layer = self.layers[MVA]
        self.assertNotEqual(layer.editorWidgetSetup(layer.fields().indexOf("utbyggnadsordning")).type(), "ValueMap")

    def test_the_style_reaches_geoserver_without_functions_in_the_filters(self):
        sld = self.layers[MVA].exportSldStyleV3(QgsSldExportContext()).toString()
        rules = re.sub(r"<se:TextSymbolizer>.*?</se:TextSymbolizer>", "", sld, flags=re.S)
        self.assertNotIn("<ogc:Function", rules)
        self.assertIn("utbyggnadsordning", rules)


class DialogTests(ToolCase):
    def test_the_tab_lists_moves_and_returns_the_stages(self):
        dialog = PlanInfoDialog(content.read_plan_info(self.group), [], stages=STAGES)
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(dialog.tabs.tabText(dialog.tabs.count() - 2), "Utbyggnadsordning")
        dialog.stage_table.setCurrentCell(1, 0)
        dialog.move_stage(-1)
        dialog.add_stage(Stage("Etapp 3"))
        self.assertEqual(dialog.stages(), [(1, STAGES[1]), (0, STAGES[0]), (2, STAGES[2]), (None, Stage("Etapp 3"))])

    def test_assigning_land_use_offers_the_plans_stages(self):
        lookups = {lookup.name: [] for lookup in model.LOOKUPS}
        lookups[model.LOOKUPS[0].name] = []
        lookups["utbyggnadsordning"] = [s.label for s in STAGES]
        dialog = AssignDialog("polygon", lookups)
        self.addCleanup(dialog.deleteLater)
        dialog.group.setCurrentIndex(dialog.group.findData("markochvattenanvandning"))
        texts = [dialog.utbyggnadsordning.itemText(i) for i in range(dialog.utbyggnadsordning.count())]
        self.assertEqual(texts, ["", *[s.label for s in STAGES]])
        dialog.utbyggnadsordning.setCurrentIndex(2)
        self.assertEqual(dialog.assignment().values["utbyggnadsordning"], "Etapp 2 (2035–2045)")


if __name__ == "__main__":
    unittest.main()
