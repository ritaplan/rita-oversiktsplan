"""Leverans till NGP: klienten mot en låtsasserver, inställningar och dialoger (kopierat från Rita Detaljplan).

Ingen riktig NGP-tjänst används (den kräver producentbehörighet). Klienten körs över riktig HTTP mot ``fake_ngp`` som
beter sig som spec/uppdatering-api-1.1.yaml; att det fungerar bevisar alltså inte att det fungerar mot Lantmäteriets miljö."""
import json
import re
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qgis_app import get_app  # noqa: E402

if True:
    from qgis.PyQt.QtCore import QCoreApplication
    from qgis.core import QgsSettings
    from rita_oversiktsplan.core import ngp_client as ngp
    from rita_oversiktsplan.core import settings
    from rita_oversiktsplan.gui import theme
    from rita_oversiktsplan.gui.delivery_dialog import DeliveryDialog, confirmation_text
    from rita_oversiktsplan.gui.settings_dialog import SettingsDialog
    from fake_ngp import MEDIA_OP, FakeNgp



def pump(seconds=0.0):
    """Kör Qt:s händelseslinga en stund."""
    end = time.time() + seconds
    QCoreApplication.processEvents()
    while time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.01)


def no_sleep(_seconds):
    pass


def collection(plan_id="0f0e0d0c-0b0a-4090-8080-070605040302", decision=True, label="ÖP 2040"):
    props = {"feature:typ": "oversiktsplan", "objektidentitet": plan_id, "kommunkod": "0484"}
    if label:
        props["planensTitel"] = label
    features = [{"type": "Feature", "geometry": None, "properties": props}]
    if decision:
        features.append({"type": "Feature", "geometry": None, "properties": {"feature:typ": "beslutOP",
                                                                          "diarienummer": "KS 1/24"}})
    features.append({"type": "Feature", "geometry": None, "properties": {"feature:typ": "innehallOP",
                                                                      "namn": "Bostäder"}})
    return {"type": "FeatureCollection", "feature:mediatyp": MEDIA_OP, "features": features}


class ServerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()

    def setUp(self):
        self.fake = FakeNgp()
        self.fake.start()
        self.addCleanup(self.fake.stop)
        self.config = ngp.NgpConfig("egen", self.fake.base_url, self.fake.token_url, "test-cfg")
        self.client = ngp.NgpClient(self.config, transport=self.transport(), sleep=no_sleep)

    def transport(self):
        """Riktig HTTP via QGIS nätverkslager. Tokenförfrågan skickas utan autentiseringskonfiguration (låtsasservern
        kräver ingen Basic-inloggning)."""
        return lambda method, url, headers, body, authcfg: ngp.qgis_transport(method, url, headers, body, "")

    def new_client(self, **config):
        cfg = ngp.NgpConfig(**{"environment": "egen", "base_url": self.fake.base_url, "token_url": self.fake.token_url,
                               "authcfg": "x", **config})
        return ngp.NgpClient(cfg, transport=self.transport(), sleep=no_sleep)


class ConfigTests(unittest.TestCase):
    def test_the_environments_are_the_servers_of_the_specification(self):
        self.assertEqual(ngp.VER_BASE, "https://api-ver.lantmateriet.se/distribution/geodatakatalog/uppdatering/v1")
        self.assertEqual(ngp.PROD_BASE, "https://api.lantmateriet.se/distribution/geodatakatalog/uppdatering/v1")
        self.assertEqual(ngp.ENVIRONMENTS["ver"].base_url, ngp.VER_BASE)
        self.assertEqual(ngp.environment_config("prod", "abc").base_url, ngp.PROD_BASE)
        self.assertTrue(ngp.environment_config("prod").is_production)
        self.assertFalse(ngp.environment_config("ver").is_production)

    def test_the_media_type_is_version_2_of_the_oversiktsplan_format(self):
        self.assertEqual(ngp.MEDIA_TYPE, "application/vnd.lm.oversiktsplan.v2+json")
        self.assertEqual(ngp.INFORMATIONSTYP, "oversiktsplan")

    def test_only_https_is_accepted_except_towards_the_own_computer(self):
        for good in ("https://api.lantmateriet.se/x", "http://127.0.0.1:8000/x", "http://localhost/x"):
            self.assertTrue(ngp._safe_url(good), good)
        for bad in ("http://api.lantmateriet.se", "ftp://x", "api.lantmateriet.se", "", "https://"):
            self.assertFalse(ngp._safe_url(bad), bad)

    def test_a_config_lists_what_is_missing(self):
        self.assertEqual(ngp.NgpConfig("ver", ngp.VER_BASE, ngp.VER_TOKEN, "abc").problems(), [])
        found = ngp.NgpConfig("ver", ngp.VER_BASE, ngp.VER_TOKEN, "").problems()
        self.assertEqual(len(found), 1)
        self.assertIn("autentiseringskonfiguration", found[0])
        self.assertTrue(ngp.NgpConfig("egen", "", "", "").problems())
        self.assertTrue(ngp.NgpConfig("egen", "http://osaker.se", "", "").problems())
        self.assertEqual(ngp.NgpConfig("egen", ngp.VER_BASE, "", "").problems(), [], "ingen tokentjänst: ingen inloggning")
        self.assertTrue(ngp.NgpConfig("egen", ngp.VER_BASE, "http://osaker.se/token", "x").problems())

    def test_the_titles_name_the_environment(self):
        self.assertEqual(ngp.environment_config("ver").title, "Verifiering")
        self.assertEqual(ngp.environment_config("prod").title, "Produktion")
        self.assertEqual(ngp.NgpConfig("egen").title, "Egen adress")


