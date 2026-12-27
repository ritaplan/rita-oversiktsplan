"""Verktygsfältet Rita Översiktsplan, i namngivna grupper som i Rita Detaljplan: Plan, Redigera, Rita, Innehåll och Leverera.
Verktyg som hör ihop delar knapp (se ``tool_groups``)."""
from __future__ import annotations


from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QAction, QToolBar, QWidget

from .check_shield import CheckShield
from .icons import icon
from .shortcuts import Shortcuts
from .tool_groups import ToolButton, ToolGroups

TITLE = "Rita Översiktsplan"
NEW_TIP = "Ny översiktsplan…"
OPEN_TIP = "Öppna översiktsplan: från fil, databas eller en av de senaste planerna"
DATABASE_TIP = "Databashanteraren: öppna, importera, exportera, kopiera och ta bort planer i en PostGIS-databas…"
CHECKOUT_TIP = ("Checka ut: lås planen i databasen och redigera en lokal kopia. En plan som öppnats från en databas är "
                "skrivskyddad tills den checkas ut.")
CHECKIN_TIP = ("Checka in: skriv planen tillbaka till databasen, släpp låset och ta bort den lokala kopian (eller "
               "kasta utcheckningen).")
CHECKOUT_FILE_TIP = "Checka ut eller in: bara för planer i en PostGIS-databas. Den här planen ligger i en fil."
CHECKOUT_NO_PLAN_TIP = "Checka ut eller in: öppna en översiktsplan från en PostGIS-databas först."
START_TIP = "Börja redigera: alla planens lager öppnas för redigering."
STOP_TIP = "Avsluta redigering: spara och avsluta, förkasta och avsluta, eller avbryt."
INFO_TIP = "Planens uppgifter: planen, planhändelse, beslut och standardvärden för nytt innehåll"
VALIDATE_TIP = ("Kontrollera planen: visar vad som avviker från Lantmäteriets format, i en panel i nederkant som kan vara öppen "
                "medan du rättar.")
NO_PLAN_TIP = "Öppna eller skapa en översiktsplan först."
NEEDS_EDITING_TIP = "Klicka på pennan (Börja redigera) först."
EDITING_TIP = "Redigeringen pågår redan. Avsluta den med disketten."
NOT_EDITING_TIP = "Ingen redigering pågår. Börja med pennan."
SHORTCUT_PREFIX = "Rita Översiktsplan: "
EXPORT_TIP = ("Leverans och export: kontrollera planen mot Lantmäteriets format för översiktsplan, spara den som "
              "JSON-fil, leverera den till Nationella geodataplattformen (kräver producentbehörighet) eller samla den i "
              "ett arkivpaket")
WEBBKARTA_TIP = ("Webbkarta: planhandlingens text bredvid en karta som följer läsningen. Förhandsvisa "
                 "i webbläsaren, eller exportera ett paket för webbservern (fristående, eller Origo eller Hajk med GeoServer).")
DOCUMENT_TIP = ("Skapa bokmärken i planhandling: öppnar programmet som ger planhandlingens textavsnitt (Word) "
                "bokmärken i en kopia av dokumentet och kopplar dem till planens innehåll")
SELECT_TIP = ("Markera: klicka eller dra en rektangel för att markera planens innehåll (välj objekt om flera ligger på "
              "varandra vid ett klick). Ctrl-klick eller Skift-klick lägger till. Högerklick avmarkerar allt.")
DESELECT_TIP = "Avmarkera alla: ta bort markeringen i planens lager."
DRAW_TIPS = {
    "polygon": "Rita yta: ritas först utan innehåll, tilldela sedan innehållet med Tilldela innehåll",
    "line": "Rita linje: ritas först utan innehåll, tilldela sedan innehållet med Tilldela innehåll",
    "point": "Rita punkt: ritas först utan innehåll, tilldela sedan innehållet med Tilldela innehåll",
}
DRAW_TEXTS = {"polygon": "Rita yta", "line": "Rita linje", "point": "Rita punkt"}
DRAW_ICONS = {"polygon": "draw_polygon.svg", "line": "draw_line.svg", "point": "draw_point.svg"}
IMPORT_TIP = ("Importera geometri: kopierar ytor, linjer och punkter från ett annat lager eller en datakälla till "
              "Att tilldela, utan attribut")
ASSIGN_TIP = ("Tilldela innehåll: klicka på en ritad yta, linje eller punkt och välj grupp och innehållstyp. "
              "Klicka på tilldelat innehåll för att byta typ.")
TOPOGRAFI_TIP = ("Markanvändning från Topografi 10: gör om Lantmäteriets Topografi 10 eller Marktäcke (som du "
                 "laddat ner från Geotorget) till befintlig mark- och vattenanvändning.")
