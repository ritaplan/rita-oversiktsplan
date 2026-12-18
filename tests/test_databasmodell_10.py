"""Boverkets databasmodell 1.0 (pluginets schema 6): fältet användningsstatus i mark- och vattenanvändning och
utvecklingsinriktning (Lantmäteriets specifikation 1.0). En plan från schema 5 får fältet när den öppnas men behåller
sin katalogversion; fältet följer med i exporten och går att fylla i när innehållet tilldelas."""
import datetime
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qgis_app import get_app  # noqa: E402

get_app()

from osgeo import ogr  # noqa: E402
from qgis.core import (QgsExpression, QgsExpressionContext, QgsFeature, QgsProject,  # noqa: E402
                       QgsSldExportContext)

from rita_oversiktsplan.core import export_lm, geopackage, model, opkatalog, storage, styles  # noqa: E402
from rita_oversiktsplan.core.project import active_plan_group, load_plan  # noqa: E402
from rita_oversiktsplan.core.symbology import STATUS_LABELS  # noqa: E402
from rita_oversiktsplan.gui.assign_dialog import AssignDialog  # noqa: E402

PLAN = geopackage.NewPlan("0484", "Eskilstuna", "ÖP 2040", datetime.date(2027, 1, 1))
MVA = "innehall_op_markochvattenanvandning_polygon"
STATUS_LAYERS = [d.name for d in model.CONTENT_LAYERS if d.category.key in model.STATUS_CATEGORIES]


def make_schema5(path: Path) -> None:
    """Gör en ny plan till en plan från schema 5 (som 0.1.15–0.1.39 skapade den): utan användningsstatus, med
    databasmodell 0.4 och ÖP-katalogen 2.3, och med ett innehåll."""
    ds = ogr.Open(str(path), 1)
    try:
        for table in STATUS_LAYERS:
            layer = ds.GetLayerByName(table)
            layer.DeleteField(layer.GetLayerDefn().GetFieldIndex(model.STATUS_FIELD))
        plan = ds.GetLayerByName("oversiktsplan").GetNextFeature()["objektidentitet"]
        for statement in (
                f'INSERT INTO "{MVA}" (objektidentitet, innehallstyp_varde, namn, planhandelse_varde, under_ersattning, '
                f"illustrativa_granser, oversiktsplan) VALUES ('0b5f8a4e-1111-4222-8333-944455556666', "
                f"'Bostadsbebyggelse', 'Norr', 'Samrådsunderlag färdigställt', 0, 1, '{plan}')",
                "UPDATE innehall_op_markochvattenanvandning_lookup SET version_opkatalogen = '2.3'",
                f"UPDATE {model.META_TABLE} SET value = '5' WHERE key = 'schema_version'",
                f"UPDATE {model.META_TABLE} SET value = '0.4' WHERE key = 'databasmodell'",
                f"UPDATE {model.META_TABLE} SET value = 'test 4' WHERE key = 'spec_version'",
                f"UPDATE {model.META_TABLE} SET value = '2.3' WHERE key = 'opkatalog_version'"):
            ds.ExecuteSQL(statement)
    finally:
        ds = None


class ModelTests(unittest.TestCase):
    def test_only_land_use_and_development_have_the_status_right_after_the_vertical_limit(self):
        for layer_def in model.CONTENT_LAYERS:
            names = [f.name for f in layer_def.fields]
            if layer_def.name in STATUS_LAYERS:
                self.assertEqual(names[names.index("vertikal_avgransning") + 1], model.STATUS_FIELD, layer_def.name)
            else:
                self.assertNotIn(model.STATUS_FIELD, names, layer_def.name)
        self.assertEqual(len(STATUS_LAYERS), 6)

    def test_the_versions_follow_boverket_and_lantmateriet(self):
        self.assertEqual((model.DATABASMODELL, model.SPEC_VERSION, model.SCHEMA_VERSION), ("1.0", "1.0", 6))
        self.assertEqual(opkatalog.bundled().version, "2.4")