class ModelTests(unittest.TestCase):
    def test_a_report_is_parsed_and_the_worst_problems_come_first(self):
        report = ngp.Report.parse({
            "name": "Resultat", "timestamp": "t", "tests": 4, "failures": 1, "warnings": 1, "errors": 0, "skipped": 1,
            "testcase": [{"id": "b", "label": "Varning", "status": "WARNING", "message": ["x"]},
                         {"id": "a", "label": "OK", "status": "OK"},
                         {"id": "c", "label": "Fel", "status": "FAILURE", "message": ["y", "z"]},
                         {"id": "d", "label": "Hoppad", "status": "SKIPPED"}]})
        self.assertEqual([c.id for c in report.problems], ["c", "b", "d"])
        self.assertEqual(report.problems[0].messages, ("y", "z"))
        self.assertEqual(report.summary, "4 kontroller: 1 fel, 1 varningar, 1 hoppades över")
        self.assertIsNone(ngp.Report.parse(None))

    def test_a_single_message_string_is_accepted(self):
        report = ngp.Report.parse({"testcase": [{"id": "a", "label": "l", "status": "FAILURE", "message": "ett"}]})
        self.assertEqual(report.cases[0].messages, ("ett",))

    def test_a_status_knows_when_waiting_is_over(self):
        for kind, done in (("registrerad", False), ("mottagen", False), ("validerad", True), ("valideringsfel", True),
                           ("publicerad", True), ("fel", True)):
            self.assertEqual(ngp.Status.parse({"typ": kind, "tidsstampel": "t"}).done, done, kind)
        self.assertEqual(ngp.Status.parse(None).typ, "")

    def test_fault_answers_become_readable_messages(self):
        body = json.dumps({"code": 403, "reason": "Forbidden", "errors": ["Ingen rätt", "för kommunen"]}).encode()
        error = ngp._explain(ngp.Response(403, {}, body), "Kunde inte registrera")
        self.assertIn("Behörighet saknas", str(error))
        self.assertIn("Ingen rätt; för kommunen", str(error))
        self.assertEqual(error.status, 403)
        self.assertIn("oversiktsplan.v2", str(ngp._explain(ngp.Response(415, {}, b""), "x")))
        self.assertIn("Inloggningen avvisades", str(ngp._explain(ngp.Response(401, {}, b"text"), "x")))
        self.assertIn("Tjänsten svarade med ett fel", str(ngp._explain(ngp.Response(503, {}, b""), "x")))

    def test_the_plan_identity_is_taken_from_the_first_object(self):
        self.assertEqual(ngp._plan_identity(collection("0f0e0d0c-0b0a-4090-8080-070605040302")),
                         "0f0e0d0c-0b0a-4090-8080-070605040302")
        for bad in ({}, {"features": []}, collection("inte-ett-uuid")):
            with self.assertRaises(ngp.NgpError):
                ngp._plan_identity(bad)


