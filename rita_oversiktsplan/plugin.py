"""Pluginets huvudklass: meny, verktygsfält och kommandon.

Arbetsgången är som i Rita Detaljplan: man ritar först en yta, linje eller punkt (den hamnar i lagren under *Att
tilldela*), och ger den sedan innehåll med verktyget *Tilldela innehåll*. Det som gäller hela planen ställs in under
*Planens uppgifter*. *Avsluta redigering* (disketten) sparar eller förkastar ändringarna, som i Rita Detaljplan."""
from __future__ import annotations

import dataclasses
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Optional

import json
import tempfile

from qgis.core import (Qgis, QgsApplication, QgsCoordinateTransform, QgsCsException, QgsMessageLog, QgsPointXY,
                       QgsProject, QgsProviderRegistry, QgsRectangle, QgsSettings, QgsTask, QgsVectorLayer)
from qgis.PyQt.QtCore import Qt, QTimer, QUrl
from qgis.PyQt.QtGui import QCursor, QDesktopServices, QIcon
from qgis.PyQt.QtWidgets import QAction, QFileDialog, QMenu
from qgis.PyQt import sip

from .core import (archive, checkout, content, editing, export_lm, geopackage, importer, model, relations, settings,
                   kommunyta, riksintressen, storage, styles, symbol_settings, underlag, utbyggnad)
from .core import documents, hajk, kartval, origo, utseende, webbkarta
from .core import ngp_client as ngp
from .core import progress
from .core.recent_plans import RecentPlan, RecentPlans
from .core.undo import UndoHistory
from .core.preview_server import PreviewServer
from .core.project import (PLAN_PROPERTY, PlanError, active_plan_group, draft_layers, find_plan_group, is_read_only, layer_in_group,
                           load_plan, plan_groups, plan_storage)
from .gui.about_dialog import AboutDialog
from .gui.andring_dialog import AndringDialog
from .gui.archive_dialog import ArchiveDialog, build_archive
from .gui.check_panel import dress_panel
from .gui.dialog_window import MessageBox as QMessageBox
from .gui.topografi_dialog import TopografiDialog
from .gui.riksintressen_dialog import RiksintressenDialog, qgis_get
from .gui.assign_dialog import AssignDialog
from .gui.assign_tool import AssignTool
from .gui.checkout_actions import CheckoutActions
from .gui.copy_tool import CopyTool
from .gui.delivery_dialog import DeliveryDialog, confirmation_text
from .gui.dock import add_panel, raise_panel, remove_panel
from .gui.export_dialog import ExportDialog
from .gui.import_dialog import ImportDialog
from .gui.messages import push
from .gui.new_plan_dialog import DATABASE, NewPlanDialog
from .gui.plan_info_dialog import PlanInfoDialog
from .gui.problem_panel import ProblemPanel
from .gui.progress_window import busy
from .gui.recent_menu import RecentMenu
from .gui.richtext import plain as plain_widget
from .gui.database_manager_dialog import DatabaseManagerDialog
from .gui.select_tool import SelectTool
from .gui.settings_dialog import SettingsDialog
from .gui.symbol_dialog import SymbolDialog
from .gui.undo_actions import UndoActions
from .gui.webbkarta_dialog import HAJK, ORIGO, WebbkartaDialog
from .gui.toolbar import PlanToolBar
from .gui.icons import icon

MENU = "&Rita Översiktsplan"


class Outcome(Enum):
    """Hur det gick med en plan som öppnades ur databasen."""
    CHECKED_OUT = "utcheckad"
    READ_ONLY = "skrivskyddad"
    LOCKED = "utcheckad av någon annan"
    PROTECTED = "skyddad mot ändringar"
    ERROR = "kunde inte läsas"


@dataclasses.dataclass(frozen=True)
class OpenResult:
    plan_id: str
    outcome: Outcome
    locked_by: str = ""  # vem som har planen utcheckad (bara när utfallet är LOCKED)
    protected_by: str = ""  # vem som har skrivskyddat planen (bara när utfallet är PROTECTED)

    @property
    def loaded(self) -> bool:
        return self.outcome is not Outcome.ERROR
TITLE = "Rita Översiktsplan"
BRAND_ICON = Path(__file__).parent / "icon.svg"
RECENT_PLANS = "rita_oversiktsplan/senaste_planer"
WEBBKARTA_WMS = "rita_oversiktsplan/webbkarta_wms"  # förra Origo-exportens WMS-adress och arbetsyta
WEBBKARTA_WORKSPACE = "rita_oversiktsplan/webbkarta_arbetsyta"
WEBBKARTA_HAJK = "rita_oversiktsplan/webbkarta_hajk"  # förra Hajk-exportens adress till Hajk och kartans namn
WEBBKARTA_HAJK_MAP = "rita_oversiktsplan/webbkarta_hajk_karta"
# förra Origo- eller Hajk-exportens koordinatsystem och bakgrundskarta (typ, WMS-adress, lager och upphov)
WEBBKARTA_PROJECTION = "rita_oversiktsplan/webbkarta_koordinatsystem"
WEBBKARTA_BACKGROUND = "rita_oversiktsplan/webbkarta_bakgrund"
WEBBKARTA_BACKGROUND_URL = "rita_oversiktsplan/webbkarta_bakgrund_wms"
WEBBKARTA_BACKGROUND_LAYER = "rita_oversiktsplan/webbkarta_bakgrund_lager"
WEBBKARTA_BACKGROUND_CREDIT = "rita_oversiktsplan/webbkarta_bakgrund_upphov"
# webbkartans utseende (förra gångens): logotyp och färger för alla planer, rubriken per plan (+ planens identitet)
WEBBKARTA_LOGO = "rita_oversiktsplan/webbkarta_logotyp"
WEBBKARTA_BAR = "rita_oversiktsplan/webbkarta_toppfarg"
WEBBKARTA_ACCENT = "rita_oversiktsplan/webbkarta_accentfarg"
WEBBKARTA_HEIGHT = "rita_oversiktsplan/webbkarta_topphojd"
WEBBKARTA_TEXT = "rita_oversiktsplan/webbkarta_rubrikfarg"
WEBBKARTA_FONT = "rita_oversiktsplan/webbkarta_typsnitt"
WEBBKARTA_TITLE_SIZE = "rita_oversiktsplan/webbkarta_rubrikstorlek"
WEBBKARTA_LOGO_SIZE = "rita_oversiktsplan/webbkarta_logostorlek"
WEBBKARTA_FONT_FILE = "rita_oversiktsplan/webbkarta_typsnittsfil"
WEBBKARTA_TITLE = "rita_oversiktsplan/webbkarta_rubrik/"
NO_PLAN = "Ingen översiktsplan är öppen. Skapa en med Ny översiktsplan eller öppna en befintlig."


class OversiktsplanPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.actions: list[QAction] = []
        self.toolbar: PlanToolBar | None = None
        self.map_tools: dict = {}  # kartverktygen (assign, select, copy), skapas när de används första gången
        self.copy_source: Optional[content.Candidate] = None  # Kopiera innehåll: objektet man kopierar från
        self.copy_assignment: Optional[content.Assignment] = None
        self.relate_source: Optional[content.Candidate] = None  # Berör annat innehåll: innehållet man utgår från
        self.history: Optional[UndoHistory] = None  # ångra hela åtgärder, se core.undo
        self.undo_actions: Optional[UndoActions] = None
        self.last_assignment: dict[str, content.Assignment] = {}  # geometri -> senaste valet i Tilldela innehåll
        self.check_panel = self.check_dock = None  # Kontrollera planen
        self._check_group = None  # planen som kontrollen senast gällde
        self._panel_plan: Optional[str] = None
        self.recent = RecentPlans(RECENT_PLANS)  # senaste planer, i menyn under Öppna
        self._recent_plan: Optional[str] = None  # planen som senast lades i listan
        self.status_text = ""
        self._status_timer = QTimer()  # en gång per åtgärd: planens lager läggs till och öppnas ett i taget
        self._status_timer.setSingleShot(True)
        self._status_timer.setInterval(150)
        self._status_timer.timeout.connect(self._update_status)
        self.document_window = None  # programmet Skapa bokmärken i planhandling, om det är öppet
        self.preview = PreviewServer()  # förhandsvisningen av webbkartan (bara på den egna datorn)
        self._tasks: list = []  # leveranser till NGP som pågår i bakgrunden
        self._commit_slots: dict[str, partial] = {}  # lager-id -> åtgärd vid sparande, för checkpointen
        self._checkpoint_paths: set[str] = set()  # GeoPackage-filer som väntar på checkpoint
        self.checkout = CheckoutActions(lambda text, warning: (self._warn if warning else self._info)(text),
                                        iface.mainWindow(), after=self.refresh_tools)

    @property
    def assign_tool(self) -> Optional[AssignTool]:
        return self.map_tools.get("assign")

    # -- livscykel ----------------------------------------------------------------
    def initGui(self):  # noqa: N802 - namnet krävs av QGIS
        self.history = UndoHistory()
        self.undo_actions = UndoActions(self.iface, self.history, self._plan_key, self._info)
        self.toolbar = PlanToolBar(self.iface, self, self.iface.mainWindow())
        self.toolbar.groups.button_for(self.toolbar.act_open).set_whole_menu(
            RecentMenu(self.recent, storage.postgis_connections, self.open_plan_file, self.open_database_manager,
                       self.open_recent, self.toolbar))
        self.iface.addToolBar(self.toolbar)
        self.toolbar.register_shortcuts(self.iface.mainWindow())  # genvägar i Inställningar → Kortkommandon
        self.history.changed.connect(self._plan_edited)
        if hasattr(self.iface, "currentLayerChanged"):  # knapparna följer planen man arbetar med
            self.iface.currentLayerChanged.connect(self.refresh_tools)
        project = QgsProject.instance()
        project.readProject.connect(self.project_read)
        project.projectSaved.connect(self.remember_plan)  # projektfilen öppnas med planen nästa gång
        project.layersAdded.connect(self._watch_layers)
        project.layersRemoved.connect(self._refresh_later)
        self._watch_layers(list(project.mapLayers().values()))
        self.refresh_tools()

        self._add_action("Ny översiktsplan…", self.new_plan, icon("new.svg"))  # samma ikoner som i verktygsfältet
        self._add_action("Öppna översiktsplan…", self.open_plan, icon("open.svg"))
        self._add_action("Databashanteraren…", self.open_database_manager, icon("database.svg"))
        self._add_action("Importera geometri…", self.import_geometry, icon("import.svg"))
        self._add_action("Planens uppgifter…", self.open_info, icon("info.svg"))
        self.toolbar.shield.add(self._add_action("Kontrollera planen", self.open_check))
        self._add_action("Ändring av översiktsplanen…", self.open_andring, icon("change_plan.svg"))
        self._add_action("Hämta riksintressen…", self.fetch_riksintressen, icon("riksintressen.svg"))
        self._add_action("Skapa kommunens ställningstagande för markerade riksintressen", self.create_positions, icon("position.svg"))
        self._add_action("Markanvändning från Topografi 10…", self.open_topografi, icon("topografi.svg"))
        self._add_action("Leverans och export…", self.export_plan, icon("export.svg"))
        self._add_action("Skapa arkivpaket…", self.open_archive, icon("archive.svg"))
        self._add_action("Kontrollera arkivpaket…", self.verify_archive, icon("archive_check.svg"))
        self._add_action("Inställning anslutning NGP…", self.open_settings, icon("settings.svg"))
        self._add_action("Symbolhanteraren…", self.open_symbols, icon("symbols.svg"))
        self._add_action("Spara stilar för GeoServer (SLD)…", self.export_sld, icon("style_export.svg"))
        self._add_action("Skapa bokmärken i planhandling…", self.open_document, icon("planhandling.svg"))
        self._add_action("Webbkarta…", self.open_webbkarta, icon("webbkarta.svg"))
        self._add_action("Spara alla redigeringar", self.save_all, icon("save.svg"))
        self.iface.addPluginToMenu(MENU, self._separator())
        toggle = self.toolbar.toggleViewAction()  # visa eller dölj verktygsfältet, som i QGIS lista över verktygsfält
        self.iface.addPluginToMenu(MENU, toggle)
        self.actions.append(toggle)
        self.iface.addPluginToMenu(MENU, self._separator())
        self._add_action("Om Rita Översiktsplan…", self.open_about, icon("about.svg"))
        self._brand_menu()
        self.iface.currentThemeChanged.connect(self._theme_changed)

    def _theme_changed(self, *_) -> None:
        """QGIS har bytt tema: färgerna följer med utan omstart."""
        if self.check_panel is not None:
            dress_panel(self.check_panel)

    def unload(self):
        self.iface.currentThemeChanged.disconnect(self._theme_changed)
        self.preview.stop()
        if self.undo_actions is not None:
            try:
                self.history.changed.disconnect(self._plan_edited)
            except TypeError:  # redan frånkopplad
                pass
            self.undo_actions.close()
        remove_panel(self.iface, self.check_dock)
        self.check_panel = self.check_dock = None
        self._status_timer.stop()
        self._show_status("")
        project = QgsProject.instance()
        for signal, slot in ((project.readProject, self.project_read), (project.projectSaved, self.remember_plan),
                             (project.layersAdded, self._watch_layers),
                             (project.layersRemoved, self._refresh_later)):
            try:
                signal.disconnect(slot)
            except TypeError:
                pass
        for layer in project.mapLayers().values():
            if isinstance(layer, QgsVectorLayer):
                for signal in (layer.editingStarted, layer.editingStopped):
                    try:
                        signal.disconnect(self.refresh_tools)
                    except TypeError:
                        pass
                if layer.id() in self._commit_slots:
                    try:
                        layer.afterCommitChanges.disconnect(self._commit_slots[layer.id()])
                    except TypeError:
                        pass
        self._commit_slots.clear()
        if hasattr(self.iface, "currentLayerChanged"):
            try:
                self.iface.currentLayerChanged.disconnect(self.refresh_tools)
            except TypeError:
                pass
        for name in tuple(self.map_tools):
            self._set_tool(name, False)
        window = self._document_window()
        if window is not None:
            window.session.dirty = False  # pluginet stängs: fråga inte
            window.close()
        self.document_window = None
        for action in self.actions:
            self.iface.removePluginMenu(MENU, action)
        self.actions.clear()
        if self.toolbar is not None:
            self.toolbar.unregister_shortcuts()
            main_window = self.iface.mainWindow()
            if main_window is not None:
                main_window.removeToolBar(self.toolbar)
            self.toolbar.deleteLater()
            self.toolbar = None

    # -- planen -------------------------------------------------------------------
    def _save_project_file(self, qgz: Path) -> str:
        """Sparar det öppna projektet som den nya planens projektfil (som i Rita Detaljplan), så att man inte behöver
        spara det separat. Ett projekt som redan är sparat som något annat (planen lades till i ett befintligt
        projekt) rörs inte. Returnerar en mening om vad som hände, eller tom text."""
        project = QgsProject.instance()
        if project.fileName():
            return ""
        if project.write(str(qgz)):
            return f" Projektet är sparat som {qgz.name}."
        self._warn(f"Kunde inte spara projektfilen {qgz}: {project.error()}")
        return ""

    def new_plan(self):
        dialog = NewPlanDialog(self.iface.mainWindow())
        if not dialog.exec():
            return
        qgz = dialog.project_file()
        if qgz.exists() and not QgsProject.instance().fileName():
            self._warn(f"Det finns redan en projektfil som heter {qgz.name} i mappen. Välj ett annat filnamn.")
            return
        plan, area_note = self._with_municipality_area(dialog.plan(), dialog.municipality_area.isChecked())
        if dialog.destination() == DATABASE:
            connection, schema, plan_id = dialog.database_target()
            try:
                target = storage.create_postgis_plan(connection, schema, plan_id, plan)
            except (storage.PostgisError, OSError, RuntimeError, ValueError) as exc:
                self._warn(f"Kunde inte skapa översiktsplanen i databasen: {exc}")
                return
            if self._load(target):
                self._info(f"Skapade planen {plan_id} i schemat {schema}.{area_note} Den är skrivskyddad i databasen: "
                           "checka ut den för att rita." + self._save_project_file(qgz))
            return
        target = dialog.target()
        try:
            geopackage.create_geopackage(target, plan)
        except FileExistsError:
            self._warn(f"Det finns redan en fil som heter {target.name} i mappen. Välj ett annat filnamn.")
            return
        except (OSError, RuntimeError, ValueError) as exc:
            self._warn(f"Kunde inte skapa översiktsplanen: {exc}")
            return
        if self._load(target):
            self._info(f"Skapade {target.name}.{area_note} Rita en yta, linje eller punkt och ge den innehåll med "
                       "Tilldela innehåll." + self._save_project_file(qgz))

    def _with_municipality_area(self, plan: geopackage.NewPlan, wanted: bool) -> tuple[geopackage.NewPlan, str]:
        """Planen med kommunens yta som plangeometri (om den önskas och går att hämta), och en mening om vad som
        hände. Går den inte att hämta skapas planen ändå, utan plangeometri."""
        if not wanted:
            return plan, ""
        try:
            with busy(self.iface.mainWindow(), "Skapar planen"):
                progress.report("Hämtar kommunens yta från SCB", now=True)
                shapes = kommunyta.fetch_municipality(qgis_get, plan.kommunkod, plan.epsg)
        except (riksintressen.FetchError, ValueError, OSError) as exc:
            self._warn(f"Kunde inte hämta kommunens yta: {exc} Planen skapas utan plangeometri; rita den själv.")
            return plan, " Kommunens yta kunde inte hämtas, så plangeometrin saknas."
        return dataclasses.replace(plan, plan_area=tuple(shapes)), " Kommunens yta är plangeometri."

    def open_plan(self):
        """Öppnar en plan från en fil, eller (om QGIS har PostgreSQL-anslutningar) från en databas."""
        source = self._ask_open_source() if storage.postgis_connections() else "file"
        if source == "database":
            self.open_database_manager()
            return
        if source == "file":
            self.open_plan_file()

    def open_plan_file(self):
        path, _ = QFileDialog.getOpenFileName(self.iface.mainWindow(), "Öppna översiktsplan", "",
                                              "GeoPackage (*.gpkg)")
        if path and self._load(Path(path)):
            self._info(f"Öppnade {Path(path).name}.")

    # -- senaste planer ----------------------------------------------------------------
    def remember_plan(self) -> None:
        """Lägger den aktiva planen överst bland de senaste planerna. En utcheckad plan hör till databasen, inte till den
        lokala kopian."""
        group = active_plan_group(QgsProject.instance(), self.iface.activeLayer())
        if group is None:
            return
        key = group.customProperty(PLAN_PROPERTY)
        source = checkout.db_storage(group)
        where = {"path": key} if source is None else {
            "connection": source.connection_name, "schema": source.schema, "plan_id": source.plan_id}
        feature = content.plan_feature(group)
        values = {name: str(content.plain(feature[field]) or "") if feature is not None else "" for name, field in
                  (("name", "planens_titel"), ("kommun", "kommunnamn"), ("status", "planhandelse_varde"))}
        values["name"] = values["name"] or (Path(key).stem if source is None else source.name)
        self.recent.add(RecentPlan(**values, **where, project=QgsProject.instance().fileName()))
        self._recent_plan = key

    def _activate_loaded(self, source) -> bool:
        group = find_plan_group(QgsProject.instance(), source)
        if group is None:
            return False
        if group != active_plan_group(QgsProject.instance(), self.iface.activeLayer()):
            self.iface.setActiveLayer(content.plan_layer(group))
        self.refresh_tools()
        self.remember_plan()
        self._info(f"{group.name()} är öppen och aktiv.")
        return True

    def open_recent(self, recent: RecentPlan) -> None:
        """Öppnar en av de senaste planerna. Är den redan öppen blir den aktiv. Är kartan tom öppnas projektet planen låg i,
        så att bakgrundskartan kommer med. Annars läggs planen till i det öppna projektet."""
        source = (storage.PostgisStorage(recent.connection, recent.schema, recent.plan_id) if recent.in_database
                  else Path(recent.path))
        if self._activate_loaded(source):
            return
        project = QgsProject.instance()
        if recent.project and not project.mapLayers() and not project.isDirty() and Path(recent.project).is_file():
            self.iface.addProject(recent.project)
            if self._activate_loaded(source):
                return
        if recent.in_database:
            self._report_database_plans([self._open_one_database_plan(recent.connection, recent.schema, recent.plan_id,
                                                                      False)])
        elif self._load(source):
            self._info(f"Öppnade {source.name}.")

    def open_database_manager(self) -> bool:
        """Databashanteraren: planerna i en PostGIS-databas. Härifrån öppnas planer (utcheckade eller skrivskyddade), och
        planer importeras, exporteras, kopieras och tas bort (det sista sköter dialogen själv)."""
        dialog = DatabaseManagerDialog(self.iface.mainWindow())
        if not dialog.exec() or not dialog.selections():
            return False
        selections = dialog.selections()
        want_checkout = dialog.checkout_requested is True
        canvas = self.iface.mapCanvas()
        # Kartan ritas inte om medan planerna läses in: vid utcheckning pekas lagren om till den lokala kopian, och med
        # flera planer ritas den annars om efter varje plan.
        freeze = want_checkout or len(selections) > 1
        if freeze:
            canvas.freeze(True)
        try:
            results = []
            for connection, schema, plan_id in selections:
                results.append(self._open_one_database_plan(connection, schema, plan_id, want_checkout))
                if want_checkout and self.checkout.cancelled:
                    break  # avbröt utcheckningen: hämta inte resten heller
        finally:
            if freeze:
                canvas.freeze(False)
                canvas.refresh()
        self._report_database_plans(results)
        return any(result.loaded for result in results)

    def _open_one_database_plan(self, connection: str, schema: str, plan_id: str, want_checkout: bool) -> OpenResult:
        """Läser in en plan ur databasen (och checkar ut den om användaren bad om det)."""
        plan = storage.PostgisStorage(connection, schema, plan_id)
        with busy(self.iface.mainWindow(), "Öppnar planen"):
            progress.report(f"Läser {plan_id} ur databasen", now=True)
            loaded = self._load(plan)
        if not loaded:
            return OpenResult(plan_id, Outcome.ERROR)
        lock = checkout.read_lock(plan)
        protection = checkout.read_protection(plan)
        group = find_plan_group(QgsProject.instance(), plan)
        if protection is not None:  # en skrivskyddad plan checkas inte ut, även om användaren bad om det
            return OpenResult(plan_id, Outcome.PROTECTED, protected_by=protection.describe())
        if want_checkout and group is not None and (lock is None or checkout.is_own_lock(lock)):
            # Användaren bad om utcheckning i dialogen: ingen ny fråga.
            if self.checkout.check_out(group, ask=False):
                return OpenResult(plan_id, Outcome.CHECKED_OUT)
        if lock is not None:
            return OpenResult(plan_id, Outcome.LOCKED, lock.describe())
        return OpenResult(plan_id, Outcome.READ_ONLY)

    def _report_database_plans(self, results: list[OpenResult]) -> None:
        loaded = [r for r in results if r.loaded]
        if not loaded:
            return  # felen är redan visade
        if len(results) == 1:
            result = results[0]
            if result.outcome is Outcome.LOCKED:
                self._warn(f"Öppnade planen {result.plan_id}, men den är utcheckad av {result.locked_by} och därför "
                           "skrivskyddad.")
            elif result.outcome is Outcome.PROTECTED:
                self._warn(f"Öppnade planen {result.plan_id}, men den är skrivskyddad ({result.protected_by}). Bryt "
                           "skrivskyddet i Databashanteraren för att kunna redigera den.")
            elif result.outcome is Outcome.READ_ONLY:
                self._info(f"Öppnade planen {result.plan_id} från databasen. Den är skrivskyddad: checka ut den för "
                           "att rita.")
            return
        out = sum(1 for r in loaded if r.outcome is Outcome.CHECKED_OUT)
        text = f"Öppnade {len(loaded)} planer från databasen"
        text += f", {out} utcheckade" if out else ""
        text += f" och {len(loaded) - out} skrivskyddade." if len(loaded) > out else "."
        self._info(text + " Den senast öppnade planen är den aktiva.")
        for result in loaded:
            if result.outcome is Outcome.LOCKED:
                self._warn(f"{result.plan_id} är utcheckad av {result.locked_by} och därför skrivskyddad.")
            elif result.outcome is Outcome.PROTECTED:
                self._warn(f"{result.plan_id} är skrivskyddad ({result.protected_by}).")

    def _ask_open_source(self) -> Optional[str]:
        """En liten meny vid muspekaren (som i Rita Detaljplan): fil eller databas."""
        menu = QMenu(self.iface.mainWindow())
        file_action = menu.addAction(icon("open.svg"), "Lokal fil (GeoPackage)…")
        db_action = menu.addAction(icon("checkout.svg"), "PostGIS-databas…")
        chosen = menu.exec(QCursor.pos())
        return "file" if chosen is file_action else "database" if chosen is db_action else None

    # -- checka ut och in -------------------------------------------------------------
    def toggle_checkout(self) -> bool:
        """Knappen Checka ut / Checka in, beroende på var planen ligger just nu."""
        group = self._group()
        if group is None:
            return False
        state = checkout.state(group)
        if state == checkout.LOCAL:
            for name in tuple(self.map_tools):
                self._set_tool(name, False)
            return self.checkout.check_in(group)
        if state == checkout.DATABASE:
            return self.checkout.check_out(group)
        self._info("Planen ligger i en fil och behöver inte checkas ut.")
        return False

    def project_read(self, *_) -> None:
        """Ett sparat projekt öppnas: planer som läses direkt från databasen ska vara skrivskyddade."""
        for group in plan_groups(QgsProject.instance()):
            checkout.enforce_read_only(group)
        self.refresh_tools()

    def _refresh_later(self, *_) -> None:
        """Lager tas bort (till exempel när projektet töms): uppdatera knapparna först när det är klart, inte mitt i."""
        QTimer.singleShot(0, self.refresh_tools)

    def _watch_layers(self, layers) -> None:
        """Knapparna som kräver en redigeringssession följer lagrens redigeringsläge."""
        for layer in layers:
            if isinstance(layer, QgsVectorLayer):
                layer.editingStarted.connect(self.refresh_tools)
                layer.editingStopped.connect(self.refresh_tools)
                if layer.id() not in self._commit_slots:
                    slot = partial(self._checkpoint_later, layer.id())
                    self._commit_slots[layer.id()] = slot
                    layer.afterCommitChanges.connect(slot)
        self.refresh_tools()

    def _checkpoint_later(self, layer_id: str, *_) -> None:
        """Efter sparade ändringar: skriver in GeoPackage-filens WAL-fil i själva filen, så att en kopia av bara
        ``.gpkg``-filen blir komplett. En gång per varv i händelseslingan, eftersom ett sparande ger en incheckning per lager."""
        layer = QgsProject.instance().mapLayer(layer_id)
        if layer is None or layer.providerType() != "ogr":
            return
        path = QgsProviderRegistry.instance().decodeUri("ogr", layer.source()).get("path")
        if path and path.lower().endswith(".gpkg"):
            if not self._checkpoint_paths:
                QTimer.singleShot(0, self._checkpoint)
            self._checkpoint_paths.add(path)

    def _checkpoint(self) -> None:
        paths, self._checkpoint_paths = self._checkpoint_paths, set()
        for path in paths:
            geopackage.checkpoint(path)

    def refresh_tools(self, *_) -> None:
        """Gråar knappar som inte kan användas just nu: allt utom Ny och Öppna kräver en öppen plan, och att rita,
        importera, tilldela och kopiera kräver att redigeringen är påbörjad (pennan)."""
        if self.toolbar is None:
            return
        self._watch_history()
        group = active_plan_group(QgsProject.instance(), self.iface.activeLayer())
        is_editing = group is not None and editing.is_editing(group)
        if not is_editing:
            for name in ("assign", "copy", "relate"):
                if name in self.map_tools:
                    self._set_tool(name, False)
        key = group.customProperty(PLAN_PROPERTY) if group is not None else None
        self.toolbar.shield.follow(key)
        self.toolbar.set_state(group is not None, is_editing,
                               checkout.state(group) if group is not None else checkout.FILE)
        if key != self._panel_plan:
            self._panel_plan = key
            if self.check_panel is not None:
                self.check_panel.mark_stale()
        self._status_timer.start()
        self._apply_label_visibility()  # en plan som just lästs in har sina texter påslagna

    # -- statusraden och panelen --------------------------------------------------------
    def _plan_edited(self) -> None:
        """Något i planen har ändrats, ångrats eller sparats."""
        if self.toolbar.shield.changed():
            self.refresh_tools()  # tipset på knappen
        if self.check_panel is not None:
            self.check_panel.mark_stale()
        self._status_timer.start()

    def _update_status(self) -> None:
        group = active_plan_group(QgsProject.instance(), self.iface.activeLayer())
        self._show_status(self._status_text(group) if group is not None else "")
        if (group.customProperty(PLAN_PROPERTY) if group is not None else None) != self._recent_plan:
            self._recent_plan = None
            self.remember_plan()

    def _show_status(self, text: str) -> None:
        if text != self.status_text:
            self.status_text = text
            bar = self.iface.statusBarIface()
            if bar is not None:
                bar.showMessage(text, 0)

    @staticmethod
    def _status_text(group) -> str:
        """Läget i planen, i QGIS statusrad: vad som finns och vad som återstår."""
        parts = [f"Plan: {group.name()}"] if len(plan_groups(QgsProject.instance())) > 1 else []
        layers = {d.name: layer_in_group(group, d.name) for d in model.CONTENT_LAYERS}
        counts = {d.category.key: 0 for d in model.CONTENT_LAYERS}
        for layer_def in model.CONTENT_LAYERS:
            layer = layers[layer_def.name]
            counts[layer_def.category.key] += max(layer.featureCount(), 0) if layer is not None else 0
        if not counts.pop(model.PLAN_AREA_KEY, 0):
            parts.append("Plangeometri saknas")
        parts.append(f"Innehåll: {sum(counts.values())}")
        drafts = sum(max(layer.featureCount(), 0) for layer in draft_layers(group).values() if layer is not None)
        if drafts:
            parts.append(f"{drafts} att tilldela")
        if checkout.state(group) != checkout.DATABASE:  # en plan i databasen läses inte om i onödan
            plan = content.plan_feature(group)
            if plan is not None and not content.plain(plan["planhandelse_varde"]):
                parts.append("Planhändelse saknas")
        return "  ·  ".join(parts)

    def open_check(self) -> None:
        """Öppnar panelen Kontrollera planen, eller kör kontrollen igen om den redan är öppen."""
        if self._group() is None:
            return
        if self.check_panel is None:
            self.check_panel = ProblemPanel(self._run_check, self._show_problem)
            dress_panel(self.check_panel)
            self.check_dock = add_panel(self.iface, "Kontrollera planen", "RitaOversiktsplanKontroll", self.check_panel)
        else:
            self.check_panel.reload()
        raise_panel(self.check_dock)

    def _run_check(self) -> list[export_lm.Problem]:
        self._check_group = group = self._group()
        if group is None:
            return []
        try:
            return self._export(group)[1]
        except (OSError, ValueError, RuntimeError) as exc:
            self._warn(f"Kunde inte kontrollera planen: {exc}")
            return []

    def _export(self, group) -> tuple[dict, list[export_lm.Problem]]:
        """Planen i Lantmäteriets format och det kontrollen hittade, som också visas på skölden."""
        self.history.flush()  # ändringar som är på väg in i historiken är med i kontrollen
        collection, problems = export_lm.export(group)
        errors = sum(1 for p in problems if p.level == export_lm.FEL)
        self.toolbar.shield.checked(group.customProperty(PLAN_PROPERTY), errors, len(problems) - errors)
        self.refresh_tools()
        return collection, problems

    def _show_problem(self, problem: export_lm.Problem) -> None:
        if self._check_group in plan_groups(QgsProject.instance()):  # planen kan ha stängts sedan kontrollen
            self._show_feature(self._check_group, problem.layer, problem.fid)

    def _recheck(self) -> None:
        """Kontrollerar planen när den är sparad: skölden visar läget, och en öppen panel får objektens nya id."""
        if self.toolbar is None or self._plan_key() is None:  # planen eller pluginet hann stängas
            return
        if self.check_panel is not None and self.check_panel.isVisible():
            self.check_panel.reload()
        else:
            self._run_check()

    def _plan_key(self) -> Optional[str]:
        """Den aktiva planens nyckel i ångrahistoriken."""
        group = active_plan_group(QgsProject.instance(), self.iface.activeLayer())
        return group.customProperty(PLAN_PROPERTY) if group is not None else None

    def _watch_history(self) -> None:
        """Ångrahistoriken följer lagren i alla öppna planer, så att den finns kvar när man byter plan."""
        self.history.watch({group.customProperty(PLAN_PROPERTY): editing.plan_layers(group)
                            for group in plan_groups(QgsProject.instance())})
        self.undo_actions.refresh()

    def labels_hidden(self) -> bool:
        return self.toolbar is not None and self.toolbar.act_hide_labels.isChecked()

    def set_labels_hidden(self, hidden: bool) -> None:
        """Dölj texter (som i Rita Detaljplan): namnen på kartan är avstängda i alla öppna planer så länge knappen är
        nedtryckt."""
        self._apply_label_visibility(repaint=True)

    def _apply_label_visibility(self, repaint: bool = False) -> None:
        show = not self.labels_hidden()
        for group in plan_groups(QgsProject.instance()):
            for layer_def in model.CONTENT_LAYERS:
                layer = layer_in_group(group, layer_def.name)
                if layer is None or layer.labeling() is None:
                    continue
                if layer.labelsEnabled() != show:
                    layer.setLabelsEnabled(show)
                    layer.triggerRepaint()
                elif repaint:
                    layer.triggerRepaint()

    def _editable(self, group) -> bool:
        """En plan i databasen är skrivskyddad: erbjud att checka ut den. True om planen går att ändra."""
        if not is_read_only(group):
            return True
        return self.checkout.check_out(group)

    def open_info(self):
        """Planens uppgifter: planen, planhändelsen och standardvärdena för nytt innehåll. Sparas direkt med
        dialogens Spara-knapp."""
        group = self._group()
        if group is None:
            return
        try:
            info = content.read_plan_info(group)
        except ValueError as exc:
            self._warn(f"{exc}. Skapa planen på nytt med Ny översiktsplan.")
            return
        if not self._editable(group):
            return
        events = plan_storage(group).read_lookup(model.PLANHANDELSE_LOOKUP)
        try:
            current = underlag.read_underlag(group)
        except ValueError as exc:
            self._warn(str(exc))
            return
        stages = utbyggnad.read(group)
        dialog = PlanInfoDialog(info, events, self.iface.mainWindow(), current,
                                plan_storage(group).read_lookup(model.UNDERLAGSTYP_LOOKUP), stages)
        if not dialog.exec():
            return
        try:
            changed = content.write_plan_info(group, dialog.plan_info(), dialog.update_content.isChecked())
            if dialog.underlag() != current:
                underlag.save_underlag(group, dialog.underlag())
            new_stages = dialog.stages()
            if [stage for _, stage in new_stages] != stages:
                utbyggnad.write(group, [stage for _, stage in new_stages])
                utbyggnad.rename_in_plan(group, utbyggnad.renames(stages, new_stages))
                utbyggnad.refresh(group)
        except ValueError as exc:
            self._warn(str(exc))
            return
        group.setName(f"Översiktsplan – {dialog.plan_info().titel or plan_storage(group).name}")
        self._plan_edited()  # uppgifterna sparas direkt och går inte via ångrahistoriken
        self.remember_plan()
        self._info("Sparade planens uppgifter." + (f" {changed} objekt fick planens planhändelse." if changed else ""))

    def open_webbkarta(self) -> Optional[Path]:
        """Webbkarta: planhandlingens text bredvid en karta som följer läsningen (se core.webbkarta). Dialogen
        förhandsvisar i webbläsaren och exporterar ett paket för webbservern: fristående, Origo med GeoServer
        (core.origo) eller Hajk med GeoServer (core.hajk). Returnerar exportens index.html."""
        group = self._group()
        if group is None:
            return None
        try:
            linked = documents.linked_documents(group)
        except ValueError as exc:
            self._warn(str(exc))
            return None
        stored = QgsSettings()
        plan_layer = next((layer for layer in (layer_in_group(group, d.name) for d in model.CONTENT_LAYERS)
                           if layer is not None), None)
        projection = stored.value(WEBBKARTA_PROJECTION, "", type=str) or kartval.projection_for(
            plan_layer.crs().authid() if plan_layer is not None else "")
        try:
            background = kartval.background(stored.value(WEBBKARTA_BACKGROUND, kartval.OSM, type=str),
                                             stored.value(WEBBKARTA_BACKGROUND_URL, "", type=str),
                                             stored.value(WEBBKARTA_BACKGROUND_LAYER, "", type=str),
                                             stored.value(WEBBKARTA_BACKGROUND_CREDIT, "", type=str))
        except ValueError:
            background = kartval.Background()
        dialog = WebbkartaDialog(linked, lambda doc: webbkarta.check_document(group, doc).summary(),
                                 self.iface.mainWindow(), open_bookmarks=self.open_document,
                                 preview=partial(self.preview_webbkarta, group),
                                 wms=stored.value(WEBBKARTA_WMS, "", type=str),
                                 workspace=stored.value(WEBBKARTA_WORKSPACE, "", type=str),
                                 hajk=stored.value(WEBBKARTA_HAJK, "", type=str),
                                 hajk_map=stored.value(WEBBKARTA_HAJK_MAP, "", type=str),
                                 projection=projection, background=background,
                                 appearance=self._webbkarta_appearance(group), plan_title=webbkarta.plan_title(group))
        if not dialog.exec():
            return None
        appearance = dialog.appearance()
        self._store_appearance(group, appearance)
        package, folder = dialog.package(), dialog.folder_path()
        problems: list[str] = []
        try:
            if package in (ORIGO, HAJK):
                chosen = dialog.background()
                stored.setValue(WEBBKARTA_PROJECTION, dialog.projection_code())
                stored.setValue(WEBBKARTA_BACKGROUND, chosen.kind)
                stored.setValue(WEBBKARTA_BACKGROUND_URL, chosen.url)
                stored.setValue(WEBBKARTA_BACKGROUND_LAYER, chosen.layer)
                stored.setValue(WEBBKARTA_BACKGROUND_CREDIT, chosen.attribution)
            if package == ORIGO:
                stored.setValue(WEBBKARTA_WMS, dialog.wms_url())
                stored.setValue(WEBBKARTA_WORKSPACE, dialog.workspace_name())
                index = origo.export(group, dialog.document_path(), folder, dialog.wms_url(), dialog.workspace_name(),
                                     dialog.projection_code(), dialog.background(), problems, appearance)
            elif package == HAJK:
                stored.setValue(WEBBKARTA_HAJK, dialog.hajk_address())
                stored.setValue(WEBBKARTA_HAJK_MAP, dialog.hajk_map_name())
                stored.setValue(WEBBKARTA_WORKSPACE, dialog.workspace_name())
                index = hajk.export(group, dialog.document_path(), folder, dialog.hajk_address(),
                                    dialog.hajk_map_name(), dialog.workspace_name(), dialog.projection_code(),
                                    dialog.background(), problems, appearance)
            else:
                index = webbkarta.export(group, dialog.document_path(), folder, appearance)
        except (OSError, ValueError) as exc:
            self._warn(f"Kunde inte exportera webbkartan: {exc}")
            return None
        if package == ORIGO:
            # Origo-sidan behöver Origos egna filer och GeoServer, så den kan inte visas här: visa mappen i stället.
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
            self._info(f"Origo-paketet är sparat i {folder}. Lägg mappen webb på webbservern och ställ in GeoServer "
                       f"med skriptet i mappen geoserver; stegen står i {origo.README}.")
        elif package == HAJK:
            # Hajk-sidan behöver Hajk och GeoServer på servern, så den kan inte visas här: visa mappen i stället.
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
            self._info(f"Hajk-paketet är sparat i {folder}. Ställ in GeoServer med skriptet i mappen geoserver, lägg "
                       f"in kartan i Hajk med skriptet i mappen hajk och lägg mappen webb på samma server som Hajk; "
                       f"stegen står i {hajk.README}.")
        else:
            # Genom den lilla webbservern på den här datorn, så att bakgrundskartan syns (inte från disken).
            QDesktopServices.openUrl(QUrl(self.preview.start(index.parent, webbkarta.served)))
            self._info(f"Webbkartan är sparad i {folder} och visas i webbläsaren. Lägg mappen på en webbserver "
                       f"för att visa den för andra.")
        if problems:  # efter upplysningen, så att varningen står överst
            self._warn_styles(problems, folder / origo.README)
        return index

    def _webbkarta_appearance(self, group) -> utseende.Appearance:
        """Webbkartans utseende från förra gången: logotypen och färgerna gemensamma, rubriken planens egen."""
        stored = QgsSettings()
        identity = documents.plan_identity(group) or ""
        return utseende.Appearance(
            title=stored.value(WEBBKARTA_TITLE + identity, "", type=str) if identity else "",
            logo=stored.value(WEBBKARTA_LOGO, "", type=str),
            bar=stored.value(WEBBKARTA_BAR, "", type=str), accent=stored.value(WEBBKARTA_ACCENT, "", type=str),
            height=stored.value(WEBBKARTA_HEIGHT, 0, type=int), text=stored.value(WEBBKARTA_TEXT, "", type=str),
            font=stored.value(WEBBKARTA_FONT, "", type=str), font_file=stored.value(WEBBKARTA_FONT_FILE, "", type=str),
            title_size=stored.value(WEBBKARTA_TITLE_SIZE, 0, type=int),
            logo_size=stored.value(WEBBKARTA_LOGO_SIZE, 0, type=int))

    def _store_appearance(self, group, appearance: utseende.Appearance) -> None:
        stored = QgsSettings()
        identity = documents.plan_identity(group)
        if identity:
            stored.setValue(WEBBKARTA_TITLE + identity, appearance.title)
        stored.setValue(WEBBKARTA_LOGO, appearance.logo)
        stored.setValue(WEBBKARTA_BAR, appearance.bar)
        stored.setValue(WEBBKARTA_ACCENT, appearance.accent)
        stored.setValue(WEBBKARTA_HEIGHT, appearance.height)
        stored.setValue(WEBBKARTA_TEXT, appearance.text)
        stored.setValue(WEBBKARTA_FONT, appearance.font)
        stored.setValue(WEBBKARTA_FONT_FILE, appearance.font_file)
        stored.setValue(WEBBKARTA_TITLE_SIZE, appearance.title_size)
        stored.setValue(WEBBKARTA_LOGO_SIZE, appearance.logo_size)

    def preview_webbkarta(self, group, document: Path,
                          appearance: Optional[utseende.Appearance] = None) -> Optional[str]:
        """Förhandsvisningen: en fristående webbkarta i en tillfällig mapp, visad i webbläsaren genom en liten
        webbserver på den här datorn, med utseendet som är valt i dialogen. Ger ett felmeddelande eller None."""
        folder = Path(tempfile.gettempdir()) / "rita_oversiktsplan_webbkarta"
        if appearance is not None:
            self._store_appearance(group, appearance)
        try:
            index = webbkarta.export(group, document, folder, appearance)
        except (OSError, ValueError) as exc:
            return f"Kunde inte göra webbkartan: {exc}"
        url = self.preview.start(index.parent, webbkarta.served)
        QDesktopServices.openUrl(QUrl(url))
        return None

    def open_symbols(self) -> Optional[SymbolDialog]:
        """Symbolhanteraren: planens egna symboler, med pluginets som förval. Sparas i planen och ritas om direkt."""
        group = self._group()
        if group is None or not self._editable(group):
            return None
        try:
            current = symbol_settings.read(group)
            values = symbol_settings.plan_values(group)
        except (ValueError, storage.PostgisError) as exc:
            self._warn(str(exc))
            return None
        dialog = SymbolDialog(values, current, self.iface.mainWindow())
        if not dialog.exec():
            return dialog
        try:
            symbol_settings.write(group, dialog.overrides())
            symbol_settings.refresh(group)
        except (ValueError, OSError, storage.PostgisError) as exc:
            self._warn(f"Kunde inte spara symbolerna: {exc}")
            return dialog
        self._info("Sparade planens symboler." if not dialog.overrides().is_empty()
                   else "Planen har pluginets förval för alla symboler.")
        return dialog

    def open_andring(self) -> Optional[AndringDialog]:
        """Ändring av översiktsplanen: påbörja, sköta och anta en ändring (se ``core.andring``)."""
        group = self._group()
        if group is None or not self._editable(group):
            return None
        dialog = AndringDialog(group, plan_storage(group).read_lookup(model.PLANHANDELSE_LOOKUP),
                               self.iface.mainWindow())
        dialog.exec()
        self._plan_edited()
        self.refresh_tools()
        return dialog

    def _plan_area(self, group):
        """Planens avgränsning: plangeometrins ytor sammanslagna, eller None."""
        return kommunyta.plan_area(group)

    def _map_extent(self, group):
        """Kartans utsnitt i planens koordinatsystem."""
        from qgis.core import QgsCoordinateReferenceSystem, QgsCoordinateTransform
        canvas = self.iface.mapCanvas()
        target = QgsCoordinateReferenceSystem(f"EPSG:{plan_storage(group).epsg}")
        transform = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(), target, QgsProject.instance())
        return transform.transformBoundingBox(canvas.extent())

    def fetch_riksintressen(self) -> Optional[RiksintressenDialog]:
        """Hämta riksintressen ur Boverkets tjänst som underlag i planen (se ``core.riksintressen``)."""
        group = self._group()
        if group is None or not self._editable(group):
            return None
        if not editing.is_editing(group) and not self.start_editing():
            return None
        dialog = RiksintressenDialog(group, plan_storage(group).epsg, self._plan_area(group), self._map_extent(group),
                                     self.iface.mainWindow())
        dialog.exec()
        if dialog.added:
            self._info(f"Lade in {sum(dialog.added.values())} riksintressen som underlag. Spara med Avsluta "
                       "redigering (disketten).")
        return dialog

    def open_topografi(self) -> Optional[TopografiDialog]:
        """Befintlig mark- och vattenanvändning ur Lantmäteriets Topografi 10 eller Marktäcke (se ``core.topografi``)."""
        from qgis.core import QgsCoordinateReferenceSystem
        group = self._group()
        if group is None:
            self._warn("Ingen översiktsplan är öppen.")
            return None
        if not self._editable(group):
            return None
        if not editing.is_editing(group) and not self.start_editing():
            return None
        land_use = next(c for c in model.CATEGORIES if c.key == "markochvattenanvandning")
        lookup = next(l for l in model.LOOKUPS if l.name == land_use.lookup)
        storage_ = plan_storage(group)
        dialog = TopografiDialog(group, storage_.read_lookup(lookup),
                                 QgsCoordinateReferenceSystem(f"EPSG:{storage_.epsg}"), self._plan_area(group),
                                 self.iface.mainWindow())
        dialog.exec()
        if dialog.outcome is not None:
            self._info("Skapade befintlig mark- och vattenanvändning från Lantmäteriet. Spara med Avsluta "
                       "redigering (disketten).")
        self.refresh_tools()
        return dialog

    def create_positions(self) -> int:
        """Kopierar de markerade hämtade riksintressena till Riksintresse, kommunens ställningstagande (se
        ``core.riksintressen.create_positions``). Returnerar antalet nya ställningstaganden."""
        group = self._group()
        if group is None:
            self._warn("Ingen översiktsplan är öppen.")
            return 0
        sources = riksintressen.selected_sources(group)
        if not sources:
            self._warn("Markera först de riksintressen kommunen tar ställning till, med verktyget Markera, i gruppen "
                       "Riksintressen enligt 3 och 4 kap. MB.")
            return 0
        if not self._editable(group):
            return 0
        if not editing.is_editing(group) and not self.start_editing():
            return 0
        try:
            added = sum(riksintressen.create_positions(group, sources).values())
        except ValueError as exc:
            self._warn(str(exc))
            return 0
        skipped = len(sources) - added
        self._info(f"Skapade {added} ställningstaganden i Riksintresse, kommunens ställningstagande"
                   + (f"; {skipped} riksintressen hade redan ett." if skipped else ".")
                   + " Justera gränserna vid behov och spara med Avsluta redigering (disketten).")
        self.refresh_tools()
        return added

    def export_plan(self) -> Optional[ExportDialog]:
        """Leverans och export: kontrollerar planen och sparar, levererar eller arkiverar den. Planen läses med osparade
        ändringar."""
        group = self._group()
        if group is None:
            return None
        try:
            collection, problems = self._export(group)
        except (OSError, ValueError, RuntimeError) as exc:
            self._warn(f"Kunde inte exportera planen: {exc}")
            return None

        def save() -> Optional[str]:
            where = plan_storage(group)
            name = (group.name().split("–", 1)[-1].strip() or where.name)
            safe = "".join(c if c.isalnum() or c in "-_ " else "_" for c in name).strip() or "oversiktsplan"
            folder = where.path.parent if isinstance(where, storage.GeoPackageStorage) else Path.home()
            path = self._ask_export_path(str(folder / f"{safe}.json"))
            if not path:
                return None
            try:
                Path(path).write_text(export_lm.dumps(collection), encoding="utf-8")
            except OSError as exc:
                self._warn(f"Kunde inte spara: {exc}")
                return None
            text = f"Sparade {Path(path).name}."
            self._info(text)
            return text

        errors = sum(1 for p in problems if p.level == export_lm.FEL)
        plan_id = next((f["properties"].get("objektidentitet") for f in collection["features"]
                        if f["properties"].get("feature:typ") == "oversiktsplan"), None)
        dialog = ExportDialog(collection, problems, save, lambda table, fid: self._show_feature(group, table, fid),
                              self.iface.mainWindow(),
                              deliver=lambda: self.deliver_ngp(group, collection, errors, confirmed=True),
                              archive=lambda: self.open_archive(group), settings=self.open_settings,
                              config=lambda: settings.ngp_config(),
                              resuming=lambda config: self._resuming(group, config, plan_id),
                              open_check=self.open_check)
        dialog.exec()
        return dialog

    # -- NGP och arkiv ------------------------------------------------------------------
    NGP_PROPERTY = "rita_oversiktsplan/ngp"  # på planens grupp: senaste leveransen (mottagning, plan, miljö) som JSON

    def last_delivery(self, group) -> dict:
        try:
            return json.loads(group.customProperty(self.NGP_PROPERTY) or "{}")
        except ValueError:
            return {}

    def remember_delivery(self, group, reception: str, plan: str, environment: str) -> None:
        group.setCustomProperty(self.NGP_PROPERTY, json.dumps({"mottagning": reception, "plan": plan,
                                                               "miljo": environment}))

    def _ask_yes(self, title: str, text: str, yes: str) -> bool:  # byts ut i tester
        box = QMessageBox(self.iface.mainWindow())
        box.setWindowTitle(title)
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(text)
        ok = box.addButton(yes, QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Avbryt", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is ok

    def _make_client(self, config: "ngp.NgpConfig") -> "ngp.NgpClient":  # byts ut i tester
        return ngp.NgpClient(config)

    def _resuming(self, group, config, plan_id) -> bool:
        """Om leveransen fortsätter på den tidigare mottagningen (samma miljö och samma plan)."""
        last = self.last_delivery(group)
        return bool(last) and last.get("miljo") == config.environment and last.get("plan") == plan_id

    def deliver_ngp(self, group, collection: dict, errors: int, confirmed: bool = False) -> Optional[str]:
        """Levererar planen till NGP i en bakgrundsuppgift. Utan ``confirmed`` frågar pluginet först och säger vart och
        med vilka fel (i dialogen Leverans och export står det redan i leveransrutan). En tidigare mottagning som fick
        valideringsfel återanvänds. Resultatet visas i en egen dialog."""
        config = settings.ngp_config()
        plan = next((f["properties"] for f in collection["features"]
                     if f["properties"].get("feature:typ") == "oversiktsplan"), {})
        problems = ([] if plan.get("kommunkod") else ["Kommunkoden saknas i planen."]) + config.problems()
        if problems:
            self._warn("Leverans till NGP: " + " ".join(problems) + " Öppna Inställningar i dialogen Leverans och "
                       "export.")
            return None
        last = self.last_delivery(group)
        resuming = self._resuming(group, config, plan.get("objektidentitet"))
        text = confirmation_text(config, plan.get("planensTitel", ""), plan.get("kommunnamn", ""),
                                 plan.get("kommunkod", ""), errors, resuming)
        if not confirmed and not self._ask_yes("Leverera till NGP", text, "Leverera"):
            return None
        client = self._make_client(config)
        existing = last.get("mottagning") if resuming else None
        self._info("Levererar planen till NGP i bakgrunden …")

        def work(progress):
            return client.deliver(collection, plan["kommunkod"], existing, progress)

        def done(exception, result=None):
            if exception is not None:
                message = str(exception) if isinstance(exception, ngp.NgpError) else \
                    f"{type(exception).__name__}: {exception}"
                self._warn(f"Leveransen till NGP misslyckades. {message}")
                return
            self.remember_delivery(group, result.mottagningsid, result.plan_id, config.environment)
            (self._info if result.ok else self._warn)(f"Leveransen till NGP ({config.title}) fick status "
                                                      f"{result.status.typ}.")
            DeliveryDialog(result, config.title, lambda: client.refresh(result.mottagningsid, result.plan_id),
                           self.iface.mainWindow()).exec()

        self._run_delivery(work, done)
        return "Leveransen till NGP pågår i bakgrunden. Resultatet visas när den är klar."

    def _run_delivery(self, work, done) -> None:
        """Kör ``work(progress)`` i en bakgrundsuppgift och anropar ``done(exception, result)`` i huvudtråden."""
        holder = {}

        def run(task):
            return work(lambda text: task.setDescription(f"Levererar till NGP: {text}"))

        def finished(exception, result=None):
            self._tasks = [t for t in self._tasks if t is not holder.get("task")]
            done(exception, result)

        task = QgsTask.fromFunction("Levererar översiktsplanen till NGP", run, on_finished=finished)
        holder["task"] = task
        self._tasks.append(task)
        QgsApplication.taskManager().addTask(task)

    def open_settings(self) -> None:
        SettingsDialog(self.iface.mainWindow()).exec()

    def open_archive(self, group=None) -> Optional[str]:
        """Skapar ett arkivpaket med bevarandemetadata (se ``core.archive``). Returnerar en text om resultatet."""
        group = group or self._group()
        if group is None:
            return None
        dialog = ArchiveDialog(group, self.iface.mainWindow())
        if not dialog.exec():
            return None
        try:
            with busy(self.iface.mainWindow(), "Skapar arkivpaketet", cancellable=True):
                package = build_archive(group, dialog.options(), progress=progress.report)
        except progress.Cancelled:
            self._info("Avbröt arkivpaketet. Inget sparades.")
            return None
        except archive.ArchiveError as exc:
            self._warn(str(exc))
            return None
        text = f"Arkivpaketet {package.folder.name} är skapat med {len(package.records)} filer i {package.folder.parent}."
        self._info(text)
        if package.notes:
            self._warn("Att tänka på: " + " ".join(package.notes))
        return text

    def _ask_folder(self, title: str) -> str:  # byts ut i tester
        home = QgsProject.instance().homePath() or ""
        return QFileDialog.getExistingDirectory(self.iface.mainWindow(), title, home)

    def export_sld(self, group=None) -> Optional[list[Path]]:
        """Sparar en stilfil (SLD) per innehållslager, anpassad för GeoServer: pilspetsarna i utvecklingsinriktningens
        linjeändar görs om till GeoServers form (se ``core.sld``). Filen heter som tabellen."""
        group = group or self._group()
        if group is None:
            return None
        chosen = self._ask_folder("Välj mapp för stilfilerna (SLD)")
        if not chosen:
            return None
        problems: list[str] = []
        try:
            written, count = origo.write_styles(group, Path(chosen), problems=problems)
        except OSError as exc:
            self._warn(f"Kunde inte spara stilfilerna: {exc}")
            return None
        symbols = (f" De {count} SVG-filerna (rita_….svg) är planens egna punktsymboler och ska ligga i samma "
                   "mapp som stilfilerna i GeoServer." if count else "")
        self._info(f"Sparade {len(written) - count} stilfiler (SLD) för GeoServer i {chosen}. Lagrens namn i "
                   f"GeoServer ska vara tabellernas namn, och geometrikolumnen heter geom.{symbols}")
        if problems:  # efter upplysningen, så att varningen står överst
            self._warn_styles(problems)
        return written

    def verify_archive(self) -> Optional["archive.VerifyReport"]:
        """Räknar om kontrollsummorna i ett arkivpaket och visar om något ändrats."""
        home = QgsProject.instance().homePath() or ""
        chosen = QFileDialog.getExistingDirectory(self.iface.mainWindow(), "Välj arkivpaketets mapp", home)
        if not chosen:
            return None
        try:
            report = archive.verify_package(Path(chosen))
        except archive.ArchiveError as exc:
            self._warn(str(exc))
            return None
        box = QMessageBox(self.iface.mainWindow())
        box.setWindowTitle("Kontrollera arkivpaket")
        box.setIcon(QMessageBox.Icon.Information if report.clean else QMessageBox.Icon.Warning)
        box.setText("Arkivpaketet är oförändrat." if report.clean else "Arkivpaketet skiljer sig från hur det skapades.")
        plain_widget(box)
        box.setInformativeText(report.text())
        box.exec()
        return report

    def _ask_export_path(self, suggestion: str) -> str:
        path, _ = QFileDialog.getSaveFileName(self.iface.mainWindow(), "Spara översiktsplanen som JSON", suggestion,
                                              "Översiktsplan (JSON) (*.json)")
        return path

    def _show_feature(self, group, table: str, fid: int) -> None:
        """Markerar och zoomar till ett objekt som kontrollen pekar på."""
        layer = layer_in_group(group, table)
        if layer is None:
            return
        self.iface.setActiveLayer(layer)
        if layer.isSpatial():
            editing.clear_selection(group)
            layer.selectByIds([fid])
            feature = layer.getFeature(fid)
            canvas = self.iface.mapCanvas() if hasattr(self.iface, "mapCanvas") else None
            if canvas is not None and feature.hasGeometry():
                canvas.zoomToFeatureIds(layer, [fid])
        elif hasattr(self.iface, "showAttributeTable"):
            self.iface.showAttributeTable(layer)

    def _document_window(self):
        window = self.document_window
        return window if window is not None and not sip.isdeleted(window) else None

    def open_document(self):
        """Skapa bokmärken i planhandling: ett eget fönster (som Tagga planbeskrivning i Rita Detaljplan) där planhandlingens
        avsnitt granskas och kopplas till planens innehåll. Fönstret är inte modalt, så att man kan markera och rita i
        kartan medan det är öppet. Är det redan öppet för samma plan läses planen om och fönstret visas."""
        group = self._group()
        if group is None:
            return
        from .bookmarks.main import open_window

        window = self._document_window()
        if window is not None and window.session.host.group is group:
            window.reload_plan()
            window.show()
            window.raise_()
            window.activateWindow()
            return
        if window is not None:
            window.close()
        self.document_window = open_window(group, self.iface.mainWindow())

    # -- rita och tilldela ----------------------------------------------------------
    def draw(self, suffix: str):
        """Ritar en ny yta, linje eller punkt utan innehåll: lagret under Att tilldela blir aktivt och synligt,
        redigeringen slås på och verktyget för att lägga till objekt väljs."""
        group = self._group()
        if group is None:
            return
        if not self._editable(group):
            return
        layer = draft_layers(group).get(suffix)
        if layer is None:
            self._warn(f"Lagret {model.DRAFT_LAYERS[suffix].alias} saknas i planen. Öppna planen på nytt.")
            return
        for name in tuple(self.map_tools):
            self._set_tool(name, False)
        node = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
        if node is not None:
            node.setItemVisibilityCheckedParentRecursive(True)
        self.iface.setActiveLayer(layer)
        if not layer.isEditable():
            layer.startEditing()
        self.iface.actionAddFeature().trigger()

    def import_geometry(self) -> Optional[importer.ImportResult]:
        """Importerar geometri (utan attribut) från ett annat lager till lagren under Att tilldela. Objekten läggs i
        redigeringsbufferten och sparas med Spara."""
        group = self._group()
        if group is None:
            return None
        if not self._editable(group):
            return None
        targets = draft_layers(group)
        if any(layer is None for layer in targets.values()):
            self._warn("Lagren under Att tilldela saknas i planen. Öppna planen på nytt.")
            return None
        own = [node.layer() for node in group.findLayers() if node.layer() is not None]
        dialog = ImportDialog(self.iface, own, self.iface.mainWindow(), targets["polygon"].crs().postgisSrid()
                              or model.EPSG)
        accepted = dialog.exec()
        source, selected_only = dialog.source(), dialog.selected_only.isChecked()
        dialog.release()
        dialog.deleteLater()
        if not accepted or source is None:
            return None
        result = importer.import_geometries(source, targets, selected_only)
        for kind, count in result.counts.items():
            node = QgsProject.instance().layerTreeRoot().findLayer(targets[kind].id())
            if count and node is not None:
                node.setItemVisibilityCheckedParentRecursive(True)
        text = result.text() + (" Spara med Avsluta redigering (disketten) när du är nöjd, eller ångra med Ctrl+Z i lagret." if result.total else "")
        (self._info if result.total and not result.invalid else self._warn)(text)
        return result

    # -- kartverktygen -------------------------------------------------------------
    def _set_tool(self, name: str, on: bool, factory=None) -> None:
        """Slår på eller av ett av pluginets kartverktyg. Byter man till ett annat verktyg släpps knappen upp."""
        canvas = self.iface.mapCanvas() if hasattr(self.iface, "mapCanvas") else None
        tool = self.map_tools.get(name)
        if on:
            if canvas is None or factory is None and tool is None:
                self._set_checked(name, False)
                return
            if tool is None:
                tool = factory(canvas)
                tool.deactivated.connect(lambda n=name: self._set_checked(n, False))
                self.map_tools[name] = tool
            canvas.setMapTool(tool)
        elif tool is not None and canvas is not None and canvas.mapTool() is tool:
            canvas.unsetMapTool(tool)
        self._set_checked(name, on)

    def _set_checked(self, name: str, on: bool) -> None:
        action = getattr(self.toolbar, f"act_{name}", None) if self.toolbar is not None else None
        if action is not None and action.isChecked() != on:
            action.blockSignals(True)
            action.setChecked(on)
            action.blockSignals(False)
        if name == "copy" and not on:
            self.reset_copy_source()
        if name == "relate" and not on:
            self.reset_relate_source()

    def set_assigning(self, on: bool):
        """Slår på eller av verktyget Tilldela innehåll."""
        if on and not self._tool_allowed():
            self._set_checked("assign", False)
            return
        self._set_tool("assign", on, lambda canvas: AssignTool(canvas, self.assign_at))

    def set_selecting(self, on: bool):
        """Slår på eller av verktyget Markera."""
        self._set_tool("select", on, lambda canvas: SelectTool(canvas, self.select_at, self.select_rect,
                                                               self.deselect_all))

    def set_copying(self, on: bool):
        """Slår på eller av verktyget Kopiera innehåll."""
        if on and not self._tool_allowed():
            self._set_checked("copy", False)
            return
        self._set_tool("copy", on, lambda canvas: CopyTool(canvas, self.copy_at, self.reset_copy_source))
        if on and "copy" in self.map_tools:
            self._info("Kopiera innehåll: klicka på objektet du vill kopiera från.")

    def set_relating(self, on: bool):
        """Slår på eller av verktyget Berör annat innehåll."""
        if on and not self._tool_allowed():
            self._set_checked("relate", False)
            return
        self._set_tool("relate", on, lambda canvas: CopyTool(canvas, self.relate_at, self.reset_relate_source))
        if on and "relate" in self.map_tools:
            self._info("Berör annat innehåll: klicka på innehållet du utgår från.")

    def _tool_allowed(self) -> bool:
        group = active_plan_group(QgsProject.instance(), self.iface.activeLayer())
        return group is None or self._editable(group)

    # -- pennan ---------------------------------------------------------------------
    def start_editing(self) -> bool:
        """Öppnar alla planens lager för redigering (som pennan i Rita Detaljplan). En plan i databasen checkas ut
        först."""
        group = self._group()
        if group is None or not self._editable(group):
            return False
        failed = editing.start_editing(group)
        if failed:
            self._warn(f"{failed} av planens lager kunde inte öppnas för redigering.")
            return False
        editing.enable_snapping(QgsProject.instance())
        self._info("Planens lager är öppna för redigering. Rita, importera eller tilldela innehåll; avsluta med "
                   "Avsluta redigering.")
        return True

    def stop_editing(self) -> bool:
        """Avslutar redigeringen i planens lager. Finns det ändringar frågar pluginet om de ska sparas."""
        group = self._group()
        if group is None:
            return False
        if not editing.is_editing(group):
            self._info("Ingen redigering pågår i planen.")
            return False
        answer = QMessageBox.StandardButton.Save
        if editing.has_edits(group):
            answer = self._ask_save()
            if answer == QMessageBox.StandardButton.Cancel:
                return False
        save = answer == QMessageBox.StandardButton.Save
        for name in tuple(self.map_tools):
            self._set_tool(name, False)
        errors = editing.stop_editing(group, save)
        if errors:
            self._warn("Kunde inte spara: " + " | ".join(errors))
            return False
        self._info("Sparade planen och avslutade redigeringen." if save else "Kastade ändringarna.")
        QTimer.singleShot(0, self._recheck)  # efter att historiken sagt till om att planen ändrats
        return True

    def _ask_save(self):
        """Frågan när redigeringen avslutas (disketten), som i Rita Detaljplan."""
        box = QMessageBox(self.iface.mainWindow())
        box.setWindowTitle("Avsluta redigering")
        box.setText("Vill du spara ändringarna i planen?")
        box.setStandardButtons(QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                               | QMessageBox.StandardButton.Cancel)
        box.button(QMessageBox.StandardButton.Save).setText("Spara och avsluta")
        box.button(QMessageBox.StandardButton.Discard).setText("Förkasta och avsluta")
        box.button(QMessageBox.StandardButton.Cancel).setText("Avbryt")
        box.setDefaultButton(QMessageBox.StandardButton.Save)
        return QMessageBox.StandardButton(box.exec())

    # -- klick i kartan -----------------------------------------------------------------
    def _canvas_to_plan(self, group) -> Optional[QgsCoordinateTransform]:
        """Omvandlingen från kartans koordinatsystem till planens, eller None när de är samma (eller något saknas)."""
        layer = draft_layers(group).get("polygon")  # ett lager med geometri: planens uppgifter (``oversiktsplan``) har ingen
        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        if layer is None or not canvas_crs.isValid() or not layer.crs().isValid() or canvas_crs == layer.crs():
            return None
        return QgsCoordinateTransform(canvas_crs, layer.crs(), QgsProject.instance())

    def _in_plan_crs(self, group, point: QgsPointXY, tolerance: float) -> tuple[QgsPointXY, float]:
        """Klickpunkten och klicktoleransen (i kartans enheter) i planens koordinatsystem. Visas kartan i ett annat
        koordinatsystem än planen (till exempel webb-Mercator med en bakgrundskarta) ligger klicket annars på helt fel
        ställe jämfört med planens objekt, och inget träffas."""
        transform = self._canvas_to_plan(group)
        if transform is None:
            return point, tolerance
        try:
            moved = transform.transform(point)
            edge = transform.transform(QgsPointXY(point.x() + tolerance, point.y()))
        except QgsCsException:
            return point, tolerance
        return moved, moved.distance(edge)

    def _rect_in_plan_crs(self, group, rect: QgsRectangle) -> QgsRectangle:
        transform = self._canvas_to_plan(group)
        if transform is None:
            return rect
        try:
            return transform.transformBoundingBox(rect)
        except QgsCsException:
            return rect

    # -- markera ----------------------------------------------------------------------
    def select_at(self, point: QgsPointXY, tolerance: float, add: bool = False) -> Optional[content.Candidate]:
        """Klick med Markera: markerar objektet under klicket (en meny om flera ligger på varandra) och gör dess lager
        aktivt, så att QGIS redigeringsverktyg fungerar direkt."""
        group = self._group()
        if group is None:
            return None
        candidates = content.candidates_at(group, *self._in_plan_crs(group, point, tolerance))
        if not candidates:
            if not add:
                editing.clear_selection(group)
            return None
        chosen = candidates[0] if len(candidates) == 1 else self.choose_candidate(candidates)
        if chosen is None:
            return None
        editing.select(group, chosen, add)
        self.iface.setActiveLayer(chosen.layer)
        return chosen

    def select_rect(self, rect: QgsRectangle, add: bool = False) -> int:
        group = self._group()
        return editing.select_in_rect(group, self._rect_in_plan_crs(group, rect), add) if group is not None else 0

    def deselect_all(self) -> None:
        group = self._group()
        if group is not None:
            editing.clear_selection(group)

    # -- kopiera innehåll -------------------------------------------------------------
    def reset_copy_source(self) -> None:
        self.copy_source, self.copy_assignment = None, None
        tool = self.map_tools.get("copy")
        if tool is not None:
            tool.show_source(None)

    # -- berör annat innehåll -----------------------------------------------------------
    def reset_relate_source(self) -> None:
        self.relate_source = None
        tool = self.map_tools.get("relate")
        if tool is not None:
            tool.show_source(None)
            tool.show_targets([])

    def _show_related(self, group) -> None:
        tool, source = self.map_tools.get("relate"), self.relate_source
        if tool is None or source is None:
            return
        wanted = relations.related(group, source.layer, source.fid)
        found = []
        for layer_def in model.CONTENT_LAYERS:
            layer = layer_in_group(group, layer_def.name)
            if layer is None:
                continue
            for feature in layer.getFeatures():
                if str(content.plain(feature["objektidentitet"])) in wanted and feature.hasGeometry():
                    found.append((feature.geometry(), layer))
        tool.show_targets(found)

    def relate_at(self, point: QgsPointXY, tolerance: float) -> Optional[bool]:
        """Första klicket väljer innehållet man utgår från, nästa klick kopplar (eller kopplar loss) innehållet det
        berör. Returnerar True/False för kopplat/loss, eller None när källan valdes eller inget hände."""
        group = self._group()
        if group is None:
            return None
        source = self.relate_source
        if source is not None and not source.layer.getFeature(source.fid).isValid():
            self.reset_relate_source()
            source = None
        assigned = [c for c in content.candidates_at(group, *self._in_plan_crs(group, point, tolerance)) if c.assigned]
        if source is None:
            if not assigned:
                self._warn("Klicka på ett innehåll (otilldelad geometri kan inte beröra något).")
                return None
            chosen = assigned[0] if len(assigned) == 1 else self.choose_candidate(assigned)
            if chosen is None:
                return None
            self.relate_source = chosen
            tool = self.map_tools.get("relate")
            if tool is not None:
                tool.show_source(chosen.layer.getFeature(chosen.fid).geometry(), chosen.layer)
            self._show_related(group)
            count = len(relations.related(group, chosen.layer, chosen.fid))
            self._info(f"{chosen.label()} berör {count} annat innehåll. Klicka på innehåll för att koppla eller "
                       "koppla loss.")
            return None
        targets = [c for c in assigned if not (c.layer is source.layer and c.fid == source.fid)]
        if not targets:
            self._warn("Klicka på ett annat innehåll.")
            return None
        target = targets[0] if len(targets) == 1 else self.choose_candidate(targets)
        if target is None:
            return None
        identity = str(content.plain(target.layer.getFeature(target.fid)["objektidentitet"]))
        try:
            linked = relations.toggle(group, source.layer, source.fid, identity)
        except ValueError as exc:
            self._warn(str(exc))
            return None
        self._show_related(group)
        self._info(("Kopplat: " if linked else "Kopplingen är borttagen: ") + target.label()
                   + ". Spara med Avsluta redigering (disketten).")
        return linked

    def copy_at(self, point: QgsPointXY, tolerance: float) -> bool:
        """Första klicket väljer objektet att kopiera från, nästa klick ger ett annat objekt samma innehåll. Returnerar
        True när något kopierades."""
        group = self._group()
        if group is None:
            return False
        source = self.copy_source
        if source is not None and not source.layer.getFeature(source.fid).isValid():
            self.reset_copy_source()
            source = None
        candidates = content.candidates_at(group, *self._in_plan_crs(group, point, tolerance))
        if source is None:
            assigned = [c for c in candidates if c.assigned]
            if not assigned:
                self._warn("Klicka på ett objekt med innehåll att kopiera från.")
                return False
            chosen = assigned[0] if len(assigned) == 1 else self.choose_candidate(assigned)
            if chosen is None:
                return False
            self.copy_source, self.copy_assignment = chosen, editing.assignment_from(chosen)
            tool = self.map_tools.get("copy")
            if tool is not None:
                tool.show_source(chosen.layer.getFeature(chosen.fid).geometry(), chosen.layer)
            self._info(f"Kopierar {editing.describe(self.copy_assignment)}. Klicka på objekten som ska få samma "
                       "innehåll; högerklick väljer en ny källa.")
            return False
        targets = [c for c in candidates if not (c.layer is source.layer and c.fid == source.fid)]
        if not targets:
            self._warn("Klicka på ett annat objekt: otilldelad geometri eller annat innehåll.")
            return False
        drafts = [c for c in targets if not c.assigned]
        target = drafts[0] if drafts else (targets[0] if len(targets) == 1 else self.choose_candidate(targets))
        if target is None:
            return False
        try:
            layer, _ = content.assign(group, target, self.copy_assignment)
        except ValueError as exc:
            self._warn(str(exc))
            return False
        layer.triggerRepaint()
        target.layer.triggerRepaint()
        self._info(f"Kopierade {editing.describe(self.copy_assignment)}. Avsluta redigering (disketten) när du är klar.")
        return True

    def assign_at(self, point: QgsPointXY, tolerance: float) -> None:
        """Klick med Tilldela innehåll: otilldelad geometri under klicket får innehåll, tilldelat innehåll kan byta
        typ. Ligger flera tilldelade objekt på varandra väljer man vilket."""
        group = self._group()
        if group is None:
            return
        candidates = content.candidates_at(group, *self._in_plan_crs(group, point, tolerance))
        if not candidates:
            self._warn("Inget ritat här. Rita en yta, linje eller punkt först, eller klicka på ett objekt i planen.")
            return
        drafts = [c for c in candidates if not c.assigned]
        candidate = drafts[0] if drafts else (candidates[0] if len(candidates) == 1
                                              else self.choose_candidate(candidates))
        if candidate is None:
            return
        self.assign(group, candidate)

    @staticmethod
    def _own_symbols(group):
        try:
            return symbol_settings.read(group)
        except Exception:  # noqa: BLE001 - symbolerna får aldrig stoppa tilldelningen
            return None

    def _preselected(self, group, candidate: content.Candidate) -> Optional[content.Assignment]:
        """Det som är valt från början för otilldelad geometri: det man valde sist. Första gången är det mark- och
        vattenanvändning när plangeometrin redan finns."""
        if candidate.suffix in self.last_assignment:
            return self.last_assignment[candidate.suffix]
        plan_area = layer_in_group(group, model.content_layer(model.CATEGORIES[0], "polygon").name)
        if plan_area is None or not plan_area.featureCount():
            return None
        return content.Assignment(next(c for c in model.CATEGORIES if c.key == "markochvattenanvandning"))

    @staticmethod
    def _also_selected(candidate: content.Candidate) -> list[content.Candidate]:
        """De andra markerade objekten i samma lager, om det man klickade på själv är markerat."""
        selected = candidate.layer.selectedFeatureIds()
        if candidate.fid not in selected:
            return []
        return [dataclasses.replace(candidate, fid=fid) for fid in sorted(selected) if fid != candidate.fid]

    def assign(self, group, candidate: content.Candidate) -> bool:
        """Tilldelar det man klickat på, och de andra markerade objekten i samma lager om man vill."""
        others = self._also_selected(candidate)
        if self.assign_tool is not None:
            self.assign_tool.highlight(candidate.layer, candidate.fid)
        lookups = {lookup.name: plan_storage(group).read_lookup(lookup) for lookup in model.LOOKUPS}
        current = None
        if candidate.assigned:
            feature = candidate.layer.getFeature(candidate.fid)
            current = {name: content.plain(feature[name]) for name in content.CONTENT_FIELDS
                       if feature.fields().indexOf(name) >= 0}
        lookups[utbyggnad.KEY] = [stage.label for stage in utbyggnad.read(group)]
        lookups[model.STATUS_FIELD] = content.used_statuses(group)
        # planens egna pilar per tema (symbolhanteraren) är standard i dialogen
        with styles.overridden(self._own_symbols(group)):
            dialog = AssignDialog(candidate.suffix, lookups, current, candidate.category, self.iface.mainWindow(),
                                  last=self._preselected(group, candidate), others=len(others))
            accepted = dialog.exec()
            if self.assign_tool is not None:
                self.assign_tool.clear_highlight()
            if not accepted:
                return False
            assignment = dialog.assignment()
            shared = dialog.assignment_for_others()
            targets = [(candidate, assignment)] + ([(o, shared) for o in others] if dialog.includes_others() else [])
        try:
            for target, wanted in targets:
                layer, _ = content.assign(group, target, wanted)
        except ValueError as exc:
            self._warn(str(exc))
            return False
        if assignment.category.key != model.PLAN_AREA_KEY:  # plangeometrin ritas oftast bara en gång
            self.last_assignment[candidate.suffix] = assignment
        layer.triggerRepaint()
        candidate.layer.triggerRepaint()
        count = f" ({len(targets)} objekt)" if len(targets) > 1 else ""
        self._info(f"{assignment.category.alias}: {assignment.values.get('innehallstyp_varde')}{count}. Spara med "
                   "Avsluta redigering (disketten) när du är klar.")
        return True

    def choose_candidate(self, candidates: list[content.Candidate]) -> Optional[content.Candidate]:
        """Meny vid muspekaren när flera objekt ligger på varandra."""
        menu = QMenu(self.iface.mainWindow())
        for i, candidate in enumerate(candidates):
            menu.addAction(candidate.label()).setData(i)
        chosen = menu.exec(QCursor.pos())
        return candidates[chosen.data()] if chosen is not None else None

    # -- spara --------------------------------------------------------------------
    def save_all(self) -> int:
        """Sparar redigeringarna i alla lager i projektet. Redigeringen fortsätter, så att man kan rita vidare.
        Returnerar antalet lager som sparades."""
        saved, failed = 0, []
        for layer in QgsProject.instance().mapLayers().values():
            if isinstance(layer, QgsVectorLayer) and layer.isEditable() and layer.isModified():
                if layer.commitChanges(False):
                    saved += 1
                else:
                    failed.append(f"{layer.name()}: " + "; ".join(layer.commitErrors()))
        if failed:
            self._warn("Kunde inte spara " + " | ".join(failed))
        elif saved:
            self._info(f"Sparade {saved} lager.")
            QTimer.singleShot(0, self._recheck)
        else:
            self._info("Det fanns inget osparat.")
        return saved

    def open_about(self):
        AboutDialog(self.iface.mainWindow()).exec()

    # -- hjälpare -----------------------------------------------------------------
    def _group(self):
        group = active_plan_group(QgsProject.instance(), self.iface.activeLayer())
        if group is None:
            self._warn(NO_PLAN)
        return group

    def _load(self, source) -> bool:
        try:
            load_plan(source, QgsProject.instance())
        except (PlanError, storage.PostgisError) as exc:
            self._warn(str(exc))
            return False
        self.refresh_tools()
        return True

    def _brand_menu(self):
        """Märket framför Rita Översiktsplan i menyn Insticksprogram (QGIS skapar undermenyn utan ikon)."""
        plugin_menu = self.iface.pluginMenu()
        if plugin_menu is None:
            return
        for entry in plugin_menu.actions():
            if entry.menu() is not None and entry.menu().title() == MENU:
                entry.setIcon(QIcon(str(BRAND_ICON)))
                return

    def _separator(self):
        action = QAction(self.iface.mainWindow())
        action.setSeparator(True)
        self.actions.append(action)
        return action

    def _add_action(self, text, callback, icon=None):
        action = QAction(icon, text, self.iface.mainWindow()) if icon else QAction(text, self.iface.mainWindow())
        action.triggered.connect(lambda _=False: callback())
        self.iface.addPluginToMenu(MENU, action)
        self.actions.append(action)
        return action

    # -- meddelanden --------------------------------------------------------------
    def _info(self, text):
        push(self.iface.messageBar(), TITLE, text, Qgis.MessageLevel.Success)

    def _warn_styles(self, problems: list[str], readme: Optional[Path] = None) -> None:
        """Det QGIS hoppade över i stilfilerna (SLD): det saknas i GeoServer, så det ska synas. Meddelandena från QGIS
        står också i QGIS logg (fliken Rita Översiktsplan) och, för paketen, i LASMIG.txt."""
        for problem in problems:
            QgsMessageLog.logMessage(f"SLD: {problem}", TITLE, Qgis.MessageLevel.Warning)
        where = f" De står i {readme} och i loggen." if readme else " De står i loggen (Rita Översiktsplan)."
        first = problems[0] if len(problems) == 1 else f"{problems[0]} (och {len(problems) - 1} till)"
        self._warn(f"QGIS kunde inte föra över allt i stilen till stilfilerna (SLD), så det saknas i GeoServer: "
                   f"{first}.{where}")

    def _warn(self, text):
        push(self.iface.messageBar(), TITLE, text, Qgis.MessageLevel.Warning)