class UpgradeFromSchema5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.path = geopackage.create_geopackage(Path(self.tmp.name) / "plan.gpkg", PLAN)
        make_schema5(self.path)

    def query(self, sql: str) -> list:
        with closing(sqlite3.connect(self.path)) as con:
            return con.execute(sql).fetchall()

    def columns(self, table: str) -> set[str]:
        return {row[1] for row in self.query(f'PRAGMA table_info("{table}")')}

    def test_the_test_file_really_looks_like_schema_5(self):
        self.assertNotIn(model.STATUS_FIELD, self.columns(MVA))
        self.assertEqual(geopackage.read_meta(self.path)["schema_version"], "5")

    def test_the_status_is_added_and_the_plan_keeps_its_catalog_and_content(self):
        self.assertTrue(geopackage.upgrade(self.path))
        for table in STATUS_LAYERS:
            self.assertIn(model.STATUS_FIELD, self.columns(table), table)
        meta = geopackage.read_meta(self.path)
        self.assertEqual((meta["schema_version"], meta["databasmodell"], meta["spec_version"]),
                         (str(model.SCHEMA_VERSION), "1.0", "1.0"))
        self.assertEqual(meta["opkatalog_version"], "2.3")  # en plan fortsätter i sin katalogversion
        self.assertNotIn("opkatalog_version_fore_uppgradering", meta)
        self.assertEqual(self.query("SELECT DISTINCT version_opkatalogen FROM "
                                    "innehall_op_markochvattenanvandning_lookup"), [("2.3",)])
        self.assertEqual(self.query(f'SELECT namn, innehallstyp_varde, anvandningsstatus FROM "{MVA}"'),
                         [("Norr", "Bostadsbebyggelse", None)])

    def test_a_copy_is_kept_and_a_second_upgrade_changes_nothing(self):
        self.assertTrue(geopackage.upgrade(self.path))
        self.assertEqual(geopackage.read_meta(geopackage.backup_path(self.path))["schema_version"], "5")
        self.assertFalse(geopackage.upgrade(self.path))

    def test_the_upgraded_plan_has_the_same_columns_as_a_new_plan(self):
        geopackage.upgrade(self.path)
        new = geopackage.create_geopackage(Path(self.tmp.name) / "ny.gpkg", PLAN)
        with closing(sqlite3.connect(new)) as con:
            for layer_def in model.LAYERS:
                expected = {row[1] for row in con.execute(f'PRAGMA table_info("{layer_def.name}")')}
                self.assertEqual(self.columns(layer_def.name), expected, layer_def.name)

    def test_the_status_follows_the_export_and_an_empty_status_is_left_out(self):
        geopackage.upgrade(self.path)
        ds = ogr.Open(str(self.path), 1)  # genom GDAL: GeoPackagens triggrar behöver dess funktioner
        ds.ExecuteSQL(f"UPDATE \"{MVA}\" SET anvandningsstatus = ' ny ' WHERE namn = 'Norr'")
        ds = None
        project = QgsProject()
        self.addCleanup(project.clear)
        load_plan(self.path, project)
        data, _ = export_lm.export(active_plan_group(project))
        north = next(f["properties"] for f in data["features"] if f["properties"].get("namn") == "Norr")
        self.assertEqual(north["anvandningsstatus"], "ny")
        others = [f["properties"] for f in data["features"] if f["properties"].get("namn") != "Norr"]
        self.assertFalse(any("anvandningsstatus" in p for p in others))


class PostgisUpgradeTests(unittest.TestCase):
    def test_schema_5_gets_the_new_columns_but_no_migration(self):
        sql = storage.upgrade_schema_sql("planer", 3006, "5")
        self.assertIn(f'ADD COLUMN IF NOT EXISTS "{model.STATUS_FIELD}" text', sql)
        self.assertNotIn("DROP COLUMN", sql)
        self.assertNotIn('INSERT INTO "planer"."planhandelse_lookup"', sql)
        self.assertIn(f"SET \"value\" = '{model.SCHEMA_VERSION}' WHERE \"key\" = 'schema_version'", sql)
        self.assertIn("SET \"value\" = '1.0' WHERE \"key\" = 'databasmodell'", sql)

    def test_schema_4_is_still_migrated(self):
        sql = storage.upgrade_schema_sql("planer", 3006, "4")
        self.assertIn("DROP COLUMN IF EXISTS", sql)
        self.assertIn(f'ADD COLUMN IF NOT EXISTS "{model.STATUS_FIELD}"', sql)