class ClientTests(ServerCase):
    def test_health_needs_no_login(self):
        self.assertEqual(self.client.health(), "UP")
        self.assertEqual(self.fake.tokens_issued, 0)

    def test_the_token_is_fetched_once_and_reused(self):
        reception = self.client.register("0484")
        self.client.reception(reception)
        self.client.reception(reception)
        self.assertEqual(self.fake.tokens_issued, 1)
        auth = [h.get("Authorization") for m, p, h in self.fake.requests if p.endswith(reception)]
        self.assertTrue(all(a and a.startswith("Bearer token-") for a in auth))

    def test_no_token_service_means_no_login(self):
        self.fake.require_token = False
        client = self.new_client(token_url="")
        self.assertIsNone(client.token())
        self.assertTrue(client.register("0484"))
        self.assertFalse([1 for m, p, h in self.fake.requests if "Authorization" in h])

    def test_an_expired_token_is_replaced_once_and_the_call_repeated(self):
        reception = self.client.register("0484")
        self.fake.expire_token_once = True
        self.client.reception(reception)  # den här kan gå igenom; nästa möter en ogiltig token
        self.assertEqual(self.client.reception(reception).typ, "registrerad")
        self.assertEqual(self.fake.tokens_issued, 2)

    def test_a_rejected_login_is_explained(self):
        self.fake.require_token = True
        self.fake.valid_tokens.clear()
        client = self.new_client()
        client._token = "gammal"
        client._token_expires = time.monotonic() + 1000

        def stuck_token(*_):
            return ngp.Response(401, {}, b'{"code":401,"reason":"Unauthorized","errors":["Ogiltig nyckel"]}')

        broken = ngp.NgpClient(self.config, transport=lambda m, u, h, b, a: stuck_token() if u.endswith("/token")
                               else ngp.qgis_transport(m, u, h, b, ""), sleep=no_sleep)
        with self.assertRaises(ngp.NgpError) as caught:
            broken.register("0484")
        self.assertIn("logga in", str(caught.exception))
        self.assertIn("Ogiltig nyckel", str(caught.exception))

    def test_registering_a_reception_returns_its_id_and_checks_the_provider(self):
        identity = self.client.register("0484")
        self.assertRegex(identity, r"^[a-f0-9-]{36}$")
        self.assertIn(identity, self.fake.receptions)
        with self.assertRaises(ngp.NgpError) as caught:
            self.client.register("9999")
        self.assertEqual(caught.exception.status, 403)
        self.assertIn("producent", str(caught.exception))

    def test_changes_are_registered_for_the_plan(self):
        identity = self.client.register("0484")
        plan = "0f0e0d0c-0b0a-4090-8080-070605040302"
        result = self.client.register_changes(identity, [{"objektidentitet": plan, "typ": "leverans"}])
        self.assertEqual(result[0]["status"]["typ"], "registrerad")
        self.assertEqual(self.fake.receptions[identity]["changes"][plan]["typ"], "leverans")
        self.assertEqual(self.client.changes(identity)[0]["objektidentitet"], plan)

    def test_upload_is_done_once_and_the_redirect_is_not_followed(self):
        identity = self.client.register("0484")
        plan = "0f0e0d0c-0b0a-4090-8080-070605040302"
        self.client.register_changes(identity, [{"objektidentitet": plan, "typ": "leverans"}])
        content = json.dumps(collection(plan), ensure_ascii=False).encode("utf-8")
        self.client.upload(identity, plan, content)
        posts = [(p, h) for m, p, h in self.fake.requests if m == "POST" and p.endswith("/leverans")]
        self.assertEqual(len(posts), 1, "uppladdningen görs en gång")
        self.assertFalse([1 for m, p, h in self.fake.requests if "/leveranser/" in p], "omdirigeringen följs inte")
        self.assertEqual(posts[0][1]["Content-Type"], MEDIA_OP)
        stored = self.fake.receptions[identity]["changes"][plan]
        self.assertEqual(stored["content"], collection(plan))
        self.assertEqual(stored["status"], "mottagen")

    def test_a_media_type_the_service_does_not_accept_is_explained(self):
        self.fake.accept_media = {"application/vnd.lm.oversiktsplan.v1+json"}
        with self.assertRaises(ngp.NgpError) as caught:
            self.client.deliver(collection(), "0484", interval=0)
        self.assertEqual(caught.exception.status, 415)
        self.assertIn("översiktsplaner tas emot", str(caught.exception))

    def test_the_report_is_missing_until_the_validation_is_done(self):
        identity = self.client.register("0484")
        plan = "0f0e0d0c-0b0a-4090-8080-070605040302"
        self.client.register_changes(identity, [{"objektidentitet": plan, "typ": "leverans"}])
        self.client.upload(identity, plan, json.dumps(collection(plan)).encode())
        self.assertIsNone(self.client.report(identity, plan))
        self.client.wait(identity, interval=0)
        self.assertGreaterEqual(self.client.report(identity, plan).tests, 2)

    def test_an_unknown_reception_gives_404(self):
        with self.assertRaises(ngp.NgpError) as caught:
            self.client.reception("0f0e0d0c-0b0a-4090-8080-070605040399")
        self.assertEqual(caught.exception.status, 404)

    def test_no_contact_is_reported_with_the_host(self):
        server = FakeNgp()
        server.start()
        config = ngp.NgpConfig("egen", server.base_url, "", "")
        server.stop()
        client = ngp.NgpClient(config, transport=self.transport(), sleep=no_sleep)
        with self.assertRaises(ngp.NgpError) as caught:
            client.health()
        self.assertIn("Ingen kontakt med 127.0.0.1", str(caught.exception))

    def test_waiting_gives_up_with_an_explanation(self):
        self.fake.stuck = True
        ticks = iter(range(0, 10 ** 6, 100))
        client = ngp.NgpClient(self.config, transport=self.transport(), sleep=no_sleep, clock=lambda: float(next(ticks)))
        identity = client.register("0484")
        plan = "0f0e0d0c-0b0a-4090-8080-070605040302"
        client.register_changes(identity, [{"objektidentitet": plan, "typ": "leverans"}])
        client.upload(identity, plan, json.dumps(collection(plan)).encode())
        with self.assertRaises(ngp.NgpError) as caught:
            client.wait(identity, timeout=250, interval=1)
        self.assertIn("inte klar efter 250", str(caught.exception))
        self.assertIn("mottagen", str(caught.exception))


