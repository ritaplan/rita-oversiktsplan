"""Symbolhanteraren: planens egna symboler, sparade i planen som ändringar mot pluginets förval."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qgis_app import get_app  # noqa: E402

get_app()

from qgis.core import QgsSingleSymbolRenderer, QgsSldExportContext, QgsVectorLayer, QgsWkbTypes  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import QDialog  # noqa: E402

from rita_oversiktsplan.core import sld, styles, svg_symbols, symbol_settings, symbology  # noqa: E402
from rita_oversiktsplan.core.project import layer_in_group  # noqa: E402
from rita_oversiktsplan.core.styles import Overrides  # noqa: E402
from rita_oversiktsplan.gui.symbol_dialog import OWN_DASH, SymbolDialog  # noqa: E402
from test_tools import ToolCase  # noqa: E402

RI = "riksintressenop"
MVA = "markochvattenanvandning"
UI = "utvecklingsinriktning"
ICON = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        'viewBox="0 0 10 10" inkscape:version="1.3"><metadata>x</metadata>'
        '<circle cx="5" cy="5" r="4" fill="#000000" onclick="alert(1)"/>'
        '<path d="M3 5h4" stroke="#ffffff" fill="none" style="fill:#123456;stroke-width:1"/></svg>')
OWN = Overrides({RI: {"dash": "6;3", "shape": "star", "angle": 0, "width": 0.8}},
                {MVA: {"Bostadsbebyggelse": (200, 30, 30)}})


class SettingsTests(unittest.TestCase):
    def test_the_settings_survive_the_metadata(self):
        self.assertEqual(symbol_settings.parse(symbol_settings.dump(OWN)), OWN)

    def test_only_what_differs_from_the_defaults_is_kept(self):
        default = styles.default_group(RI)
        same = Overrides({RI: {"dash": default.dash, "width": default.width, "shape": default.shape,
                               "angle": default.angle, "band": True}},
                         {MVA: {"Bostadsbebyggelse": styles.default_style(MVA, "Bostadsbebyggelse").color}})
        self.assertTrue(symbol_settings.clean(same).is_empty())
        self.assertEqual(json.loads(symbol_settings.dump(same))["grupper"], {})

    def test_broken_or_unknown_settings_are_skipped_instead_of_stopping_the_map(self):
        text = json.dumps({"grupper": {RI: {"dash": "1;2;3", "width": 99, "shape": "pentagon", "hollow": "ja"},
                                       "okand_grupp": {"dash": "1;1"}},
                           "farger": {MVA: {"Jordbruk": "rött", "Skogsbruk": "#00ff00"}}})
        parsed = symbol_settings.parse(text)
        self.assertEqual(parsed.groups, {})
        self.assertEqual(parsed.colors, {MVA: {"Skogsbruk": (0, 255, 0)}})
        self.assertTrue(symbol_settings.parse("inte json").is_empty())
        self.assertTrue(symbol_settings.parse("").is_empty())

    def test_a_dash_is_an_even_number_of_lengths(self):
        self.assertTrue(symbol_settings.valid_dash(""))
        self.assertTrue(symbol_settings.valid_dash("3;1;1;1"))
        self.assertFalse(symbol_settings.valid_dash("3;1;1"))
        self.assertFalse(symbol_settings.valid_dash("3;0"))
        self.assertFalse(symbol_settings.valid_dash("3,1"))

    def test_only_web_safe_choices_are_offered(self):
        self.assertTrue(all(shape in styles.SLD_SHAPES for _, shape, _ in styles.SHAPES))
        self.assertTrue(all(symbol_settings.valid_dash(dash) for _, dash in styles.DASHES))

    def test_a_file_can_be_saved_and_read_in_another_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "symboler.json"
            symbol_settings.save_file(path, OWN)
            self.assertEqual(symbol_settings.load_file(path), OWN)
            other = Path(folder) / "annat.json"
            other.write_text('{"type": "FeatureCollection"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inte symbolinställningar"):
                symbol_settings.load_file(other)

    def test_the_settings_only_apply_inside_the_block(self):
        with styles.overridden(OWN):
            self.assertEqual(styles.group_for(RI).dash, "6;3")
            self.assertEqual(styles.group_for(RI).shape, "star")
            self.assertTrue(styles.group_for(RI).band)  # det som inte ändrats är som förut
            self.assertEqual(styles.style_for(MVA, "Bostadsbebyggelse").color, (200, 30, 30))
            self.assertTrue(styles.style_for(MVA, "Bostadsbebyggelse").filled)
        self.assertEqual(styles.group_for(RI), styles.default_group(RI))
        self.assertEqual(styles.style_for(MVA, "Bostadsbebyggelse"), styles.default_style(MVA, "Bostadsbebyggelse"))

    def test_the_band_can_be_turned_off_and_the_names_move_to_the_middle(self):
        with styles.overridden(Overrides({RI: {"band": False}})):
            group = styles.group_for(RI)
        self.assertEqual((group.band, group.names), (0.0, "center"))


def _symbols(layer):
    """Alla symboler i lagrets stil (kategorier eller regler), som kopior: kategorierna är tillfälliga objekt, och
    deras symboler försvinner med dem."""
    renderer = layer.renderer()
    if hasattr(renderer, "categories"):
        return {c.value(): c.symbol().clone() for c in renderer.categories()}
    found = {}

    def walk(rule, value=None):
        for child in rule.children():
            label = value or child.label()
            if child.symbol() is not None and label not in found:
                found[label] = child.symbol().clone()
            walk(child, label)
    walk(renderer.rootRule())
    return found


class PlanSymbolTests(ToolCase):
    def layer(self, name):
        return layer_in_group(self.group, name)

    def test_the_plan_keeps_its_own_symbols_and_the_map_is_redrawn(self):
        symbol_settings.write(self.group, OWN)
        symbol_settings.refresh(self.group)
        self.assertEqual(symbol_settings.read(self.group), OWN)
        land_use = _symbols(self.layer("innehall_op_markochvattenanvandning_polygon"))["Bostadsbebyggelse"]
        self.assertEqual(land_use.symbolLayer(0).color().getRgb()[:3], (200, 30, 30))
        line = next(iter(_symbols(self.layer("innehall_op_riksintressenop_line")).values()))
        self.assertEqual(line.symbolLayer(0).properties()["customdash"], "6;3")
        point = next(iter(_symbols(self.layer("innehall_op_riksintressenop_point")).values()))
        self.assertEqual(point.symbolLayer(0).properties()["name"], "star")

    def test_own_symbols_are_still_simple_symbols_for_geoserver(self):
        symbol_settings.write(self.group, Overrides({MVA: {"edge": True, "dash": "2;1", "fill_alpha": 128}}))
        symbol_settings.refresh(self.group)
        for layer in (self.layer("innehall_op_markochvattenanvandning_polygon"),
                      self.layer("innehall_op_riksintressenop_polygon")):
            for symbol in _symbols(layer).values():
                for i in range(symbol.symbolLayerCount()):
                    self.assertIn(symbol.symbolLayer(i).layerType(), symbology.SIMPLE_LAYER_TYPES)
        land_use = _symbols(self.layer("innehall_op_markochvattenanvandning_polygon"))["Bostadsbebyggelse"]
        self.assertEqual(land_use.symbolLayerCount(), 2)  # fyllning och kant
        self.assertEqual(land_use.symbolLayer(0).color().alpha(), 128)

    def test_the_development_scheme_and_own_points_are_drawn_and_written_for_geoserver(self):
        own = Overrides({UI: {"line_widths": [8.0, None, None]}, RI: {"svg": "ikon"}},
                        symbols={"ikon": svg_symbols.sanitize(ICON)})
        symbol_settings.write(self.group, own)
        symbol_settings.refresh(self.group)
        line = self.layer("innehall_op_utvecklingsinriktning_line")
        widths = {round(r.symbol().symbolLayer(0).width(), 2) for r in line.renderer().rootRule().descendants()
                  if r.symbol() is not None and r.symbol().symbolLayer(0).layerType() == "SimpleLine"}
        self.assertIn(8.0, widths)
        point = next(iter(_symbols(self.layer("innehall_op_riksintressenop_point")).values()))
        self.assertEqual(point.symbolLayer(0).layerType(), symbology.SVG_LAYER_TYPE)
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(type(self.plugin), "_ask_folder", return_value=folder), \
                mock.patch.object(type(self.plugin), "_info"):
            written = self.plugin.export_sld(self.group)
            images = [path for path in written if path.suffix == ".svg"]
            self.assertTrue(images)
            text = (Path(folder) / "innehall_op_riksintressenop_point.sld").read_text(encoding="utf-8")
            self.assertTrue(all(f'href="{path.name}"' in text or path.name not in text for path in images))
            self.assertTrue(any(f'href="{path.name}"' in text for path in images))

    def test_back_to_the_defaults_saves_nothing(self):
        symbol_settings.write(self.group, OWN)
        symbol_settings.write(self.group, Overrides())
        self.assertTrue(symbol_settings.read(self.group).is_empty())

    def test_the_toolbar_button_opens_the_dialog_and_saves_in_the_plan(self):
        def accept(dialog):
            dialog.set_overrides(OWN)
            return QDialog.DialogCode.Accepted
        with mock.patch.object(SymbolDialog, "exec", new=accept):
            self.plugin.open_symbols()
        self.assertEqual(symbol_settings.read(self.group), OWN)

    def test_cancel_changes_nothing(self):
        with mock.patch.object(SymbolDialog, "exec", new=lambda dialog: QDialog.DialogCode.Rejected):
            self.plugin.open_symbols()
        self.assertTrue(symbol_settings.read(self.group).is_empty())


class DialogTests(unittest.TestCase):
    def setUp(self):
        self.dialog = SymbolDialog({RI: ["Naturvård", "Friluftsliv"], MVA: ["Bostadsbebyggelse", "Jordbruk"]})
        self.addCleanup(self.dialog.deleteLater)

    def test_nothing_changed_means_no_settings(self):
        for key in (RI, MVA):
            self.dialog.select(key)
        self.assertTrue(self.dialog.overrides().is_empty())

    def test_the_group_and_the_value_can_be_changed_and_reset(self):
        self.dialog.select(RI)
        self.dialog.dash.setCurrentIndex(self.dialog.dash.findData("6;3"))
        self.dialog.shape.setCurrentIndex(self.dialog.shape.findText("Stjärna"))
        self.assertEqual(self.dialog.overrides().groups[RI], {"dash": "6;3", "shape": "star", "angle": 0})
        self.dialog.select(MVA, "Jordbruk")
        self.dialog.color.setColor(QColor(10, 20, 30))
        self.assertEqual(self.dialog.overrides().colors, {MVA: {"Jordbruk": (10, 20, 30)}})
        self.dialog.select(RI)
        self.dialog.reset_group.click()
        self.assertNotIn(RI, self.dialog.overrides().groups)
        self.assertEqual(self.dialog.dash.currentData(), styles.default_group(RI).dash)

    def test_an_own_dash_must_be_valid(self):
        self.dialog.select(RI)
        self.dialog.dash.setCurrentIndex(self.dialog.dash.findText(OWN_DASH))
        self.dialog.own_dash.setText("4;1;1")
        self.assertNotIn(RI, self.dialog.overrides().groups)
        self.dialog.own_dash.setText("4;1;1;1")
        self.assertEqual(self.dialog.overrides().groups[RI]["dash"], "4;1;1;1")

    def test_land_use_gets_an_edge_and_coverage_but_no_band(self):
        self.dialog.select(MVA)
        self.assertFalse(self.dialog.band.isVisibleTo(self.dialog))
        self.assertEqual(self.dialog.fill.value(), 80)
        self.dialog.edge.setChecked(True)
        self.dialog.fill.setValue(60)
        self.assertEqual(self.dialog.overrides().groups[MVA], {"edge": True, "fill_alpha": 153})

    def test_the_development_scheme_and_arrows_can_be_set(self):
        dialog = SymbolDialog({UI: ["Kommunikation", "Bebyggelsestruktur"]})
        self.addCleanup(dialog.deleteLater)
        dialog.select(UI)
        self.assertFalse(dialog.group_box.isVisibleTo(dialog))
        self.assertTrue(dialog.development_box.isVisibleTo(dialog))
        dialog.level_spins["line_widths"][0].setValue(7.0)
        dialog.soft_edge.setChecked(False)
        dialog.select(UI, "Kommunikation")
        dialog.arrows.setCurrentIndex(dialog.arrows.findData(styles.NONE))
        self.assertEqual(dialog.overrides().groups[UI], {"line_widths": [7.0, None, None], "soft_edge": False,
                                                         "arrows": {"Kommunikation": "none"}})
        dialog.reset_development.click()
        self.assertTrue(dialog.overrides().is_empty())

    def test_an_own_point_symbol_is_checked_and_chosen(self):
        with tempfile.TemporaryDirectory() as folder:
            good, bad = Path(folder) / "min ikon.svg", Path(folder) / "text.svg"
            good.write_text(ICON, encoding="utf-8")
            bad.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><text>A</text></svg>',
                           encoding="utf-8")
            self.dialog.select(RI)
            with mock.patch("rita_oversiktsplan.gui.symbol_dialog.QMessageBox.warning") as warning:
                self.assertIsNone(self.dialog.add_svg(str(bad)))
            self.assertIn("konturer", warning.call_args.args[2])
            self.assertEqual(self.dialog.add_svg(str(good)), "min ikon")
        overrides = self.dialog.overrides()
        self.assertEqual(overrides.groups[RI], {"svg": "min ikon"})
        self.assertEqual(list(overrides.symbols), ["min ikon"])
        self.assertFalse(self.dialog.shape.isEnabled())
        self.dialog.svg.setCurrentIndex(0)
        self.assertTrue(self.dialog.overrides().is_empty())

    def test_the_point_size_is_only_kept_when_changed(self):
        self.dialog.select(RI)
        self.dialog.width.setValue(0.8)
        self.assertNotIn("point_size", self.dialog.overrides().groups[RI])
        self.dialog.point_size.setValue(5.0)
        self.assertEqual(self.dialog.overrides().groups[RI]["point_size"], 5.0)

    def test_the_settings_shown_are_the_plans(self):
        dialog = SymbolDialog({RI: ["Naturvård"]}, OWN)
        self.addCleanup(dialog.deleteLater)
        dialog.select(RI, "Naturvård")
        self.assertEqual(dialog.dash.currentData(), "6;3")
        self.assertAlmostEqual(dialog.width.value(), 0.8)
        self.assertEqual(dialog.overrides(), OWN)


class SvgTests(unittest.TestCase):
    def test_a_simple_symbol_is_cleaned_of_program_extras(self):
        cleaned = svg_symbols.sanitize(ICON)
        self.assertNotIn("inkscape", cleaned)
        self.assertNotIn("metadata", cleaned)
        self.assertNotIn("onclick", cleaned)
        self.assertIn("circle", cleaned)

    def test_what_does_not_work_in_web_maps_is_refused_with_a_reason(self):
        for inner, reason in (('<text x="1" y="5">A</text>', "konturer"),
                              ('<image href="bild.png" width="5" height="5"/>', "bild"),
                              ('<script>alert(1)</script>', "skript"),
                              ('<style>circle{fill:red}</style>', "CSS"),
                              ('<use href="andra.svg#a"/>', "annan fil"),
                              ('<rect width="5" height="5" fill="url(http://x/y)"/>', "annan fil")):
            with self.subTest(inner=inner), self.assertRaisesRegex(ValueError, reason):
                svg_symbols.sanitize(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">{inner}</svg>')
        with self.assertRaisesRegex(ValueError, "DOCTYPE"):
            svg_symbols.sanitize('<!DOCTYPE svg [<!ENTITY a "b">]><svg xmlns="http://www.w3.org/2000/svg"/>')
        with self.assertRaisesRegex(ValueError, "inte en SVG"):
            svg_symbols.sanitize("<html/>")

    def test_recoloring_keeps_white_and_transparent(self):
        colored = svg_symbols.recolor(svg_symbols.sanitize(ICON), (200, 30, 30))
        self.assertIn('fill="#c81e1e"', colored)
        self.assertIn('stroke="#ffffff"', colored)
        self.assertIn('fill="none"', colored)
        self.assertIn("fill:#c81e1e", colored)

    def test_a_symbol_follows_the_plan_settings_and_unused_ones_are_dropped(self):
        overrides = Overrides({RI: {"svg": "ikon"}})
        name = symbol_settings.add_symbol(overrides, "ikon.svg", ICON)
        self.assertEqual(name, "ikon")
        self.assertEqual(symbol_settings.add_symbol(overrides, "kopia.svg", ICON), "ikon")  # samma bild, samma namn
        symbol_settings.add_symbol(overrides, "annan.svg", ICON.replace('r="4"', 'r="3"'))
        parsed = symbol_settings.parse(symbol_settings.dump(overrides))
        self.assertEqual(list(parsed.symbols), ["ikon"])
        self.assertEqual(parsed.groups[RI], {"svg": "ikon"})
        self.assertNotIn("svg", symbol_settings.clean(Overrides({RI: {"svg": "saknas"}})).groups.get(RI, {}))

    def test_qgis_embeds_the_symbol_and_geoserver_gets_a_file_instead(self):
        layer = QgsVectorLayer("Point?crs=EPSG:3006", "p", "memory")
        with styles.overridden(Overrides({RI: {"svg": "ikon"}}, symbols={"ikon": svg_symbols.sanitize(ICON)})):
            marker = symbology.symbol(styles.style_for(RI, "Friluftsliv") or symbology.FALLBACK, styles.group_for(RI),
                                      QgsWkbTypes.GeometryType.PointGeometry)
        self.assertEqual(marker.symbolLayer(0).layerType(), symbology.SVG_LAYER_TYPE)
        layer.setRenderer(QgsSingleSymbolRenderer(marker))
        files = {}
        text = sld.for_geoserver(layer.exportSldStyleV3(QgsSldExportContext()).toString(), files=files)
        (name, data), = files.items()
        self.assertRegex(name, r"^rita_[0-9a-f]{12}\.svg$")
        self.assertIn(f'href="{name}"', text)
        self.assertNotIn("base64:", text)
        self.assertEqual(text.count("ExternalGraphic>"), 2)  # en ExternalGraphic (start och slut)
        self.assertIn("WellKnownName", text)  # reserven för klienter utan SVG
        self.assertIn(b"circle", data)


class DevelopmentTests(unittest.TestCase):
    def test_only_changes_to_the_scheme_are_kept(self):
        default = styles.default_development()
        changes = {"line_widths": [6.0, default.levels[1].line_width, 1.0], "band_alpha": default.band_alpha,
                   "soft_edge": False, "dash": "2;1", "arrows": {"Kommunikation": styles.NONE,
                                                                  "Bebyggelsestruktur": styles.END},
                   "arrow_factor": 9, "zoom_factor": 0.6}
        self.assertEqual(symbol_settings.clean_group(UI, changes),
                         {"line_widths": [6.0, None, 1.0], "soft_edge": False, "dash": "2;1",
                          "arrows": {"Kommunikation": "none"}, "zoom_factor": 0.6})

    def test_the_scheme_follows_the_plan(self):
        with styles.overridden(Overrides({UI: {"line_widths": [6.0, None, None], "arrows": {"Kommunikation": "none"},
                                               "zoom_factor": 0.6}})):
            scheme = styles.development()
            self.assertEqual(styles.default_arrows("Kommunikation"), (False, False))
        self.assertEqual([level.line_width for level in scheme.levels], [6.0, 3.4, 2.0])
        self.assertEqual(scheme.zoom_factor, 0.6)
        self.assertEqual(styles.development(), styles.default_development())
        self.assertEqual(styles.default_arrows("Kommunikation"), (True, False))

    def test_a_theme_without_arrows_gets_none_unless_chosen_for_the_line(self):
        end = symbology.arrow_filter(True, styles.NONE)
        self.assertNotIn("IS NULL", end)
        self.assertIn("IS NULL", symbology.arrow_filter(True, styles.END))
        self.assertIn("IS NULL", symbology.arrow_filter(False, styles.BOTH))

    def test_bands_can_be_dashed_and_areas_get_a_simple_edge(self):
        style = styles.Style((200, 100, 0))
        with styles.overridden(Overrides({UI: {"dash": "2;1", "soft_edge": False}})):
            scheme = styles.development()
            band = symbology.development_symbol(style, scheme.levels[0], QgsWkbTypes.GeometryType.LineGeometry)
            area = symbology.development_symbol(style, scheme.levels[0], QgsWkbTypes.GeometryType.PolygonGeometry)
        self.assertEqual(band.symbolLayer(0).properties()["customdash"], "10;5")  # skalat med bandets bredd 5 mm
        self.assertEqual(area.symbolLayerCount(), 2)


if __name__ == "__main__":
    unittest.main()