class AssignDialogTests(unittest.TestCase):
    def dialog(self, suffix: str, key: str, current=None, used=()) -> AssignDialog:
        category = next(c for c in model.CATEGORIES if c.key == key)
        dialog = AssignDialog(suffix, {model.STATUS_FIELD: list(used)}, current, category)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_the_status_row_is_shown_only_where_the_layer_has_the_field(self):
        for suffix, key in (("polygon", "markochvattenanvandning"), ("line", "utvecklingsinriktning")):
            dialog = self.dialog(suffix, key)
            self.assertTrue(dialog.form.isRowVisible(dialog.status), key)
        lis = self.dialog("polygon", "lis")
        self.assertFalse(lis.form.isRowVisible(lis.status))
        self.assertNotIn(model.STATUS_FIELD, lis.assignment().values)

    def test_the_suggestions_and_the_plans_own_words_can_be_chosen_or_written_over(self):
        dialog = self.dialog("polygon", "markochvattenanvandning", used=["omvandling", "ny"])
        items = [dialog.status.itemText(i) for i in range(dialog.status.count())]
        self.assertEqual(items, ["", "befintlig", "utvecklad", "ny", "omvandling"])
        self.assertTrue(dialog.status.isEditable())
        dialog.status.setCurrentText("  förtätning ")
        self.assertEqual(dialog.assignment().values[model.STATUS_FIELD], "förtätning")
        dialog.status.setCurrentText("")
        self.assertIsNone(dialog.assignment().values[model.STATUS_FIELD])

    def test_changing_the_type_keeps_the_status(self):
        dialog = self.dialog("polygon", "markochvattenanvandning",
                             current={"innehallstyp_varde": "Bostadsbebyggelse", model.STATUS_FIELD: "befintlig"})
        self.assertEqual(dialog.status.currentText(), "befintlig")


    def test_the_suggested_words_are_saved_in_small_letters_and_own_words_as_written(self):
        dialog = self.dialog("polygon", "markochvattenanvandning")
        dialog.status.setCurrentText(" Ny ")
        self.assertEqual(dialog.assignment().values[model.STATUS_FIELD], "ny")
        dialog.status.setCurrentText("Förtätning")
        self.assertEqual(dialog.assignment().values[model.STATUS_FIELD], "Förtätning")


