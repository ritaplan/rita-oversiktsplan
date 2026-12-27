"""Webbkarta: förhandsvisa planhandlingens text bredvid kartan, och exportera ett paket för webbservern.

Texten i webbkartan görs direkt ur Word-dokumentet (se :mod:`..core.planhandling_html`). Dialogen kontrollerar direkt
att dokumentet har bokmärkena ``op_…`` och att de stämmer med planens kopplingar (se
:func:`..core.webbkarta.check_document`). Förhandsvisningen (``preview(dokument, utseende)``) gör pluginet medan dialogen är
öppen; exporten gör pluginet när dialogen stängts med Exportera, efter ``package()``."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from qgis.PyQt.QtCore import QRegularExpression, Qt
from qgis.PyQt.QtGui import QColor, QFontDatabase, QRegularExpressionValidator
from qgis.PyQt.QtWidgets import (QButtonGroup, QComboBox, QDialogButtonBox, QFileDialog, QFormLayout,
                                 QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton, QSpinBox, QVBoxLayout,
                                 QWidget)

from qgis.gui import QgsCollapsibleGroupBox, QgsColorButton

from ..core import kartval, utseende
from . import theme
from .dialog_window import DialogWindow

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
LOGO_FILTER = "Bilder (*.png *.jpg *.jpeg *.svg *.webp *.gif)"
FONT_FILTER = "Typsnitt (*.woff2 *.woff *.ttf *.otf)"
SYSTEM_FONT = "Som resten av sidan"
APPEARANCE_TEXT = ("Gäller förhandsvisningen och alla paketen. Utan val har webbkartan Rita-märkets färger och "
                   "planens titel.")
BACKGROUNDS = {kartval.OSM: "OpenStreetMap", kartval.WMS: "WMS (kommunens egen eller Lantmäteriets)"}


class WebbkartaDialog(DialogWindow):
    """``documents`` är planhandlingarna som planen har kopplingar till; ``check(dokument)`` ger en text om
    dokumentets bokmärken (``webbkarta.check_document``). ``preview(dokument, utseende)`` visar webbkartan i
    webbläsaren och ger ett felmeddelande eller None. ``open_bookmarks`` öppnar Skapa bokmärken i planhandling (länken i
    upplysningen); dialogen stängs då. ``wms`` och ``workspace`` är förra exportens värden för Origo och Hajk,
    ``hajk`` och ``hajk_map`` förra Hajk-exportens adress till Hajk och kartans namn, ``projection`` och
    ``background`` kartans koordinatsystem och bakgrund (förra exportens, eller planens koordinatsystem).
    ``appearance`` är webbkartans rubrik, logotyp och färger (förra gångens) och ``plan_title`` planens titel, som
    står i toppfältet när ingen egen rubrik är vald."""

    def __init__(self, documents: list[Path], check: Callable[[Path], str], parent=None,
                 open_bookmarks: Optional[Callable[[], object]] = None,
                 preview: Optional[Callable[[Path, utseende.Appearance], Optional[str]]] = None,
                 wms: str = "", workspace: str = "", hajk: str = "", hajk_map: str = "",
                 projection: str = "", background: Optional[kartval.Background] = None,
                 appearance: Optional[utseende.Appearance] = None, plan_title: str = ""):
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

        self.appearance_box = self._appearance_box(appearance or utseende.Appearance(), plan_title)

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
        layout.addWidget(self.appearance_box)
        layout.addWidget(preview_box)
        layout.addWidget(export_box)
        layout.addWidget(self.buttons)

        self.document.currentIndexChanged.connect(self._document_changed)
        self.folder.textEdited.connect(self._edited)
        self.folder.textChanged.connect(self._update)
        self._document_changed()
        self._background_changed()
        self._package_changed()

    def _appearance_box(self, appearance: utseende.Appearance, plan_title: str) -> QgsCollapsibleGroupBox:
        """Rutan Utseende: rubrik och logotyp i toppfältet, toppfältets färg och accentfärgen. Hopfälld tills något
        är valt."""
        box = QgsCollapsibleGroupBox("Utseende")
        box.setSaveCollapsedState(False)
        form = QFormLayout(box)
        text = QLabel(APPEARANCE_TEXT)
        text.setWordWrap(True)
        form.addRow(text)
        self.title = QLineEdit(appearance.title)
        self.title.setPlaceholderText(plan_title or "Planens titel")
        self.title.setToolTip("Rubriken i webbkartans toppfält och i webbläsarens flik. Tom = planens titel.")
        form.addRow("Rubrik", self.title)
        self.logo = QLineEdit(appearance.logo)
        self.logo.setPlaceholderText("Ingen logotyp")
        self.logo.setToolTip("Kommunens logotyp, till vänster om rubriken: PNG, JPEG, SVG, WebP eller GIF. Den "
                             "kopieras till webbkartans mapp. Välj en som syns mot toppfältets färg.")
        choose = QPushButton("Välj…")
        choose.clicked.connect(self._choose_logo)
        remove = QPushButton("Ta bort")
        remove.clicked.connect(self.logo.clear)
        logo_row = QHBoxLayout()
        logo_row.addWidget(self.logo, 1)
        logo_row.addWidget(choose)
        logo_row.addWidget(remove)
        form.addRow("Logotyp", logo_row)
        self.logo_size = QSpinBox()
        self.logo_size.setRange(utseende.MIN_LOGO_SIZE - 1, utseende.MAX_LOGO_SIZE)
        self.logo_size.setSpecialValueText("Automatisk")  # det lägsta värdet: lika hög som fältet
        self.logo_size.setSuffix(" px")
        self.logo_size.setValue(appearance.logo_size or self.logo_size.minimum())
        self.logo_size.setToolTip("Logotypens höjd i punkter. Automatisk = lika hög som toppfältet (utom kanterna). "
                                  "Den blir aldrig högre än fältet: gör fältet högre för en större logotyp.")
        logo_size_row = QHBoxLayout()
        logo_size_row.addWidget(self.logo_size)
        logo_size_row.addStretch(1)
        form.addRow("Logotypens storlek", logo_size_row)
        self.logo_status = QLabel()
        self.logo_status.setWordWrap(True)
        self.logo_status.setStyleSheet(theme.text_style("error"))
        self.logo_status.hide()
        form.addRow("", self.logo_status)
        self.bar_color = self._color_button(appearance.bar, utseende.BAR, "Toppfältets färg",
                                            "Toppfältets färg. Texten blir vit eller svart, det som syns bäst.")
        self.accent_color = self._color_button(appearance.accent, utseende.ACCENT, "Accentfärg",
                                               "Markeringen i kartan och texten, strecket mellan texten och kartan, "
                                               "läsmarkören och det valda i listorna. Ljusare och mörkare toner "
                                               "räknas fram så att texten går att läsa.")
        form.addRow("Toppfältets färg", self.bar_color)
        self.text_color = self._color_button(appearance.text, "#ffffff", "Rubrikens färg",
                                             "Rubrikens färg i toppfältet. Automatisk = vit eller svart, det som "
                                             "syns bäst mot fältet.")
        self.text_color.setShowNull(True, "Automatisk")
        self.text_color.setDefaultColor(QColor())  # Förvald = Automatisk
        if not appearance.text:
            self.text_color.setToNull()
        self.text_auto = QLabel("Automatisk: vit eller svart, det som syns bäst")
        self.text_auto.setEnabled(False)  # grå, som en upplysning
        text_row = QHBoxLayout()
        text_row.addWidget(self.text_color)
        text_row.addWidget(self.text_auto, 1)
        form.addRow("Rubrikens färg", text_row)
        self.font_name = QComboBox()
        self.font_name.setEditable(True)
        self.font_name.addItem(SYSTEM_FONT, "")
        for name in utseende.FONTS:
            self.font_name.addItem(name, name)
        self.font_name.setCurrentText(appearance.font or SYSTEM_FONT)
        self.font_name.setToolTip("Rubrikens typsnitt. De i listan har de flesta datorer. Skriver du ett annat namn syns det "
                             "bara hos den som har typsnittet; välj då hellre en typsnittsfil.")
        self.font_file = QLineEdit(appearance.font_file)
        self.font_file.setPlaceholderText("Ingen typsnittsfil")
        self.font_file.setToolTip("En typsnittsfil (WOFF2, WOFF, TTF eller OTF) som följer med webbkartan, så att "
                                  "rubriken ser likadan ut hos alla. Kontrollera att licensen tillåter användning på "
                                  "webben.")
        choose_font = QPushButton("Välj fil…")
        choose_font.clicked.connect(self._choose_font)
        remove_font = QPushButton("Ta bort")
        remove_font.clicked.connect(self.font_file.clear)
        font_row = QHBoxLayout()
        font_row.addWidget(self.font_name, 1)
        font_row.addWidget(self.font_file, 1)
        font_row.addWidget(choose_font)
        font_row.addWidget(remove_font)
        form.addRow("Rubrikens typsnitt", font_row)
        self.title_size = QSpinBox()
        self.title_size.setRange(utseende.MIN_TITLE_SIZE - 1, utseende.MAX_TITLE_SIZE)
        self.title_size.setSpecialValueText("Automatisk")  # det lägsta värdet: storleken följer fältets höjd
        self.title_size.setSuffix(" px")
        self.title_size.setValue(appearance.title_size or self.title_size.minimum())
        self.title_size.setToolTip("Rubrikens storlek i punkter. Automatisk = efter toppfältets höjd (16–26 punkter). "
                                   "I mobilen blir rubriken högst 26 punkter.")
        size_row = QHBoxLayout()
        size_row.addWidget(self.title_size)
        size_row.addStretch(1)
        form.addRow("Rubrikens storlek", size_row)
        self.font_status = QLabel()
        self.font_status.setWordWrap(True)
        self.font_status.setStyleSheet(theme.text_style("error"))
        self.font_status.hide()
        form.addRow("", self.font_status)
        self.font_name.currentTextChanged.connect(self._update)
        self.font_file.textChanged.connect(self._update)
        self.text_status = QLabel()
        self.text_status.setWordWrap(True)
        self.text_status.setStyleSheet(theme.text_style("error"))
        self.text_status.hide()
        form.addRow("", self.text_status)
        for button in (self.bar_color, self.text_color):
            button.colorChanged.connect(self._text_contrast)
        self.bar_height = QSpinBox()
        self.bar_height.setRange(utseende.MIN_HEIGHT, utseende.MAX_HEIGHT)
        self.bar_height.setSuffix(" px")
        self.bar_height.setValue(appearance.height or utseende.HEIGHT)
        self.bar_height.setToolTip(f"Toppfältets höjd i punkter; förvalet är {utseende.HEIGHT}. Logotypen blir lika "
                                   "hög som fältet och rubriken lite större i ett högt fält. I mobilen blir fältet "
                                   "högst 51 punkter, så att texten och kartan får plats.")
        height_row = QHBoxLayout()
        height_row.addWidget(self.bar_height)
        height_row.addStretch(1)
        form.addRow("Toppfältets höjd", height_row)
        form.addRow("Accentfärg", self.accent_color)
        reset = QPushButton("Återställ standard")
        reset.setToolTip("Rita-märkets färger, planens titel, ingen logotyp och sidans typsnitt.")
        reset.clicked.connect(self.reset_appearance)
        reset_row = QHBoxLayout()
        reset_row.addStretch(1)
        reset_row.addWidget(reset)
        form.addRow(reset_row)
        self.logo.textChanged.connect(self._update)
        self._text_contrast()
        box.setCollapsed(appearance == utseende.Appearance())
        box.collapsedStateChanged.connect(self._refit)
        return box

    def _color_button(self, value: str, default: str, title: str, tip: str) -> QgsColorButton:
        button = QgsColorButton()
        button.setColorDialogTitle(title)
        button.setAllowOpacity(False)
        button.setDefaultColor(QColor(default))  # menyn har Förvald färg
        button.setShowNoColor(False)
        button.setColor(QColor(value or default))
        button.setToolTip(tip)
        button.setMinimumWidth(120)
        return button

    def appearance(self) -> utseende.Appearance:
        """Webbkartans utseende som det är valt (färger som är förvalet blir tomma)."""
        return utseende.Appearance(
            title=self.title.text().strip(), logo=self.logo.text().strip(),
            bar=utseende.color(self.bar_color.color().name(), utseende.BAR),
            accent=utseende.color(self.accent_color.color().name(), utseende.ACCENT),
            font="" if self.font_name.currentText().strip() == SYSTEM_FONT else self.font_name.currentText().strip(),
            font_file=self.font_file.text().strip(),
            logo_size=0 if self.logo_size.value() == self.logo_size.minimum() else self.logo_size.value(),
            title_size=0 if self.title_size.value() == self.title_size.minimum() else self.title_size.value(),
            text="" if self.text_color.isNull() else self.text_color.color().name(),
            height=0 if self.bar_height.value() == utseende.HEIGHT else self.bar_height.value())

    def _text_contrast(self, *_) -> None:
        """Varnar (men stoppar inget) när rubrikens färg är svår att läsa mot toppfältet."""
        look = self.appearance()
        self.text_auto.setVisible(not look.text)
        problem = utseende.text_problem(look.text, look.bar)
        self.text_status.setText(problem or "")
        if self.text_status.isHidden() == bool(problem):
            self.text_status.setVisible(bool(problem))
            self._refit()

    def reset_appearance(self) -> None:
        """Knappen Återställ standard: allt i rutan Utseende som förvalet."""
        self.title.clear()
        self.logo.clear()
        self.font_name.setCurrentText(SYSTEM_FONT)
        self.font_file.clear()
        self.bar_color.setColor(QColor(utseende.BAR))
        self.accent_color.setColor(QColor(utseende.ACCENT))
        self.text_color.setToNull()
        self.bar_height.setValue(utseende.HEIGHT)
        self.title_size.setValue(self.title_size.minimum())
        self.logo_size.setValue(self.logo_size.minimum())
        self._text_contrast()
        self._update()

    def _choose_font(self) -> None:
        """Väljer en typsnittsfil; typsnittets namn läses ur filen när Qt kan det."""
        start = self.font_file.text().strip() or str(self.document_path().parent if self.document_path() else "")
        path, _ = QFileDialog.getOpenFileName(self, "Välj typsnittsfil", start, FONT_FILTER)
        if not path:
            return
        self.font_file.setText(path)
        loaded = QFontDatabase.addApplicationFont(path)
        if loaded >= 0:
            families = QFontDatabase.applicationFontFamilies(loaded)
            if families:
                self.font_name.setCurrentText(families[0])

    def _choose_logo(self) -> None:
        start = self.logo.text().strip() or str(self.document_path().parent if self.document_path() else "")
        path, _ = QFileDialog.getOpenFileName(self, "Välj logotyp", start, LOGO_FILTER)
        if path:
            self.logo.setText(path)

    def _refit(self, *_) -> None:
        if self.isVisible():
            self.setMinimumHeight(0)
            self._fit()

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
        self.resize(max(self.width(), self.minimumSizeHint().width()), self.height())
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
        error = self._preview(document, self.appearance())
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
        logo = utseende.logo_problem(self.logo.text())
        self.logo_status.setText(logo or "")
        self.logo_status.setVisible(bool(logo))
        look = self.appearance()
        font = utseende.font_problem(look.font, look.font_file)
        self.font_status.setText(font or "")
        self.font_status.setVisible(bool(font))
        ok = self._document_ok() and not logo and not font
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