RIKSINTRESSEN_TIP = ("Hämta riksintressen: riksintressena enligt 3 och 4 kap. miljöbalken ur Boverkets karttjänst, "
                     "som underlag i planen, och om du vill kommunens ställningstagande till dem.")
SYMBOLS_TIP = ("Symbolhanteraren: ställ in hur planens grupper och värden ritas (färger, kant och linje, punktform, "
               "fyllning). Pluginets symboler är förval, och inställningarna sparas i planen.")
HIDE_LABELS_TIP = ("Dölj texter: stänger tillfälligt av namnen på kartan så att de inte ligger i vägen när du ritar. "
                   "Klicka igen för att visa dem.")
SHOW_LABELS_TIP = "Texterna är dolda. Klicka för att visa namnen på kartan igen."
RELATE_TIP = ("Berör annat innehåll: klicka på ett innehåll och sedan på det innehåll det berör (klicka igen för att ta "
              "bort kopplingen). Det berörda visas i blått. Högerklick eller Esc väljer ett nytt innehåll.")
COPY_TIP = ("Kopiera innehåll: klicka på ett objekt med innehåll och sedan på de objekt som ska få samma innehåll "
            "(grupp, innehållstyp och övriga val i Tilldela innehåll, inte namnet). Högerklick eller Esc väljer en ny "
            "källa.")