class DeliveryTests(ServerCase):
    plan = "0f0e0d0c-0b0a-4090-8080-070605040302"

    def test_a_valid_plan_is_delivered_end_to_end(self):
        progress = []
        delivery = self.client.deliver(collection(self.plan), "0484", on_progress=progress.append, interval=0)
        self.assertTrue(delivery.ok)
        self.assertIn(delivery.status.typ, ("validerad", "publicerad"))
        self.assertEqual(delivery.plan_id, self.plan)
        self.assertEqual(delivery.report.failures, 0)
        self.assertEqual(delivery.report.warnings, 0)
        self.assertEqual(len(self.fake.receptions), 1)
        reception = self.fake.receptions[delivery.mottagningsid]
        self.assertEqual(reception["provider"], "0484")
        self.assertEqual(list(reception["changes"]), [self.plan])
        self.assertEqual(reception["changes"][self.plan]["content"], collection(self.plan))
        self.assertEqual(reception["changes"][self.plan]["media"], MEDIA_OP)
        self.assertTrue(any("Registrerar" in text for text in progress))
        self.assertTrue(any("Laddar upp" in text for text in progress))
        self.assertTrue(any(text.startswith("Status: ") for text in progress))
        self.assertEqual(delivery.steps[-1].startswith("Valideringsrapporten"), True)

    def test_the_steps_happen_in_the_order_of_the_specification(self):
        self.client.deliver(collection(self.plan), "0484", interval=0)
        calls = [(m, re.sub(r"[a-f0-9]{8}-[a-f0-9-]{27}", "{id}", p).replace("/uppdatering/v1", ""))
                 for m, p, _ in self.fake.requests if p != "/token"]
        self.assertEqual(calls[:4], [("POST", "/mottagning"), ("POST", "/mottagning/{id}/forandringar"),
                                     ("POST", "/mottagning/{id}/forandringar/{id}/leverans"),
                                     ("GET", "/mottagning/{id}")])
        self.assertEqual(calls[-1], ("GET", "/mottagning/{id}/forandringar/{id}/leverans"))

    def test_a_plan_with_validation_errors_gets_the_report_with_the_reasons(self):
        delivery = self.client.deliver(collection(self.plan, decision=False), "0484", interval=0)
        self.assertFalse(delivery.ok)
        self.assertEqual(delivery.status.typ, "valideringsfel")
        problems = delivery.report.problems
        self.assertEqual(problems[0].status, "FAILURE")
        self.assertIn("saknar beslutsinformation", problems[0].messages[0])
        self.assertEqual(delivery.report.failures, 1)

    def test_warnings_do_not_stop_the_plan(self):
        delivery = self.client.deliver(collection(self.plan, label=""), "0484", interval=0)
        self.assertTrue(delivery.ok)
        self.assertEqual([c.status for c in delivery.report.problems], ["WARNING"])

    def test_after_a_validation_error_the_plan_is_uploaded_again_on_the_same_reception(self):
        first = self.client.deliver(collection(self.plan, decision=False), "0484", interval=0)
        self.assertEqual(first.status.typ, "valideringsfel")
        second = self.client.deliver(collection(self.plan), "0484", existing=first.mottagningsid, interval=0)
        self.assertEqual(second.mottagningsid, first.mottagningsid)
        self.assertEqual(len(self.fake.receptions), 1, "ingen ny mottagning skapades")
        self.assertTrue(second.ok)
        self.assertTrue(any("Återanvänder" in step for step in second.steps))

    def test_a_published_plan_is_delivered_on_a_new_reception(self):
        self.fake.publish_after = 0
        first = self.client.deliver(collection(self.plan), "0484", interval=0)
        self.client.refresh(first.mottagningsid, self.plan)
        self.assertEqual(self.client.refresh(first.mottagningsid, self.plan).status.typ, "publicerad")
        second = self.client.deliver(collection(self.plan), "0484", existing=first.mottagningsid, interval=0)
        self.assertNotEqual(second.mottagningsid, first.mottagningsid)
        self.assertEqual(len(self.fake.receptions), 2)

    def test_an_unknown_earlier_reception_is_ignored_and_a_new_one_created(self):
        delivery = self.client.deliver(collection(self.plan), "0484",
                                       existing="0f0e0d0c-0b0a-4090-8080-070605040399", interval=0)
        self.assertTrue(delivery.ok)

    def test_a_producer_without_rights_gets_a_clear_message_and_nothing_is_uploaded(self):
        with self.assertRaises(ngp.NgpError) as caught:
            self.client.deliver(collection(self.plan), "9999", interval=0)
        self.assertIn("Behörighet saknas", str(caught.exception))
        self.assertFalse(self.fake.receptions)

    def test_a_delivery_without_a_valid_plan_identity_is_refused_before_any_call(self):
        with self.assertRaises(ngp.NgpError):
            self.client.deliver(collection("inte-ett-uuid"), "0484")
        self.assertFalse(self.fake.requests)

    def test_refresh_reads_the_current_status_and_report(self):
        delivery = self.client.deliver(collection(self.plan), "0484", interval=0)
        again = self.client.refresh(delivery.mottagningsid, self.plan)
        self.assertEqual(again.plan_id, self.plan)
        self.assertIsNotNone(again.report)


