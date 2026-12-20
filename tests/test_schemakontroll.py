"""Kontrollen mot Lantmäteriets JSON-schema (core/schemakontroll.py, kvalitetskravet ÖP-X01). Ren Python, utan QGIS."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parent.parent / "rita_oversiktsplan" / "core"
_spec = importlib.util.spec_from_file_location("op_schemakontroll", CORE / "schemakontroll.py")
sk = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = sk
_spec.loader.exec_module(sk)

SCHEMA = "oversiktsplan-2.0.json"
PLAN_ID = "11111111-1111-4111-8111-111111111111"
CONTENT_ID = "22222222-2222-4222-8222-222222222222"
TIME = "2026-12-20T10:00:00+01:00"
HANDELSE = {"varde": "Samrådsunderlag färdigställt", "vardereferens": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "grupp": "Planhändelse", "gruppreferens": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"}
BOSTAD = {"varde": "Bostadsbebyggelse", "vardereferens": "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
          "grupp": "Mark- och vattenanvändning", "gruppreferens": "dddddddd-dddd-4ddd-8ddd-dddddddddddd"}
SQUARE = [[[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]]]


def collection() -> dict:
    """En liten men fullständig leverans som följer schemat."""
    reference = {"identitet": "ÖP 2030", "producentensIdentitet": "1494", "tidsstampel": TIME, "avser": "Planhandling",
                 "lank": "https://example.org/op.docx"}
    plan = {"feature:typ": "oversiktsplan", "objektidentitet": PLAN_ID, "versionGiltigFran": TIME,
            "kommunkod": "1494", "kommunnamn": "Lidköping", "planhandelse": HANDELSE,
            "datumPlanhandelse": "2026-12-01", "datumPaborjat": "2025-01-15", "digitaltUrsprung": True,
            "underlag": [{"underlagstyp": HANDELSE, "underlag": [{"namn": "Översiktsplan", "externReferens": reference}]}]}
    content = {"feature:typ": "innehallOP", "objektidentitet": CONTENT_ID, "versionGiltigFran": TIME,
               "oversiktsplan": PLAN_ID, "innehallstyp": BOSTAD, "planhandelse": HANDELSE,
               "datumPlanhandelse": "2026-12-01", "underErsattning": False, "illustrativaGranser": True,
               "anvandningsstatus": "ny", "presentationsskala": 10000,
               "geometri": {"typ": "yta", "koordinatsystemPlan": "EPSG:3006", "dimension": 2,
                            "position": {"type": "Polygon", "coordinates": SQUARE}}}
    return {"type": "FeatureCollection", "feature:mediatyp": "application/vnd.lm.oversiktsplan.v2+json",
            "features": [{"type": "Feature", "geometry": None, "properties": p} for p in (plan, content)]}


def errors(data) -> list[tuple[str, str]]:
    return [(e.where, e.text) for e in sk.validate(data, SCHEMA)]


def content(data) -> dict:
    return data["features"][1]["properties"]


class SchemaTests(unittest.TestCase):
    def test_a_complete_delivery_follows_the_schema(self):
        self.assertEqual(errors(collection()), [])

    def test_a_missing_required_field_is_named_with_its_place_in_the_file(self):
        data = collection()
        del content(data)["datumPlanhandelse"]
        self.assertEqual(errors(data), [("features[1].properties", "Uppgiften 'datumPlanhandelse' saknas.")])

    def test_a_field_the_schema_does_not_have_is_found_through_allof_and_ref(self):
        data = collection()
        content(data)["kommentar"] = "hej"
        self.assertEqual(errors(data), [("features[1].properties.kommentar",
                                         "Uppgiften 'kommentar' finns inte i schemat.")])
        data = collection()
        data["features"][1]["extra"] = 1  # på objektet, utanför properties
        self.assertEqual(errors(data), [("features[1].extra", "Uppgiften 'extra' finns inte i schemat.")])

    def test_the_error_comes_from_the_object_type_the_feature_has(self):
        # objektet passar inget av de tre alternativen i oneOf: felet ska vara det för innehållet, inte för planen
        data = collection()
        content(data)["datumPlanhandelse"] = "2026-02-30"
        self.assertEqual(errors(data), [("features[1].properties.datumPlanhandelse",
                                         'Ska vara ett datum (ÅÅÅÅ-MM-DD), är "2026-02-30".')])

    def test_formats_patterns_and_constants(self):
        data = collection()
        data["features"][0]["properties"]["kommunkod"] = "149"
        content(data)["oversiktsplan"] = "inte-en-uuid"
        content(data)["illustrativaGranser"] = False
        content(data)["versionGiltigFran"] = "2026-12-20 10:00"
        found = dict(errors(data))
        self.assertIn("mönstret", found["features[0].properties.kommunkod"])
        self.assertIn("UUID", found["features[1].properties.oversiktsplan"])
        self.assertEqual(found["features[1].properties.illustrativaGranser"], "Ska vara true, är false.")
        self.assertIn("tidpunkt", found["features[1].properties.versionGiltigFran"])

    def test_true_is_not_an_integer_but_a_whole_float_is(self):
        data = collection()
        content(data)["presentationsskala"] = True
        self.assertEqual(errors(data), [("features[1].properties.presentationsskala",
                                         "Ska vara ett heltal, är true.")])
        content(data)["presentationsskala"] = 10000.0
        self.assertEqual(errors(data), [])

    def test_the_geometry_is_checked_against_geojson(self):
        data = collection()
        content(data)["geometri"]["position"]["coordinates"] = [[[0, 0], [100, 0], [0, 0]]]
        self.assertEqual(errors(data), [("features[1].properties.geometri.position.coordinates[0]",
                                         "Listan ska ha minst 4 värden, har 3.")])
        data = collection()
        content(data)["geometri"]["koordinatsystemPlan"] = "EPSG:4326"
        self.assertEqual([where for where, _ in errors(data)], ["features[1].properties.geometri.koordinatsystemPlan"])

    def test_the_media_type_and_an_empty_feature_list(self):
        data = collection()
        data["feature:mediatyp"] = "application/json"
        data["features"] = []
        self.assertEqual(sorted(where for where, _ in errors(data)), ["feature:mediatyp", "features"])

    def test_the_error_knows_which_feature_it_belongs_to(self):
        data = collection()
        del content(data)["underErsattning"]
        found = sk.validate(data, SCHEMA)
        self.assertEqual([e.feature for e in found], [1])
        self.assertIsNone(sk.SchemaError(("feature:mediatyp",), "x").feature)

    def test_many_errors_are_cut_off(self):
        data = collection()
        data["features"] += [copy.deepcopy(data["features"][1]) for _ in range(100)]
        for feature in data["features"][1:]:
            del feature["properties"]["underErsattning"]
        self.assertEqual(len(sk.validate(data, SCHEMA)), sk.MAX_ERRORS)

    def test_format_path(self):
        self.assertEqual(sk.format_path(("features", 3, "properties", "namn")), "features[3].properties.namn")
        self.assertEqual(sk.format_path(()), "(filen)")


if __name__ == "__main__":
    unittest.main()
