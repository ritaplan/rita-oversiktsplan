"""Ångra och Gör om tar en hel åtgärd i alla lager den ändrade (core.undo, gui.undo_actions)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_tools import LAND_USE, OTHER, RISK, SQUARE, ToolCase  # noqa: E402

from qgis.core import QgsFeature, QgsGeometry, QgsProject  # noqa: E402
from qgis.gui import QgsMapToolDigitizeFeature  # noqa: E402
from qgis.PyQt.QtCore import QCoreApplication  # noqa: E402
from qgis.PyQt.QtGui import QKeySequence, QShortcutEvent  # noqa: E402
from qgis.PyQt.QtWidgets import QAction  # noqa: E402

from rita_oversiktsplan.core import content, geopackage, relations  # noqa: E402
from rita_oversiktsplan.core.project import draft_layers, load_plan, plan_groups  # noqa: E402

HOUSING = content.Assignment(LAND_USE, {"innehallstyp_varde": "Bostadsbebyggelse"})


def pump():
    for _ in range(4):
        QCoreApplication.processEvents()


class UndoCase(ToolCase):
    def setUp(self):
        super().setUp()
        self.undo = self.plugin.undo_actions
        self.plugin.start_editing()
        pump()

    def draw(self, wkt=SQUARE, group=None):
        layer = draft_layers(group or self.group)["polygon"]
        feature = QgsFeature(layer.fields())
        feature.setGeometry(QgsGeometry.fromWkt(wkt))
        self.assertTrue(layer.addFeature(feature))
        pump()
        return content.Candidate(layer, feature.id(), "polygon", None)

    def assign(self, candidate, assignment=HOUSING):
        layer, fid = content.assign(self.group, candidate, assignment)
        pump()
        return content.Candidate(layer, fid, "polygon", assignment.category)


class UndoTests(UndoCase):
    def test_nothing_to_undo_from_the_start(self):
        self.assertFalse(self.undo.act_undo.isEnabled())
        self.assertFalse(self.undo.act_redo.isEnabled())
        self.assertFalse(self.undo.undo())

    def test_an_assignment_is_undone_in_both_layers(self):
        drawn = self.draw()
        done = self.assign(drawn)
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (0, 1))
        self.assertTrue(self.undo.undo())
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (1, 0), "ytan är åter i Att tilldela")
        self.assertTrue(self.undo.redo())
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (0, 1))
        self.assertTrue(self.undo.undo())
        self.assertTrue(self.undo.undo())
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (0, 0))
        self.assertFalse(self.undo.act_undo.isEnabled())

    def test_changing_group_is_undone_with_all_values(self):
        first = self.assign(self.draw(), content.Assignment(LAND_USE, {"innehallstyp_varde": "Bostadsbebyggelse",
                                                                      "namn": "Norr"}))
        before = first.layer.getFeature(first.fid).attributes()
        second = self.assign(first, content.Assignment(RISK, {"innehallstyp_varde": "Översvämning"}))
        self.assertEqual(first.layer.featureCount(), 0)
        self.undo.undo()
        self.assertEqual(second.layer.featureCount(), 0)
        self.assertEqual(next(first.layer.getFeatures()).attributes(), before)

    def test_a_new_change_clears_redo(self):
        self.draw()
        self.undo.undo()
        self.assertTrue(self.undo.act_redo.isEnabled())
        self.draw(OTHER)
        self.assertFalse(self.undo.act_redo.isEnabled())
        self.assertEqual(draft_layers(self.group)["polygon"].featureCount(), 1)

    def test_saving_ends_the_history(self):
        self.draw()
        self.plugin.save_all()
        pump()
        self.assertFalse(self.undo.act_undo.isEnabled())

    def test_saving_a_table_that_is_not_part_of_a_step_keeps_it(self):
        self.draw()
        table = self.layers[relations.TABLE]
        feature = QgsFeature(table.fields())
        table.addFeature(feature)
        pump()
        self.assertTrue(self.undo.undo())
        self.assertEqual(table.featureCount(), 0)
        self.assertEqual(draft_layers(self.group)["polygon"].featureCount(), 1)

    def test_the_message_while_drawing(self):
        self.draw()
        tool = mock.Mock(spec=QgsMapToolDigitizeFeature)
        tool.size.return_value = 2
        with mock.patch.object(self.iface.canvas, "mapTool", return_value=tool):
            self.assertFalse(self.undo.undo())
        self.assertEqual(draft_layers(self.group)["polygon"].featureCount(), 1)


class NativeUndoTests(UndoCase):
    """QGIS egen Ångra gäller ett lager: resten av åtgärden följer med."""

    def test_native_undo_in_the_content_layer_brings_the_area_back(self):
        drawn = self.draw()
        done = self.assign(drawn)
        done.layer.undoStack().undo()
        pump()
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (1, 0))
        done.layer.undoStack().redo()
        pump()
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (0, 1))

    def test_native_undo_in_the_draft_layer_does_not_leave_a_double(self):
        drawn = self.draw()
        done = self.assign(drawn)
        drawn.layer.undoStack().undo()
        pump()
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (1, 0))

    def test_a_new_change_after_undo_is_not_taken_for_redo(self):
        drawn = self.draw()
        done = self.assign(drawn)
        self.undo.undo()
        new = QgsFeature(done.layer.fields())
        new.setGeometry(QgsGeometry.fromWkt(OTHER))
        done.layer.addFeature(new)
        pump()
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (1, 1), "den ritade ytan är kvar")
        self.assertTrue(self.undo.undo())
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (1, 0))

    def test_an_older_step_undone_alone_forgets_the_history(self):
        drawn = self.draw()
        done = self.assign(drawn)
        line = draft_layers(self.group)["line"]
        feature = QgsFeature(line.fields())
        feature.setGeometry(QgsGeometry.fromWkt("LINESTRING(0 0, 5 5)"))
        line.addFeature(feature)
        pump()
        done.layer.undoStack().undo()
        pump()
        self.assertFalse(self.undo.act_undo.isEnabled())
        self.assertEqual(line.featureCount(), 1, "det senare steget rörs inte")

    def test_the_qgis_shortcut_undoes_the_whole_step(self):
        self.plugin.unload()
        native = QAction("Undo", self.iface.window)
        native.setObjectName("mActionUndo")
        triggered = mock.Mock()
        native.triggered.connect(triggered)
        self.plugin.actions = []
        self.plugin.initGui()
        self.undo = self.plugin.undo_actions
        drawn = self.draw()
        done = self.assign(drawn)
        event = QShortcutEvent(QKeySequence("Ctrl+Z"), 1, False)
        self.iface.active = drawn.layer
        QCoreApplication.sendEvent(native, event)
        self.assertEqual((drawn.layer.featureCount(), done.layer.featureCount()), (1, 0))
        triggered.assert_not_called()
        self.iface.active = None  # ett lager utanför planen: QGIS egen ångra
        QCoreApplication.sendEvent(native, QShortcutEvent(QKeySequence("Ctrl+Z"), 1, False))
        self.assertEqual(drawn.layer.featureCount(), 1)


class TwoPlansTests(UndoCase):
    def test_each_plan_has_its_own_history(self):
        other = geopackage.create_geopackage(Path(self.tmp.name) / "annan.gpkg",
                                             geopackage.NewPlan("0484", "Eskilstuna", "Annan", __import__("datetime").date(2027, 1, 1)))
        layers = load_plan(other, QgsProject.instance())
        self.addCleanup(lambda: [layer.rollBack() for layer in layers.values() if layer.isEditable()])
        second = next(g for g in plan_groups(QgsProject.instance()) if g is not self.group and g != self.group)
        pump()
        mine = draft_layers(self.group)["polygon"]
        theirs = draft_layers(second)["polygon"]
        theirs.startEditing()
        self.iface.active = mine
        self.draw()
        self.iface.active = theirs
        self.draw(OTHER, second)
        self.iface.active = mine
        self.assertTrue(self.undo.undo())
        self.assertEqual((mine.featureCount(), theirs.featureCount()), (0, 1))


if __name__ == "__main__":
    unittest.main()