class QgisTransportTests(ServerCase):
    def test_the_authentication_configuration_is_applied_to_the_request(self):
        with mock.patch("qgis.core.QgsApplication.authManager") as manager:
            manager.return_value.updateNetworkRequest.return_value = True
            self.fake.require_token = False
            response = ngp.qgis_transport("GET", self.fake.base_url + "/health", {}, None, "abc123")
        manager.return_value.updateNetworkRequest.assert_called_once()
        self.assertEqual(manager.return_value.updateNetworkRequest.call_args.args[1], "abc123")
        self.assertEqual(response.status, 200)

    def test_an_unusable_authentication_configuration_is_reported(self):
        with mock.patch("qgis.core.QgsApplication.authManager") as manager:
            manager.return_value.updateNetworkRequest.return_value = False
            with self.assertRaises(ngp.NgpError) as caught:
                ngp.qgis_transport("GET", self.fake.base_url + "/health", {}, None, "borta")
        self.assertIn("autentiseringskonfigurationen", str(caught.exception))

    def test_no_authentication_configuration_means_the_manager_is_not_asked(self):
        with mock.patch("qgis.core.QgsApplication.authManager") as manager:
            ngp.qgis_transport("GET", self.fake.base_url + "/health", {}, None, "")
        manager.assert_not_called()

    def test_headers_body_status_and_response_headers_go_through(self):
        self.fake.require_token = False
        response = ngp.qgis_transport("POST", self.fake.base_url + "/mottagning", {"Content-Type": "application/json"},
                                      b'{"leveransinfo": {"informationstyp": "oversiktsplan", "provider": "0484"}}', "")
        self.assertEqual(response.status, 201)
        self.assertIn("location", response.headers)
        self.assertEqual(response.json()["status"]["typ"], "registrerad")
        self.assertEqual(self.fake.requests[-1][2]["Content-Type"], "application/json")

    def test_error_statuses_are_returned_not_raised(self):
        self.fake.require_token = False
        response = ngp.qgis_transport("GET", self.fake.base_url + "/finns-inte", {}, None, "")
        self.assertEqual(response.status, 404)

    def test_a_redirect_is_returned_as_it_is_and_not_followed(self):
        self.fake.require_token = False
        reception = ngp.qgis_transport("POST", self.fake.base_url + "/mottagning", {},
                                       b'{"leveransinfo": {"informationstyp": "oversiktsplan", "provider": "0484"}}', "").json()["id"]
        plan = "0f0e0d0c-0b0a-4090-8080-070605040302"
        ngp.qgis_transport("POST", f"{self.fake.base_url}/mottagning/{reception}/forandringar", {},
                           json.dumps({"forandringar": [{"objektidentitet": plan, "typ": "leverans"}]}).encode(), "")
        response = ngp.qgis_transport("POST", f"{self.fake.base_url}/mottagning/{reception}/forandringar/{plan}/leverans",
                                      {"Content-Type": ngp.MEDIA_TYPE}, b"{}", "")
        self.assertEqual(response.status, 303)
        self.assertIn("/leveranser/", response.headers["location"])
        self.assertFalse([1 for m, p, h in self.fake.requests if "/leveranser/" in p], "omdirigeringen följdes inte")

    def test_other_methods_are_refused(self):
        with self.assertRaises(ValueError):
            ngp.qgis_transport("DELETE", "https://x.se", {}, None, "")

    def test_it_also_works_from_a_background_thread(self):
        results = []
        from qgis.core import QgsApplication, QgsTask

        def work(task):
            return ngp.qgis_transport("GET", self.fake.base_url + "/health", {}, None, "").status

        task = QgsTask.fromFunction("test", work, on_finished=lambda exc, res=None: results.append((exc, res)))
        QgsApplication.taskManager().addTask(task)
        deadline = time.time() + 20
        while not results and time.time() < deadline:
            pump(0.05)
        self.assertEqual(results, [(None, 200)])


class SettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()

    def setUp(self):
        self.addCleanup(self._clear)
        self._clear()

    @staticmethod
    def _clear():
        QgsSettings().remove(settings.KEY_NGP.rstrip("/"))

    def test_the_default_is_the_verification_environment_without_a_login(self):
        config = settings.ngp_config()
        self.assertEqual((config.environment, config.base_url, config.token_url, config.authcfg),
                         ("ver", ngp.VER_BASE, ngp.VER_TOKEN, ""))

    def test_the_settings_are_remembered(self):
        settings.set_ngp_config(ngp.NgpConfig("prod", ngp.PROD_BASE, ngp.PROD_TOKEN, "cfg42"))
        config = settings.ngp_config()
        self.assertEqual((config.environment, config.base_url, config.authcfg), ("prod", ngp.PROD_BASE, "cfg42"))
        self.assertTrue(config.is_production)

    def test_every_environment_has_its_own_settings(self):
        settings.set_ngp_config(ngp.NgpConfig("prod", ngp.PROD_BASE, ngp.PROD_TOKEN, "produktion"))
        settings.set_ngp_config(ngp.NgpConfig("ver", ngp.VER_BASE, "https://annan/token", "verifiering"))
        settings.set_ngp_active("prod")
        self.assertEqual(settings.ngp_config().authcfg, "produktion")
        ver = settings.ngp_environment_config("ver")
        self.assertEqual((ver.authcfg, ver.token_url), ("verifiering", "https://annan/token"))
        settings.set_ngp_active("ver")
        self.assertEqual(settings.ngp_config().authcfg, "verifiering")

    def test_settings_saved_before_the_split_still_apply_to_the_environment_that_was_chosen(self):
        store = QgsSettings()
        store.setValue(settings.KEY_NGP + "environment", "prod")
        store.setValue(settings.KEY_NGP + "authcfg", "gammal")
        self.assertEqual(settings.ngp_config().authcfg, "gammal")
        self.assertEqual(settings.ngp_environment_config("ver").authcfg, "", "den andra miljön fick ingen nyckel")

    def test_an_own_address_is_kept_as_typed(self):
        settings.set_ngp_config(ngp.NgpConfig("egen", " https://min.server/api ", "", "cfg"))
        settings.set_ngp_active("egen")
        config = settings.ngp_config()
        self.assertEqual((config.environment, config.base_url, config.token_url), ("egen", "https://min.server/api", ""))

    def test_an_unreadable_authentication_database_gives_an_empty_list(self):
        with mock.patch("rita_oversiktsplan.core.settings.QgsApplication") as app:
            app.authManager.side_effect = RuntimeError("låst")
            self.assertEqual(settings.auth_configs(), [])


class HealthTests(ServerCase):
    """Är anslutningen aktiv? Svaret är alltid en ``Health``, aldrig ett undantag."""

    def test_a_healthy_service_is_active(self):
        health = self.new_client().check()
        self.assertTrue(health.ok)
        self.assertIn("Aktiv", health.text)

    def test_missing_settings_are_explained_without_calling_the_service(self):
        health = ngp.NgpClient(ngp.NgpConfig("ver", ngp.VER_BASE, ngp.VER_TOKEN, "")).check()
        self.assertFalse(health.ok)
        self.assertIn("autentiseringskonfiguration", health.text)

    def test_a_down_service_is_an_error(self):
        self.fake.health = "DOWN"
        health = self.new_client().check()
        self.assertFalse(health.ok)
        self.assertIn("DOWN", health.text)

    def test_a_key_without_producer_rights_is_told_so_after_a_working_login(self):
        def refuse(method, url, headers, body, authcfg):
            if url.endswith("/token"):
                return ngp.Response(200, {}, json.dumps({"access_token": "tok", "expires_in": 300}).encode())
            return ngp.Response(403, {}, b"{}")

        config = ngp.NgpConfig("ver", ngp.VER_BASE, ngp.VER_TOKEN, "konsument")
        health = ngp.NgpClient(config, transport=refuse, sleep=no_sleep).check()
        self.assertFalse(health.ok)
        self.assertIn("Inloggningen fungerar", health.text)
        self.assertIn("producent", health.text)

    def test_a_rejected_login_is_an_error_with_the_explanation(self):
        def reject(method, url, headers, body, authcfg):
            return ngp.Response(401, {}, b"{}")

        config = ngp.NgpConfig("ver", ngp.VER_BASE, ngp.VER_TOKEN, "fel")
        health = ngp.NgpClient(config, transport=reject, sleep=no_sleep).check()
        self.assertFalse(health.ok)
        self.assertIn("Inloggningen avvisades", health.text)


