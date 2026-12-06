"""Webbkarta: förhandsvisa planhandlingens text bredvid kartan, och exportera ett paket för webbservern.

Texten i webbkartan görs direkt ur Word-dokumentet (se :mod:`..core.planhandling_html`). Dialogen kontrollerar direkt
att dokumentet har bokmärkena ``op_…`` och att de stämmer med planens kopplingar (se
:func:`..core.webbkarta.check_document`). Förhandsvisningen (``preview(dokument)``) gör pluginet medan dialogen är
öppen; exporten gör pluginet när dialogen stängts med Exportera, efter ``package()``."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from qgis.PyQt.QtCore import QRegularExpression, Qt
from qgis.PyQt.QtGui import QRegularExpressionValidator
from qgis.PyQt.QtWidgets import (QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                                 QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton, QVBoxLayout,
                                 QWidget)

from ..core import kartval

INTRO = ("Gör en webbkarta där planhandlingens text visas bredvid kartan och kartan följer läsningen: den zoomar "
         "till och markerar det avsnittet handlar om. Texten tas direkt ur Word-dokumentet med bokmärken, med "
         "rubriker, listor, tabeller och bilder.")
BOOKMARKS_LINK = "bokmarken"
FIRST = ("<b>Koppla planhandlingen först.</b> Webbkartan bygger på kopplingarna mellan planhandlingens avsnitt och "
         "planens innehåll: det är de som avgör vad kartan visar när man läser. Ge Word-dokumentet bokmärken och koppla "
         f"avsnitten i <a href=\"{BOOKMARKS_LINK}\">Skapa bokmärken i planhandling</a>, och välj sedan kopian med "
         "bokmärken här.")
# upplysning med blå kant, som rutorna i Databashanteraren
NOTE_STYLE = "QLabel { border-left: 4px solid #2a6fb0; padding: 6px 10px; background: rgba(42, 111, 176, 30); }"

PREVIEW_TEXT = "Bara på den här datorn, så länge QGIS är öppet. Inget sparas i mappen nedan."
STANDALONE, ORIGO, HAJK = "fristaende", "origo", "hajk"
PACKAGES = {
    STANDALONE: ("Fristående webbkarta",
                 "En mapp som läggs som den är på webbservern. Kartan ritas i webbläsaren, inget annat behövs.",
                 "webbkarta"),
    ORIGO: ("Origo med GeoServer",
            "Origo i kartdelen och planens lager från GeoServer (planen i PostGIS). Mappen <i>webb</i> läggs på "
            "webbservern, mappen <i>geoserver</i> har stilarna och ett skript som ställer in GeoServer. Se "
            "LASMIG.txt.",
            "webbkarta_origo"),
    HAJK: ("Hajk med GeoServer",
           "Hajk i kartdelen och planens lager från GeoServer genom Hajk (planen i PostGIS). Mappen <i>webb</i> läggs "
           "på samma server som Hajk, mappen <i>hajk</i> har kartan och lagret för Hajk och mappen <i>geoserver</i> "
           "stilarna och skriptet för GeoServer. Se LASMIG.txt.",
           "webbkarta_hajk"),
}
WIDTH = 740
DEFAULT_WMS = "/geoserver/oversiktsplan/wms"
DEFAULT_WORKSPACE = "oversiktsplan"
DEFAULT_HAJK = "/hajk/"
DEFAULT_HAJK_MAP = "oversiktsplan"
MAP_NAME = QRegularExpression(r"^[A-Za-z0-9_-]+$")
BACKGROUNDS = {kartval.OSM: "OpenStreetMap", kartval.WMS: "WMS (kommunens egen eller Lantmäteriets)"}


class WebbkartaDialog(QDialog):
    """``documents`` är planhandlingarna som planen har kopplingar till; ``check(dokument)`` ger en text om
    dokumentets bokmärken (``webbkarta.check_document``). ``preview(dokument)`` visar webbkartan i webbläsaren och
    ger ett felmeddelande eller None. ``open_bookmarks`` öppnar Skapa bokmärken i planhandling (länken i
    upplysningen); dialogen stängs då. ``wms`` och ``workspace`` är förra exportens värden för Origo och Hajk,
    ``hajk`` och ``hajk_map`` förra Hajk-exportens adress till Hajk och kartans namn, ``projection`` och
    ``background`` kartans koordinatsystem och bakgrund (förra exportens, eller planens koordinatsystem)."""

    def __init__(self, documents: list[Path], check: Callable[[Path], str], parent=None,
                 open_bookmarks: Optional[Callable[[], object]] = None,
                 preview: Optional[Callable[[Path], Optional[str]]] = None,
                 wms: str = "", workspace: str = "", hajk: str = "", hajk_map: str = "",
                 projection: str = "", background: Optional[kartval.Background] = None):
        super().__init__(parent)
        self.setWindowTitle("Webbkarta")
        self.resize(WIDTH, 0)
        self._check = check
        self._preview = preview
        self._open_bookmarks = open_bookmarks
        self._folder_edited = False
        intro = QLabel(INTRO)
        intro.setWordWrap(True)
        self.note = QLabel(FIRST)
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.TextFormat.RichText)
        self.note.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                          | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.note.setStyleSheet(NOTE_STYLE)
        self.note.linkActivated.connect(self._bookmarks)

        self.document = QComboBox()
        for path in documents:
            self.document.addItem(path.name, str(path))
            self.document.setItemData(self.document.count() - 1, str(path), 3)  # verktygstips: hela sökvägen
        self.status = QLabel()
        self.status.setWordWrap(True)
        top = QFormLayout()
        top.addRow("Planhandling (Word)", self.document)
        top.addRow("", self.status)

        # förhandsvisning
        preview_box = QGroupBox("Förhandsvisa")
        self.preview_button = QPushButton("Förhandsvisa i webbläsaren")
        self.preview_button.clicked.connect(self._run_preview)
        preview_text = QLabel(PREVIEW_TEXT)
        preview_text.setWordWrap(True)
        self.preview_result = QLabel()
        self.preview_result.setWordWrap(True)
        self.preview_result.hide()
        preview_layout = QVBoxLayout(preview_box)
        row = QHBoxLayout()
        row.addWidget(self.preview_button)
        row.addWidget(preview_text, 1)
        preview_layout.addLayout(row)
        preview_layout.addWidget(self.preview_result)

        # export
        export_box = QGroupBox("Exportera för webbservern")
        export_layout = QVBoxLayout(export_box)
        self.packages = QButtonGroup(self)
        self.radios: dict[str, QRadioButton] = {}
        for key, (title, text, _folder) in PACKAGES.items():
            radio = QRadioButton(title)
            self.radios[key] = radio
            self.packages.addButton(radio)
            label = QLabel(text)
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setContentsMargins(22, 0, 0, 4)
            export_layout.addWidget(radio)
            export_layout.addWidget(label)
            if key == ORIGO:
                self.origo_fields = QWidget()
                fields = QFormLayout(self.origo_fields)
                fields.setContentsMargins(22, 0, 0, 6)
                self.wms = QLineEdit(wms or DEFAULT_WMS)
                self.wms.setToolTip("GeoServers WMS för arbetsytan, sett från webbsidan. En adress på samma server "
                                    "som sidan, som /geoserver/oversiktsplan/wms, fungerar utan extra inställningar.")
                self.workspace = QLineEdit(workspace or DEFAULT_WORKSPACE)
                self.workspace.setToolTip("Arbetsytan i GeoServer där planens lager ska ligga.")
                fields.addRow("WMS-adress", self.wms)
                fields.addRow("Arbetsyta i GeoServer", self.workspace)
                export_layout.addWidget(self.origo_fields)
                self.wms.textChanged.connect(self._update)
                self.workspace.textChanged.connect(self._update)
            if key == HAJK:
                self.hajk_fields = QWidget()
                fields = QFormLayout(self.hajk_fields)
                fields.setContentsMargins(22, 0, 0, 6)
                self.hajk = QLineEdit(hajk or DEFAULT_HAJK)
                self.hajk.setToolTip("Hajks adress sett från webbsidan, som /hajk/. Sidan måste ligga på samma server "
                                     "som Hajk. Kartbilden hämtas genom Hajks proxy till GeoServer.")
                self.hajk_map = QLineEdit(hajk_map or DEFAULT_HAJK_MAP)
                self.hajk_map.setValidator(QRegularExpressionValidator(MAP_NAME, self.hajk_map))
                self.hajk_map.setToolTip("Kartans namn i Hajk (?m=…): bokstäver a–z, siffror, - och _. Lagret i Hajk "
                                         "heter <namnet>_plan.")
                self.hajk_workspace = QLineEdit(workspace or DEFAULT_WORKSPACE)
                self.hajk_workspace.setToolTip("Arbetsytan i GeoServer där planens lager ska ligga.")
                fields.addRow("Hajks adress", self.hajk)
                fields.addRow("Kartans namn i Hajk", self.hajk_map)
                fields.addRow("Arbetsyta i GeoServer", self.hajk_workspace)
                export_layout.addWidget(self.hajk_fields)
                for field in (self.hajk, self.hajk_map, self.hajk_workspace):
                    field.textChanged.connect(self._update)
        # kartan i Origo och Hajk: koordinatsystem och bakgrund
        self.map_fields = QWidget()
        fields = QFormLayout(self.map_fields)
        fields.setContentsMargins(22, 0, 0, 6)
        self.projection = QComboBox()
        for code, name in kartval.NAMES.items():
            self.projection.addItem(f"{name} ({code})", code)
        found = self.projection.findData(projection or kartval.DEFAULT_PROJECTION)
        self.projection.setCurrentIndex(max(found, 0))
        self.projection.setToolTip("Kartans koordinatsystem: gärna samma som kommunens övriga kartor. GeoServer "
                                   "räknar om planens lager.")
        background = background or kartval.Background()
        self.background_kind = QComboBox()
        for kind, title in BACKGROUNDS.items():
            self.background_kind.addItem(title, kind)
        self.background_kind.setCurrentIndex(max(self.background_kind.findData(background.kind), 0))
        self.background_url = QLineEdit(background.url)
        self.background_url.setPlaceholderText("https://…/wms")
        self.background_url.setToolTip("Bakgrundskartans WMS. Den måste kunna rita i kartans koordinatsystem. Kräver "
                                       "den inloggning (som Lantmäteriets kartor), lägg den bakom en proxy på "
                                       "servern, så att uppgifterna inte står i sidan.")
        self.background_layer = QLineEdit(background.layer)
        self.background_layer.setToolTip("Lagret (eller lagren, med komma emellan) i bakgrundskartans WMS.")
        self.background_attribution = QLineEdit(background.attribution)
        self.background_attribution.setPlaceholderText("© Lantmäteriet")
        self.background_attribution.setToolTip("Upphovet som visas i kartan.")
        fields.addRow("Koordinatsystem", self.projection)
        fields.addRow("Bakgrundskarta", self.background_kind)
        self.background_rows = [(QLabel("WMS-adress"), self.background_url),
                                (QLabel("Lager"), self.background_layer),
                                (QLabel("Upphov"), self.background_attribution)]
        for label, field in self.background_rows:
            fields.addRow(label, field)
            field.textChanged.connect(self._update)
        self.background_kind.currentIndexChanged.connect(self._background_changed)
        export_layout.addWidget(self.map_fields)  # flyttas under det valda paketets fält (_package_changed)
        self._export_layout = export_layout

        self.radios[STANDALONE].setChecked(True)
        self.packages.buttonToggled.connect(self._package_changed)

        self.folder = QLineEdit()
        choose_folder = QPushButton("Välj…")
        choose_folder.clicked.connect(self._choose_folder)
        folder_row = QHBoxLayout()
        folder_row.addWidget(QLabel("Spara i mappen"))
        folder_row.addWidget(self.folder, 1)
        folder_row.addWidget(choose_folder)
        export_layout.addLayout(folder_row)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Close)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Exportera")
        self.buttons.button(QDialogButtonBox.StandardButton.Close).setText("Stäng")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.note)
        layout.addLayout(top)
        layout.addWidget(preview_box)
        layout.addWidget(export_box)
        layout.addWidget(self.buttons)

        self.document.currentIndexChanged.connect(self._document_changed)
        self.folder.textEdited.connect(self._edited)
        self.folder.textChanged.connect(self._update)
        self._document_changed()
        self._background_changed()
        self._package_changed()

    # -- val ----------------------------------------------------------------------------------------------------------
    def document_path(self) -> Optional[Path]:
        data = self.document.currentData()
        return Path(data) if data else None

    def folder_path(self) -> Optional[Path]:
        text = self.folder.text().strip()
        return Path(text) if text else None

    def package(self) -> str:
        """Paketet som ska exporteras: ``STANDALONE``, ``ORIGO`` eller ``HAJK``."""
        return next((key for key, radio in self.radios.items() if radio.isChecked()), STANDALONE)

    def wms_url(self) -> str:
        return self.wms.text().strip()

    def workspace_name(self) -> str:
        """Arbetsytan i GeoServer för paketet som är valt (Origo och Hajk har var sitt fält)."""
        field = self.hajk_workspace if self.package() == HAJK else self.workspace
        return field.text().strip()

    def hajk_address(self) -> str:
        return self.hajk.text().strip()

    def hajk_map_name(self) -> str:
        return self.hajk_map.text().strip()

    def projection_code(self) -> str:
        """Kartans koordinatsystem i Origo och Hajk (EPSG:3006–3018)."""
        return self.projection.currentData()

    def background(self) -> kartval.Background:
        """Bakgrundskartan i Origo och Hajk. Fälten för WMS måste vara ifyllda (se ``_background_ok``)."""
        return kartval.background(self.background_kind.currentData(), self.background_url.text(),
                                  self.background_layer.text(), self.background_attribution.text())

    def _background_ok(self) -> bool:
        return self.background_kind.currentData() == kartval.OSM or (
            bool(self.background_url.text().strip()) and bool(self.background_layer.text().strip()))

    # -- händelser ----------------------------------------------------------------------------------------------------
    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.resize(max(WIDTH, self.minimumSizeHint().width()), self.height())
        self._fit()

    def _fit(self) -> None:
        """Höjden efter bredden: annars trycks de radbrutna texterna ihop (Qt räknar minsta höjden för en smalare
        dialog)."""
        layout = self.layout()
        if layout is not None and layout.hasHeightForWidth():
            height = layout.totalHeightForWidth(self.width())
            self.setMinimumHeight(height)
            self.resize(self.width(), height)

    def _edited(self, *_) -> None:
        self._folder_edited = True

    def _default_folder(self) -> None:
        """Förvald mapp bredvid dokumentet, med paketets namn, tills användaren skrivit en egen."""
        document = self.document_path()
        if document is not None and not self._folder_edited:
            self.folder.setText(str(document.parent / PACKAGES[self.package()][2]))

    def _document_changed(self, *_) -> None:
        self._default_folder()
        self.preview_result.clear()
        self.preview_result.hide()
        self._update()

    def _background_changed(self, *_) -> None:
        wms = self.background_kind.currentData() == kartval.WMS
        for label, field in self.background_rows:
            label.setVisible(wms)
            field.setVisible(wms)
        self._update()
        if self.isVisible():
            self.setMinimumHeight(0)
            self._fit()

    def _package_changed(self, *_) -> None:
        self.origo_fields.setVisible(self.package() == ORIGO)
        self.hajk_fields.setVisible(self.package() == HAJK)
        anchor = {ORIGO: self.origo_fields, HAJK: self.hajk_fields}.get(self.package())
        if anchor is not None:
            self._export_layout.removeWidget(self.map_fields)
            self._export_layout.insertWidget(self._export_layout.indexOf(anchor) + 1, self.map_fields)
        self.map_fields.setVisible(anchor is not None)
        self._default_folder()
        self._update()
        if self.isVisible():
            self.setMinimumHeight(0)
            self._fit()

    def _bookmarks(self, link: str) -> None:
        """Länken i upplysningen: stänger dialogen och öppnar Skapa bokmärken i planhandling."""
        if link == BOOKMARKS_LINK and self._open_bookmarks is not None:
            self.reject()
            self._open_bookmarks()

    def _choose_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Välj mapp för webbkartan", str(self.folder_path() or ""))
        if path:
            self._folder_edited = True
            self.folder.setText(path)

    def _run_preview(self) -> None:
        document = self.document_path()
        if document is None or self._preview is None:
            return
        error = self._preview(document)
        self.preview_result.setText(error or "Webbkartan visas i webbläsaren.")
        self.preview_result.show()
        if self.isVisible():
            self._fit()

    def _document_ok(self) -> bool:
        document = self.document_path()
        return document is not None and document.is_file()

    def _update(self, *_) -> None:
        document = self.document_path()
        if document is None:
            text = "Planen har inga kopplingar till en planhandling. Skapa bokmärken i planhandling först."
        elif not document.is_file():
            text = f"Dokumentet finns inte längre: {document}"
        else:
            text = self._check(document)
        self.status.setText(text)
        ok = self._document_ok()
        self.preview_button.setEnabled(ok and self._preview is not None)
        export = ok and self.folder_path() is not None
        if self.package() in (ORIGO, HAJK):
            export = export and self._background_ok()
        if self.package() == ORIGO:
            export = export and bool(self.wms_url()) and bool(self.workspace_name())
        elif self.package() == HAJK:
            export = export and bool(self.hajk_address()) and bool(self.workspace_name()) \
                and MAP_NAME.match(self.hajk_map_name()).hasMatch()
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(export)