class StatusSymbolTests(unittest.TestCase):
    """Befintlig, utvecklad och ny skiljer sig i fyllning OCH kant; etappen gör en yta utan status ny."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        path = geopackage.create_geopackage(Path(cls.tmp.name) / "plan.gpkg", PLAN)
        cls.project = QgsProject()
        cls.layers = load_plan(path, cls.project)

    @classmethod
    def tearDownClass(cls):
        cls.project.clear()
        cls.tmp.cleanup()

    def bostad(self, table: str = MVA):
        root = self.layers[table].renderer().rootRule()
        return {c.label(): c for c in next(r for r in root.children() if r.label() == "Bostadsbebyggelse").children()}

    def status_of(self, status, stage=None) -> list[str]:
        """Etiketterna på de statusregler som ett objekt med ``status`` och ``stage`` hamnar i."""
        layer = self.layers[MVA]
        feature = QgsFeature(layer.fields())
        feature[model.STATUS_FIELD] = status
        feature["utbyggnadsordning"] = stage
        context = QgsExpressionContext()
        context.setFeature(feature)
        return [label for label, rule in self.bostad().items()
                if QgsExpression(rule.filterExpression()).evaluate(context)]

    def test_every_area_gets_exactly_one_status(self):
        cases = {("befintlig", None): "Befintlig", ("utvecklad", "Etapp 1"): "Utvecklad", ("ny", None): "Ny",
                 (None, "Etapp 1"): "Ny", ("", "Etapp 2"): "Ny", (None, None): "Utan användningsstatus",
                 ("förtätning", "Etapp 1"): "Utan användningsstatus", (None, ""): "Utan användningsstatus",
                 ("befintlig", "Etapp 1"): "Befintlig"}
        for (status, stage), expected in cases.items():
            self.assertEqual(self.status_of(status, stage), [expected], (status, stage))

    def test_a_status_typed_with_capitals_in_the_attribute_table_is_drawn(self):
        cases = {"Befintlig": "Befintlig", "UTVECKLAD": "Utvecklad", "Ny": "Ny", "NY": "Ny",
                 "nY": "Utan användningsstatus", "Förtätning": "Utan användningsstatus"}
        for status, expected in cases.items():
            self.assertEqual(self.status_of(status), [expected], status)
            self.assertEqual(self.status_of(status, "Etapp 1"), [expected], status)

    def test_the_statuses_differ_in_fill_and_edge(self):
        rules = self.bostad()
        plain, existing, developed, new = (rules[STATUS_LABELS[k]].symbol() for k in
                                           (None, "befintlig", "utvecklad", "ny"))
        colour = styles.style_for("markochvattenanvandning", "Bostadsbebyggelse").color
        fill = lambda symbol: symbol.symbolLayer(0).color().getRgb()[:3]  # noqa: E731
        self.assertEqual(fill(plain), colour)
        self.assertEqual(fill(existing), styles.existing_color(colour))
        self.assertEqual(fill(new), styles.new_color(colour))
        self.assertGreater(sum(fill(existing)), sum(colour))
        self.assertLess(sum(fill(new)), sum(colour))
        self.assertEqual(existing.symbolLayerCount(), 1)  # ingen kant
        self.assertTrue(developed.symbolLayer(1).useCustomDashPattern())
        self.assertFalse(new.symbolLayer(1).useCustomDashPattern())
        self.assertGreater(new.symbolLayer(1).width(), developed.symbolLayer(1).width())

    def test_lines_and_points_also_show_the_status_in_every_scale_step(self):
        for table in ("innehall_op_markochvattenanvandning_line", "innehall_op_markochvattenanvandning_point"):
            rules = self.bostad(table)
            self.assertEqual(list(rules), [STATUS_LABELS[k] for k in (None, "befintlig", "utvecklad", "ny")], table)
            sizes = {}
            for label, rule in rules.items():
                steps = rule.children()
                self.assertEqual(len(steps), len(styles.SIZE_STEPS), table)
                first = steps[0].symbol()
                sizes[label] = first.width() if table.endswith("line") else first.size()
            self.assertLess(sizes["Befintlig"], sizes["Utan användningsstatus"], table)
            self.assertGreater(sizes["Ny"], sizes["Utan användningsstatus"], table)

    def test_the_style_reaches_geoserver_with_plain_comparisons(self):
        for table in (MVA, "innehall_op_markochvattenanvandning_line"):
            context = QgsSldExportContext()
            sld = self.layers[table].exportSldStyleV3(context).toString()
            self.assertEqual(list(context.errors()), [], table)
            self.assertNotIn("<ogc:Function", sld, table)
            for spelling in model.STATUS_SPELLINGS:
                self.assertIn(f"<ogc:Literal>{spelling}</ogc:Literal>", sld, table)
            self.assertIn("stroke-dasharray", sld, table)

    def test_the_model_normalizes_only_the_suggested_words(self):
        self.assertEqual([model.normalized_status(t) for t in (" BEFINTLIG", "Utvecklad ", "", None, "Omvandling")],
                         ["befintlig", "utvecklad", None, None, "Omvandling"])

    def test_the_web_map_recognizes_the_same_spellings_as_the_map(self):
        self.assertEqual([model.recognized_status(t) for t in ("ny", "Ny", "NY", "BEFINTLIG", "Utvecklad")],
                         ["ny", "ny", "ny", "befintlig", "utvecklad"])
        self.assertEqual([model.recognized_status(t) for t in ("nY", "", None, "Förtätning")], [None] * 4)


if __name__ == "__main__":
    unittest.main()
