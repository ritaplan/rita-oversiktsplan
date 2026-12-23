"""Panelerna Kontrollera planen och Planens innehåll, statusraden, kortkommandona, snappningen och det snabbare Tilldela
innehåll (sök, senaste valet och flera objekt på en gång)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_tools import LAND_USE, OTHER, RISK, SQUARE, ToolCase  # noqa: E402

from qgis.core import Qgis, QgsFeature, QgsGeometry, QgsPointXY, QgsProject  # noqa: E402
from qgis.gui import QgsShortcutsManager  # noqa: E402
from qgis.PyQt.QtCore import QEvent, Qt  # noqa: E402
from qgis.PyQt.QtGui import QKeyEvent  # noqa: E402
from qgis.PyQt.QtTest import QTest  # noqa: E402
from qgis.PyQt.QtWidgets import QMessageBox  # noqa: E402

from rita_oversiktsplan.core import content, model, overview  # noqa: E402
from rita_oversiktsplan.core.project import draft_layers, plan_storage  # noqa: E402
from rita_oversiktsplan.gui.assign_dialog import AssignDialog  # noqa: E402
from rita_oversiktsplan.gui.export_dialog import ExportDialog  # noqa: E402

THIRD = "MULTIPOLYGON(((400 0, 500 0, 500 100, 400 100, 400 0)))"


def pump(ms=250):
    QTest.qWait(ms)


class PanelCase(ToolCase):
    def setUp(self):
        super().setUp()
        self.iface.window.show()

    def edit(self):
        self.plugin.start_editing()
        pump()

    def draw(self, *shapes):
        layer = draft_layers(self.group)["polygon"]
        fids = []
        for wkt in shapes:
            feature = QgsFeature(layer.fields())
            feature.setGeometry(QgsGeometry.fromWkt(wkt))
            self.assertTrue(layer.addFeature(feature))
            fids.append(feature.id())
        pump()
        return layer, fids

    def stop(self):
        with mock.patch.object(type(self.plugin), "_ask_save", return_value=QMessageBox.StandardButton.Save):
            self.assertTrue(self.plugin.stop_editing())
        pump()

    def land_use(self):
        return self.layers["innehall_op_markochvattenanvandning_polygon"]


class CheckPanelTests(PanelCase):
    def next_area(self, panel):
        """Visa nästa tills ytan är markerad: de första raderna gäller själva planen."""
        for _ in range(panel.list.count()):
            panel.btn_next.click()
            if self.land_use().selectedFeatureCount():
                return
        self.fail("Visa nästa kom aldrig till ytan")

    def test_the_check_is_a_panel_that_follows_the_editing(self):
        self.edit()
        self.assigned()
        pump()
        self.plugin.toolbar.act_validate.trigger()
        pump()
        panel = self.plugin.check_panel
        self.assertEqual(self.iface.docks, [self.plugin.check_dock])
        self.assertRegex(panel.summary.text(), r"^\d+ fel, \d+ varning")
        self.assertEqual(panel.btn_again.text(), "Kontrollera igen")
        self.next_area(panel)
        self.assertEqual(panel.btn_again.text(), "Kontrollera igen", "att visa en rad ändrar inte planen")
        self.draw(OTHER)
        self.assertIn("planen har ändrats", panel.btn_again.text())
        self.stop()
        self.assertEqual(panel.btn_again.text(), "Kontrollera igen")
        self.assertTrue(all(p.fid > 0 for p in panel.issues if p.fid is not None), "objektens nya id efter sparandet")
        self.next_area(panel)

    def test_the_export_dialog_closes_and_opens_the_panel(self):
        self.assigned()

        def exec_(dialog):
            self.assertFalse(dialog.check_button.isHidden())
            dialog.check_button.click()

        with mock.patch.object(ExportDialog, "exec", exec_):
            self.plugin.export_plan()
        self.assertTrue(self.plugin.check_dock.isVisible())

    def test_a_closed_plan_leaves_an_empty_check(self):
        self.plugin.open_check()
        self.layers = {}
        QgsProject.instance().clear()
        self.plugin.check_panel.reload()
        self.assertEqual(self.plugin.check_panel.list.count(), 0)

    def test_the_panels_are_removed_with_the_plugin(self):
        self.plugin.open_check()
        self.plugin.open_overview()
        self.assertEqual(len(self.iface.docks), 2)
        self.plugin.unload()
        self.assertEqual(self.iface.docks, [])
        self.plugin.initGui()  # addCleanup stänger av en gång till


class OverviewTests(PanelCase):
    def test_one_row_per_type_with_the_names_and_where_they_are(self):
        self.assigned()
        self.assigned(OTHER, values={"innehallstyp_varde": "Bostadsbebyggelse", "namn": "Söder"})
        self.assigned(THIRD, RISK, {"innehallstyp_varde": "Översvämning"})
        self.draw(SQUARE)
        rows = {(e.group, e.name): e for e in overview.read(self.group)}
        self.assertEqual(next(iter(rows))[0], overview.UNASSIGNED, "det som återstår kommer först")
        housing = rows[(LAND_USE.alias, "Bostadsbebyggelse")]
        self.assertEqual((housing.count, housing.detail), (2, "Norr, Söder"))
        self.assertEqual(rows[(RISK.alias, "Översvämning")].count, 1)
        self.assertEqual(self.plugin.show_content(housing.key), 2)
        self.assertEqual(self.land_use().selectedFeatureCount(), 2)
        self.assertTrue(self.iface.canvas.extent().contains(QgsPointXY(150, 50)))

    def test_the_panel_follows_the_plan(self):
        self.edit()
        self.plugin.open_overview()
        pump()
        panel = self.plugin.overview_panel
        self.assertEqual(panel.entries, [])
        self.assertIn("inget innehåll", panel.summary.text())
        self.draw(SQUARE)
        pump(500)
        self.assertEqual([e.group for e in panel.entries], [overview.UNASSIGNED])


class HelpTests(PanelCase):
    def test_the_status_bar_says_what_remains(self):
        pump()
        self.assertIn("Plangeometri saknas", self.plugin.status_text)
        self.assertIn("Planhändelse saknas", self.plugin.status_text)
        self.edit()
        self.draw(SQUARE, OTHER)
        self.assertIn("2 att tilldela", self.plugin.status_text)
        self.iface.status.showMessage.assert_called_with(self.plugin.status_text, 0)
        self.plugin.undo_actions.undo()
        pump()
        self.assertNotIn("att tilldela", self.plugin.status_text)

    def test_grey_buttons_say_why(self):
        toolbar = self.plugin.toolbar
        self.assertIn("pennan", toolbar.act_assign.toolTip())
        self.edit()
        self.assertIn("klicka på en ritad yta", toolbar.act_assign.toolTip())
        self.assertIn("pågår redan", toolbar.act_start.toolTip())
        self.layers = {}
        QgsProject.instance().clear()
        pump()
        self.assertIn("Öppna eller skapa", toolbar.act_assign.toolTip())

    def test_the_tip_of_hide_labels_survives_a_refresh(self):
        button = self.plugin.toolbar.act_hide_labels
        button.setChecked(True)
        self.plugin.refresh_tools()
        self.assertIn("Texterna är dolda", button.toolTip())

    def test_snapping_is_turned_on_but_the_users_own_settings_are_left_alone(self):
        project = QgsProject.instance()
        self.assertFalse(project.snappingConfig().enabled())
        self.edit()
        config = project.snappingConfig()
        self.assertTrue(config.enabled())
        self.assertEqual(config.mode(), Qgis.SnappingMode.AllLayers)
        config.setTolerance(3)
        project.setSnappingConfig(config)
        self.stop()
        self.edit()
        self.assertEqual(project.snappingConfig().tolerance(), 3)

    def test_every_button_can_get_a_shortcut_and_none_is_chosen(self):
        toolbar = self.plugin.toolbar
        manager = QgsShortcutsManager(None, "/rita_oversiktsplan_test_shortcuts/")
        proxies = toolbar.register_shortcuts(self.iface.window, manager)
        names = [p.text() for p in proxies]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), len([a for a in toolbar.actions() if not a.isSeparator()]))
        self.assertIn("Rita Översiktsplan: Tilldela innehåll", names)
        self.assertTrue(all(p.shortcut().isEmpty() for p in proxies))
        self.edit()
        next(p for p in proxies if p.text().endswith("Tilldela innehåll")).trigger()
        self.assertTrue(toolbar.act_assign.isChecked())
        toolbar.unregister_shortcuts()
        self.assertEqual([a for a in manager.listActions() if a.text().startswith("Rita Översiktsplan")], [])


class FastAssignTests(PanelCase):
    def dialog(self, **kwargs):
        lookups = {lookup.name: plan_storage(self.group).read_lookup(lookup) for lookup in model.LOOKUPS}
        dialog = AssignDialog("polygon", lookups, **kwargs)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def press_enter(self, dialog):
        dialog.search.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))

    def test_the_search_finds_a_type_in_any_group_and_enter_picks_it(self):
        dialog = self.dialog()
        self.assertEqual(dialog.find_types("bostadsbeb")[0][1], (LAND_USE.key, "Bostadsbebyggelse"))
        self.assertTrue(dialog.find_types("BEBYGGELSE bostad"), "orden i vilken ordning som helst")
        self.assertEqual(dialog.find_types("xyzzy"), [])
        dialog.search.setText("översväm")
        dialog.search.update_hits("översväm")
        self.press_enter(dialog)
        self.assertEqual((dialog.category(), dialog.value.currentText()), (RISK, "Risk för översvämning"))
        self.assertEqual(dialog.search.text(), "")
        self.assertFalse(dialog.result(), "dialogen är kvar: Retur valde, men tilldelade inte")

    def test_a_search_without_hits_changes_nothing(self):
        dialog = self.dialog()
        before = dialog.assignment()
        dialog.search.setText("xyzzy")
        dialog.search.update_hits("xyzzy")
        self.press_enter(dialog)
        self.assertEqual(dialog.assignment(), before)

    def assign(self, layer, fid, fill=lambda dialog: None):
        seen = []

        def exec_(dialog):
            seen.append(dialog)
            fill(dialog)
            return True

        with mock.patch.object(AssignDialog, "exec", exec_):
            self.assertTrue(self.plugin.assign(self.group, content.Candidate(
                layer, fid, "polygon", None if layer.name().startswith("Otilldelad") else LAND_USE)))
        pump()
        return seen[0]

    @staticmethod
    def housing(dialog):
        dialog.group.setCurrentIndex(dialog.group.findData(LAND_USE.key))
        dialog.value.setCurrentText("Bostadsbebyggelse")
        dialog.namn.setText("Norr")

    def test_the_last_choice_is_preselected_but_not_the_name(self):
        self.edit()
        layer, (first, second) = self.draw(SQUARE, OTHER)
        self.assign(layer, first, self.housing)
        dialog = self.assign(layer, second)
        self.assertEqual((dialog.category(), dialog.value.currentText(), dialog.namn.text()),
                         (LAND_USE, "Bostadsbebyggelse", ""))
        self.assertTrue(dialog.chk_all.isHidden(), "inget annat är markerat")

    def test_all_selected_areas_get_the_same_content_in_one_undo_step(self):
        self.edit()
        layer, fids = self.draw(SQUARE, OTHER, THIRD)
        layer.selectByIds(fids[:2])
        self.assign(layer, fids[0], self.housing)
        self.assertEqual((layer.featureCount(), self.land_use().featureCount()), (1, 2))
        self.assertEqual({f["namn"] for f in self.land_use().getFeatures()}, {"Norr"})
        self.plugin.undo_actions.undo()
        self.assertEqual((layer.featureCount(), self.land_use().featureCount()), (3, 0))

    def test_the_others_are_left_alone_when_the_box_is_cleared_or_the_click_is_outside_the_selection(self):
        self.edit()
        layer, fids = self.draw(SQUARE, OTHER, THIRD)
        layer.selectByIds(fids[:2])
        self.assign(layer, fids[2], self.housing)
        self.assertEqual(self.land_use().featureCount(), 1)
        self.assign(layer, fids[0], lambda d: (self.housing(d), d.chk_all.setChecked(False)))
        self.assertEqual((layer.featureCount(), self.land_use().featureCount()), (1, 2))

    def test_changing_type_on_several_keeps_their_own_names(self):
        self.edit()
        first = self.assigned()
        second = self.assigned(OTHER, values={"innehallstyp_varde": "Bostadsbebyggelse", "namn": "Söder"})
        layer = first.layer
        layer.startEditing()
        layer.selectByIds([first.fid, second.fid])
        self.assign(layer, first.fid, lambda d: d.value.setCurrentIndex(d.value.currentIndex() + 1))
        rows = list(layer.getFeatures())
        self.assertEqual({f["namn"] for f in rows}, {"Norr", "Söder"})
        self.assertEqual(len({f["innehallstyp_varde"] for f in rows}), 1)
        self.assertNotEqual(rows[0]["innehallstyp_varde"], "Bostadsbebyggelse")


if __name__ == "__main__":
    unittest.main()