class PlanToolBar(QToolBar):
    """``handler`` är pluginet: verktygsfältet anropar dess kommandon (new_plan, draw, set_assigning …)."""

    def __init__(self, iface, handler, parent=None):
        super().__init__(TITLE, parent)
        self.setObjectName("RitaOversiktsplanToolBar")  # QGIS minns var verktygsfältet låg
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.setIconSize(iface.iconSize())  # QGIS egen ikonstorlek, inte ett fast värde
        h = handler
        self._tips: dict[QAction, str] = {}  # tipset när knappen går att använda, se _enable
        self._shortcuts = Shortcuts(SHORTCUT_PREFIX)

        self.act_new = self._action("new.svg", NEW_TIP, h.new_plan)
        self.act_open = self._action("open.svg", "Öppna översiktsplan…", h.open_plan, OPEN_TIP)
        self.act_database = self._action("database.svg", "Databashanteraren", h.open_database_manager, DATABASE_TIP)
        self.act_checkout = self._action("checkout.svg", "Checka ut", h.toggle_checkout, CHECKOUT_TIP)
        self.act_info = self._action("info.svg", "Planens uppgifter", h.open_info, INFO_TIP)
        self.act_start = self._action("start.svg", "Börja redigera", h.start_editing, START_TIP)
        self.act_stop = self._action("stop.svg", "Avsluta redigering", h.stop_editing, STOP_TIP)
        self.act_select = self._toggle("select.svg", "Markera", h.set_selecting, SELECT_TIP)
        self.act_deselect = self._action("deselect.svg", "Avmarkera alla", h.deselect_all, DESELECT_TIP)
        self.act_draw = {suffix: self._action(DRAW_ICONS[suffix], DRAW_TEXTS[suffix],
                                              lambda s=suffix: h.draw(s), DRAW_TIPS[suffix])
                         for suffix in ("polygon", "line", "point")}
        self.act_import = self._action("import.svg", "Importera geometri", h.import_geometry, IMPORT_TIP)
        self.act_riksintressen = self._action("riksintressen.svg", "Hämta riksintressen", h.fetch_riksintressen,
                                              RIKSINTRESSEN_TIP)
        self.act_topografi = self._action("topografi.svg", "Markanvändning från Topografi 10", h.open_topografi,
                                          TOPOGRAFI_TIP)
        self.act_assign = self._toggle("assign.svg", "Tilldela innehåll", h.set_assigning, ASSIGN_TIP)
        self.act_copy = self._toggle("copy.svg", "Kopiera innehåll", h.set_copying, COPY_TIP)
        self.act_relate = self._toggle("relate.svg", "Berör annat innehåll", h.set_relating, RELATE_TIP)
        self.act_symbols = self._action("symbols.svg", "Symbolhanteraren", h.open_symbols, SYMBOLS_TIP)
        self.act_hide_labels = self._toggle("labels.svg", "Dölj texter", h.set_labels_hidden, HIDE_LABELS_TIP)
        self.act_hide_labels.toggled.connect(self._labels_toggled)
        self.act_validate = self._action("validate.svg", "Kontrollera planen", h.open_check, VALIDATE_TIP)
        self.shield = CheckShield([self.act_validate])
        self.act_export = self._action("export.svg", "Leverans och export", h.export_plan, EXPORT_TIP)
        self.act_document = self._action("planhandling.svg", "Skapa bokmärken i planhandling", h.open_document,
                                         DOCUMENT_TIP)
        self.act_webbkarta = self._action("webbkarta.svg", "Webbkarta", h.open_webbkarta,
                                          WEBBKARTA_TIP)

        self.groups = ToolGroups(self)
        self.groups.add("Plan", self.act_new, self.act_open, ToolButton([self.act_database, self.act_checkout]),
                        self.act_info)
        self.groups.add("Redigera", ToolButton([self.act_start, self.act_stop], menu=False), h.undo_actions.act_undo,
                        h.undo_actions.act_redo, self.act_select, self.act_deselect)
        fetch = [self.act_import, self.act_riksintressen, self.act_topografi]
        self.groups.add("Rita", *self.act_draw.values(), ToolButton(fetch))
        self.groups.add("Innehåll", self.act_assign, self.act_copy, self.act_relate, self.act_symbols,
                        self.act_hide_labels)
        self.groups.add("Leverera", self.act_validate, self.act_export, self.act_document, self.act_webbkarta)

    def set_state(self, has_plan: bool, editing: bool, checkout_state: str) -> None:
        """Gråar det som inte går att använda: utan plan går bara Ny och Öppna, och att rita, importera, tilldela och
        kopiera kräver en redigeringssession (pennan)."""
        self.set_checkout_state(checkout_state if has_plan else "none")
        self._enable(self.act_start, has_plan and not editing, EDITING_TIP if has_plan else NO_PLAN_TIP)
        self._enable(self.act_stop, has_plan and editing, NOT_EDITING_TIP if has_plan else NO_PLAN_TIP)
        self._tips[self.act_validate] = f"{VALIDATE_TIP} {self.shield.tip}"
        for action in (self.act_info, self.act_validate, self.act_export, self.act_document, self.act_webbkarta, self.act_select, self.act_deselect,
                       self.act_hide_labels, self.act_symbols, self.act_riksintressen, self.act_topografi):
            self._enable(action, has_plan, NO_PLAN_TIP)
        for action in (*self.act_draw.values(), self.act_import, self.act_assign, self.act_copy, self.act_relate):
            self._enable(action, has_plan and editing, NEEDS_EDITING_TIP if has_plan else NO_PLAN_TIP)

    def _enable(self, action: QAction, usable: bool, reason: str) -> None:
        """En grå knapp säger i sitt tips varför den inte går att använda."""
        action.setEnabled(usable)
        action.setToolTip(self._tips[action] if usable else reason)

    def _labels_toggled(self, hidden: bool) -> None:
        self._tips[self.act_hide_labels] = SHOW_LABELS_TIP if hidden else HIDE_LABELS_TIP
        self.act_hide_labels.setToolTip(self._tips[self.act_hide_labels])

    # -- kortkommandon ------------------------------------------------------------------
    def shortcut_actions(self) -> list[tuple[str, QAction]]:
        """Verktygsfältets åtgärder med det namn de visas under i QGIS kortkommandodialog."""
        names = {self.act_new: "Ny översiktsplan", self.act_open: "Öppna översiktsplan",
                 self.act_checkout: "Checka ut / checka in"}
        return [(names.get(action, action.text()), action) for action in self.groups.tools]

    def register_shortcuts(self, parent, manager=None) -> list[QAction]:
        """Gör verktygen tillgängliga i QGIS kortkommandodialog (se ``shortcuts``)."""
        return self._shortcuts.register(self.shortcut_actions(), parent if isinstance(parent, QWidget) else self, manager)

    def unregister_shortcuts(self) -> None:
        self._shortcuts.unregister()

    def set_checkout_state(self, state: str) -> None:
        """Knappen visar Checka ut för en plan i databasen och Checka in för en utcheckad plan. Den syns alltid men är grå
        för en plan i en fil och när ingen plan är öppen (som i Rita Detaljplan)."""
        checked_out = state == "local"
        self.act_checkout.setIcon(icon("checkin.svg" if checked_out else "checkout.svg"))
        self.act_checkout.setText("Checka in" if checked_out else "Checka ut")
        self.act_checkout.setToolTip(CHECKIN_TIP if checked_out else CHECKOUT_TIP if state == "database"
                                     else CHECKOUT_FILE_TIP if state == "file" else CHECKOUT_NO_PLAN_TIP)
        self.act_checkout.setEnabled(state in ("local", "database"))
        self.act_checkout.setVisible(True)

    def _action(self, icon_name: str, text: str, callback, tip: str = "") -> QAction:
        action = QAction(icon(icon_name), text, self)
        action.setToolTip(tip or text)
        self._tips[action] = tip or text
        action.triggered.connect(lambda _=False: callback())
        return action

    def _toggle(self, icon_name: str, text: str, callback, tip: str) -> QAction:
        """Ett kartverktyg: intryckt så länge verktyget är aktivt."""
        action = QAction(icon(icon_name), text, self)
        action.setToolTip(tip)
        self._tips[action] = tip
        action.setCheckable(True)
        action.toggled.connect(callback)
        return action