class SettingsDialogTests(SettingsTests):
    def dialog(self):
        with mock.patch.object(settings, "auth_configs", return_value=[("abc1234", "NGP-nyckel"), ("def5678", "Annan")]):
            dialog = SettingsDialog()
        self.addCleanup(dialog.deleteLater)
        return dialog

    def pick(self, combo, data):
        combo.setCurrentIndex(combo.findData(data))

    def test_the_dialog_has_a_tab_each_for_production_and_verification(self):
        dialog = self.dialog()
        self.assertEqual(dialog.windowTitle(), "Inställning anslutning NGP")
        self.assertEqual([dialog.tabs.tabText(i) for i in range(dialog.tabs.count())], ["Produktion", "Verifiering"])
        self.assertEqual([dialog.ngp_env.itemText(i) for i in range(dialog.ngp_env.count())], ["Produktion", "Verifiering"])
        tab = dialog.delivery["prod"]
        self.assertEqual([tab.auth.itemData(i) for i in range(tab.auth.count())], ["", "abc1234", "def5678"])
        self.assertIn("Grundläggande autentisering", tab.note.text())
        self.assertIn("producent", tab.note.text())

    def test_every_tab_starts_with_the_addresses_of_its_environment_and_is_not_yet_checked(self):
        dialog = self.dialog()
        self.assertEqual((dialog.delivery["prod"].base.text(), dialog.delivery["prod"].token.text()), (ngp.PROD_BASE, ngp.PROD_TOKEN))
        self.assertEqual((dialog.delivery["ver"].base.text(), dialog.delivery["ver"].token.text()), (ngp.VER_BASE, ngp.VER_TOKEN))
        for tab in dialog.delivery.values():
            self.assertIn("Inte kontrollerad", tab.status.text())

    def test_the_standard_addresses_can_be_restored(self):
        dialog = self.dialog()
        tab = dialog.delivery["prod"]
        tab.base.setText("https://fel")
        tab.token.setText("https://fel/token")
        tab.reset.click()
        self.assertEqual((tab.base.text(), tab.token.text()), (ngp.PROD_BASE, ngp.PROD_TOKEN))

    def test_saving_writes_the_settings_of_every_environment_and_the_active_one(self):
        dialog = self.dialog()
        self.pick(dialog.delivery["prod"].auth, "abc1234")
        self.pick(dialog.delivery["ver"].auth, "def5678")
        dialog.delivery["ver"].token.setText("https://annan/token")
        self.pick(dialog.ngp_env, "prod")
        dialog.accept()
        config = settings.ngp_config()
        self.assertEqual((config.environment, config.authcfg), ("prod", "abc1234"))
        ver = settings.ngp_environment_config("ver")
        self.assertEqual((ver.authcfg, ver.token_url), ("def5678", "https://annan/token"))

    def test_the_saved_settings_are_shown_when_reopened(self):
        settings.set_ngp_config(ngp.NgpConfig("prod", ngp.PROD_BASE, ngp.PROD_TOKEN, "abc1234"))
        settings.set_ngp_config(ngp.NgpConfig("ver", ngp.VER_BASE, ngp.VER_TOKEN, "borttagen"))
        settings.set_ngp_active("prod")
        dialog = self.dialog()
        self.assertEqual(dialog.ngp_env.currentData(), "prod")
        self.assertEqual(dialog.delivery["prod"].auth.currentData(), "abc1234")
        self.assertEqual(dialog.delivery["ver"].auth.currentData(), "borttagen", "en borttagen konfiguration visas ändå")

    def test_an_earlier_own_address_moves_to_the_verification_tab(self):
        settings.set_ngp_config(ngp.NgpConfig("egen", "https://min.server/api", "", "cfg"))
        settings.set_ngp_active("egen")
        dialog = self.dialog()
        self.assertEqual(dialog.ngp_env.currentData(), "ver")
        self.assertEqual((dialog.delivery["ver"].base.text(), dialog.delivery["ver"].token.text()), ("https://min.server/api", ""))

    def test_checking_a_tab_shows_the_answer_in_the_tab_and_on_its_label(self):
        dialog = self.dialog()
        self.pick(dialog.delivery["prod"].auth, "abc1234")
        good, bad = mock.Mock(), mock.Mock()
        good.check.return_value = ngp.Health(True, "Aktiv: tjänsten är UP och inloggningen fungerar.")
        bad.check.return_value = ngp.Health(False, "Ingen kontakt med servern")
        with mock.patch.object(dialog, "_client", return_value=good) as client:
            dialog.delivery["prod"].check.click()
        self.assertEqual(client.call_args[0][0].environment, "prod", "kontrollen gäller flikens miljö")
        self.assertIn("Aktiv", dialog.delivery["prod"].status.text())
        self.assertIn(theme.colour("good"), dialog.delivery["prod"].status.text())
        self.assertIn("Inte kontrollerad", dialog.delivery["ver"].status.text(), "den andra fliken är orörd")
        with mock.patch.object(dialog, "_client", return_value=bad):
            dialog.delivery["prod"].check.click()
        self.assertIn("Ingen kontakt", dialog.delivery["prod"].status.text())
        self.assertFalse(dialog.delivery["prod"].health.ok)

    def test_check_all_skips_connections_without_a_key(self):
        dialog = self.dialog()
        self.pick(dialog.delivery["ver"].auth, "abc1234")
        asked = []

        class Fake:
            def __init__(self, config):
                asked.append(config.environment)

            def check(self):
                return ngp.Health(True, "Aktiv")

        dialog._client = Fake
        dialog.check_all_button.click()
        self.assertEqual(asked, ["ver"], "bara Verifiering har en nyckel")


class DeliveryDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app()

    def delivery(self, kind="valideringsfel", cases=None):
        report = ngp.Report.parse({"tests": 3, "failures": 1, "warnings": 1, "testcase": cases or [
            {"id": "5.2-01", "label": "Beslutsinformation ska finnas.", "status": "FAILURE", "message": ["saknas"]},
            {"id": "5.1-07", "label": "Beteckning", "status": "WARNING", "message": ["Beteckning saknas"]},
            {"id": "6.1-02", "label": "Geometri", "status": "OK"}]})
        return ngp.Delivery("0f0e0d0c-0b0a-4090-8080-070605040302", "plan", ngp.Status(kind, "t"), report)

    def dialog(self, delivery, refresh=None):
        dialog = DeliveryDialog(delivery, "Verifiering", refresh)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_the_status_is_explained_and_only_problems_are_listed(self):
        dialog = self.dialog(self.delivery())
        self.assertIn("Valideringsfel", dialog.status.text())
        self.assertIn("leverera igen", dialog.status.text())
        rows = [dialog.list.item(i).text() for i in range(dialog.list.count())]
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[0].startswith("✘  [5.2-01] Beslutsinformation ska finnas."))
        self.assertIn("saknas", rows[0])
        self.assertTrue(rows[1].startswith("▲"))
        self.assertIn("3 kontroller: 1 fel, 1 varningar", dialog.summary.text())
        self.assertIn("Verifiering", dialog.info.text())
        self.assertIn("0f0e0d0c", dialog.info.text())

    def test_a_clean_report_says_everything_passed(self):
        dialog = self.dialog(self.delivery("publicerad", [{"id": "a", "label": "l", "status": "OK"}]))
        self.assertIn("Publicerad", dialog.status.text())
        self.assertEqual(dialog.list.item(0).text(), "✔  Alla kontroller gick igenom.")

    def test_a_delivery_without_a_report_says_so(self):
        dialog = self.dialog(ngp.Delivery("id", "plan", ngp.Status("mottagen", "t")))
        self.assertEqual(dialog.summary.text(), "Ingen valideringsrapport än.")
        self.assertEqual(dialog.list.count(), 0)

    def test_the_error_message_of_the_status_is_shown(self):
        dialog = self.dialog(ngp.Delivery("id", "plan", ngp.Status("fel", "t", "Något gick sönder")))
        self.assertIn("Något gick sönder", dialog.status.text())

    def test_refresh_shows_the_new_status_or_the_error(self):
        newer = self.delivery("publicerad", [{"id": "a", "label": "l", "status": "OK"}])
        dialog = self.dialog(self.delivery("validerad"), refresh=lambda: newer)
        dialog.btn_refresh.click()
        self.assertIn("Publicerad", dialog.status.text())
        failing = self.dialog(self.delivery(), refresh=mock.Mock(side_effect=ngp.NgpError("Ingen kontakt")))
        failing.btn_refresh.click()
        self.assertEqual(failing.summary.text(), "Ingen kontakt")

    def test_there_is_no_refresh_button_without_a_callback(self):
        self.assertTrue(self.dialog(self.delivery()).btn_refresh.isHidden())

    def test_the_confirmation_names_the_environment_the_producer_and_the_consequences(self):
        text = confirmation_text(ngp.environment_config("ver", "x"), "Kv Väktaren", "Eskilstuna", "0484", 0, False)
        for expected in ("Kv Väktaren", "Eskilstuna", "0484", "Verifiering", ngp.VER_BASE, "kan inte ångras"):
            self.assertIn(expected, text)
        self.assertNotIn("produktionsmiljön", text)

    def test_text_in_the_confirmation_cannot_inject_markup(self):
        config = ngp.NgpConfig(environment="egen", base_url="https://x.example/<i>api</i>", token_url="", authcfg="x")
        text = confirmation_text(config, "<b>Falsk</b> & <a href='x'>plan</a>", "<u>Kommun</u>", "0484", 0, False)
        self.assertIn("&lt;b&gt;Falsk&lt;/b&gt; &amp; &lt;a href=&#x27;x&#x27;&gt;plan&lt;/a&gt;", text)
        self.assertIn("&lt;u&gt;Kommun&lt;/u&gt;", text)
        self.assertIn("https://x.example/&lt;i&gt;api&lt;/i&gt;", text)
        self.assertNotIn("<i>", text)
        self.assertNotIn("<u>", text)

    def test_production_errors_and_resuming_are_stated_plainly(self):
        text = confirmation_text(ngp.environment_config("prod", "x"), "", "Eskilstuna", "0484", 3, True)
        self.assertIn("produktionsmiljön", text)
        self.assertIn("publiceras i geodatakatalogen", text)
        self.assertIn("3 fel", text)
        self.assertIn("laddas upp igen", text)
        self.assertIn("utan namn", text)
