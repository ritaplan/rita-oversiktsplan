"""Symbolhanteraren: ställ in hur planens grupper och värden ritas, med pluginets symboler som förval.

Till vänster grupperna (som i lagerpanelen) med sina värden; till höger gruppens symbol (kant och linje, punktform,
fyllning), gruppens punktsymbol (storlek, egen SVG) och det valda värdets färg, med en förhandsvisning av yta, linje
och punkt. Utvecklingsinriktningen har i stället för gruppens symbol sitt schema (storlek per sambandsnivå, täckning,
pilspetsar, inzoomning) och pilarna per tema. Det som ändrats från förvalet
står i fetstil. Bara webbsäkra val, så att stilarna för GeoServer fungerar som förut (se :mod:`..core.styles`).

Dialogen ändrar ingenting själv: pluginet sparar :meth:`SymbolDialog.overrides` i planen och ritar om kartan."""
from __future__ import annotations

import copy
from typing import Optional

from qgis.core import QgsSymbolLayerUtils, QgsWkbTypes
from qgis.gui import QgsColorButton
from qgis.PyQt.QtCore import QSize, Qt
from qgis.PyQt.QtGui import QColor, QIcon, QPixmap
from qgis.PyQt.QtWidgets import (QCheckBox, QComboBox, QDialogButtonBox, QDoubleSpinBox, QFileDialog,
                                 QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                                 QPushButton, QScrollArea, QSpinBox, QSplitter, QTreeWidget, QTreeWidgetItem,
                                 QVBoxLayout, QWidget)

from ..core import model, styles, symbol_settings, symbology
from ..core.styles import Overrides
from . import theme
from .dialog_window import DialogWindow, MessageBox as QMessageBox

KEY_ROLE = Qt.ItemDataRole.UserRole
VALUE_ROLE = Qt.ItemDataRole.UserRole + 1
OWN_DASH = "Egen strecktyp…"
DEVELOPMENT = "utvecklingsinriktning"
LAND_USE = "markochvattenanvandning"
INTRO = ("Välj en grupp eller ett värde till vänster. Gruppen bestämmer symbolen (kant och linje, punktform, fyllning) "
         "och värdet bestämmer färgen. Det du ändrat står i fetstil. Inställningarna sparas i planen, så att alla som "
         "öppnar den ser samma symboler, och följer med till stilarna för GeoServer.")
NO_SVG = "Ingen (enkel punktform)"
ARROW_CHOICES = (("Där linjen slutar", styles.END), ("I båda ändar", styles.BOTH), ("Inga pilar", styles.NONE))
LEVEL_COLUMNS = (("Band", "line_widths", "line_width", 0.3, 15.0), ("Ring", "node_sizes", "node_size", 1.0, 30.0),
                 ("Ytans kant", "edge_widths", "edge_width", 0.1, 5.0))
GEOMETRIES = (("Yta", QgsWkbTypes.GeometryType.PolygonGeometry), ("Linje", QgsWkbTypes.GeometryType.LineGeometry),
              ("Punkt", QgsWkbTypes.GeometryType.PointGeometry))


def _qcolor(color) -> QColor:
    return QColor(*color)


class SymbolDialog(DialogWindow):
    """``values`` är planens värden per grupp (gruppens nyckel → värden i planens ÖP-katalog)."""

    def __init__(self, values: dict[str, list[str]], overrides: Optional[Overrides] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Symbolhanteraren")
        self.resize(1040, 760)
        self.values = values
        overrides = symbol_settings.clean(overrides or Overrides())
        self._groups: dict[str, dict] = copy.deepcopy(overrides.groups)
        self._colors: dict[str, dict] = copy.deepcopy(overrides.colors)
        self._symbols: dict[str, str] = dict(overrides.symbols)
        self._key: Optional[str] = None
        self._value: Optional[str] = None
        self._loading = False

        intro = QLabel(INTRO)
        intro.setWordWrap(True)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIconSize(QSize(16, 16))
        for category in model.CATEGORIES:
            if category.key not in styles.GROUPS:
                continue
            top = QTreeWidgetItem([category.alias])
            top.setData(0, KEY_ROLE, category.key)
            for value in values.get(category.key, []):
                child = QTreeWidgetItem([value])
                child.setData(0, KEY_ROLE, category.key)
                child.setData(0, VALUE_ROLE, value)
                top.addChild(child)
            self.tree.addTopLevelItem(top)
        self.tree.currentItemChanged.connect(self._select)

        # -- gruppens symbol ---------------------------------------------------------------------------------------------
        self.group_box = QGroupBox("Gruppens symbol")
        form = QFormLayout(self.group_box)
        self.dash = QComboBox()
        for label, dash in styles.DASHES:
            self.dash.addItem(label, dash)
        self.dash.addItem(OWN_DASH, None)
        self.dash.setToolTip("Kantens och linjernas strecktyp.")
        self.own_dash = QLineEdit()
        self.own_dash.setPlaceholderText("streck;mellanrum i mm, t.ex. 4;1;1;1")
        self.own_dash.setToolTip("Egna strecklängder i millimeter: streck och mellanrum om vartannat, ett jämnt antal "
                                 "tal åtskilda med semikolon.")
        dash_row = QHBoxLayout()
        dash_row.addWidget(self.dash, 1)
        dash_row.addWidget(self.own_dash, 1)
        form.addRow("Kant och linje", dash_row)
        self.width = QDoubleSpinBox()
        self.width.setRange(symbol_settings.MIN_WIDTH, symbol_settings.MAX_WIDTH)
        self.width.setSingleStep(0.1)
        self.width.setDecimals(2)
        self.width.setSuffix(" mm")
        self.width.setToolTip("Kantens och linjernas tjocklek i kommunkartan (linjer och punkter blir mindre när man "
                              "zoomar ut).")
        form.addRow("Tjocklek", self.width)
        self.shape = QComboBox()
        for label, shape, angle in styles.SHAPES:
            self.shape.addItem(label, (shape, angle))
        self.shape.setToolTip("Punkternas form.")
        form.addRow("Punktform", self.shape)
        self.hollow = QCheckBox("Ingen fyllning och ihålig punkt")
        self.hollow.setToolTip("Som underlag som kommunen redovisar men inte ställer sig bakom.")
        form.addRow("", self.hollow)
        self.band = QCheckBox("Bred bård innanför kanten, namnet längs kanten")
        self.band.setToolTip("Som i tryckta översiktsplaner: bården visar var området gäller utan att täcka "
                             "markanvändningen.")
        form.addRow("", self.band)
        self.edge = QCheckBox("Kantlinje runt ytorna")
        self.edge.setToolTip("Mark- och vattenanvändningen har som förval ingen kant. Kanten ritas i en mörkare ton "
                             "av ytans färg, med strecktypen och tjockleken ovan.")
        form.addRow("", self.edge)
        self.fill = QSpinBox()
        self.fill.setRange(0, 100)
        self.fill.setSuffix(" %")
        self.fill.setToolTip("Hur mycket ytornas färg täcker (100 % = helt täckande, 0 % = bara kanten).")
        form.addRow("Fyllning", self.fill)
        self.reset_group = QPushButton("Återställ gruppen till förval")
        form.addRow("", self.reset_group)

        # -- utvecklingsinriktningens schema -----------------------------------------------------------------------------
        self.development_box = QGroupBox("Utvecklingsinriktningens schema")
        development_form = QFormLayout(self.development_box)
        grid = QGridLayout()
        self.level_spins: dict[str, list[QDoubleSpinBox]] = {}
        for column, (label, key, _, low, high) in enumerate(LEVEL_COLUMNS, start=1):
            grid.addWidget(QLabel(label), 0, column)
            self.level_spins[key] = []
            for row, level in enumerate(styles.DEVELOPMENT_LEVELS, start=1):
                spin = QDoubleSpinBox()
                spin.setRange(low, high)
                spin.setDecimals(1)
                spin.setSingleStep(0.1 if high <= 5 else 0.5)
                spin.setSuffix(" mm")
                self.level_spins[key].append(spin)
                grid.addWidget(spin, row, column)
        for row, level in enumerate(styles.DEVELOPMENT_LEVELS, start=1):
            grid.addWidget(QLabel(level.label), row, 0)
        development_form.addRow(QLabel("Storlek efter sambandsnivå (i kommunkartan; bandets bredd, ringens diameter "
                                       "och ytans kant)"))
        development_form.addRow(grid)
        self.band_opacity = QSpinBox()
        self.band_opacity.setRange(0, 100)
        self.band_opacity.setSuffix(" %")
        self.band_opacity.setToolTip("Hur mycket banden och ringarna täcker (markanvändningen syns under).")
        development_form.addRow("Band och ringar täcker", self.band_opacity)
        self.area_opacity = QSpinBox()
        self.area_opacity.setRange(0, 100)
        self.area_opacity.setSuffix(" %")
        development_form.addRow("Ytorna täcker", self.area_opacity)
        self.soft_edge = QCheckBox("Mjuk kant på ytorna (av: en enkel kant)")
        development_form.addRow("", self.soft_edge)
        self.development_dash = QComboBox()
        for label, dash in styles.DASHES:
            self.development_dash.addItem(label, dash)
        self.development_dash.setToolTip("Bandens strecktyp. Strecken skalas med bandets bredd.")
        development_form.addRow("Banden", self.development_dash)
        self.arrow_size = QDoubleSpinBox()
        self.arrow_size.setRange(0.0, 5.0)
        self.arrow_size.setSingleStep(0.1)
        self.arrow_size.setDecimals(1)
        self.arrow_size.setSuffix(" × bandet")
        self.arrow_size.setToolTip("Pilspetsens storlek i förhållande till bandets bredd. 0 = inga pilspetsar alls. "
                                   "Vilka ändar som får pil väljer du per tema (välj ett tema i listan).")
        development_form.addRow("Pilspets", self.arrow_size)
        self.zoom = QSpinBox()
        self.zoom.setRange(10, 100)
        self.zoom.setSuffix(" %")
        self.zoom.setToolTip(f"Inzoomat (från 1:{styles.DEVELOPMENT_ZOOM_SCALE:,}".replace(",", " ")
                             + ") ritas schemat mindre, så här stort i förhållande till kommunkartan.")
        development_form.addRow("Inzoomat", self.zoom)
        self.reset_development = QPushButton("Återställ schemat till förval")
        development_form.addRow("", self.reset_development)

        # -- gruppens punktsymbol ----------------------------------------------------------------------------------------
        self.point_box = QGroupBox("Punktsymbol")
        point_form = self._point_form = QFormLayout(self.point_box)
        self.point_size = QDoubleSpinBox()
        self.point_size.setRange(symbol_settings.MIN_POINT, symbol_settings.MAX_POINT)
        self.point_size.setSingleStep(0.2)
        self.point_size.setDecimals(1)
        self.point_size.setSuffix(" mm")
        self.point_size.setToolTip("Punkternas storlek i kommunkartan (de blir mindre när man zoomar ut).")
        point_form.addRow("Storlek", self.point_size)
        self.svg = QComboBox()
        self.svg.setToolTip("En egen symbol (SVG) i stället för punktformen. Den sparas i planen och följer med till "
                            "GeoServer som en egen fil.")
        self.choose_svg = QPushButton("Välj SVG-fil…")
        svg_row = QHBoxLayout()
        svg_row.addWidget(self.svg, 1)
        svg_row.addWidget(self.choose_svg)
        point_form.addRow("Egen symbol", svg_row)
        self.svg_color = QCheckBox("Färga symbolen med värdets färg (vitt och genomskinligt behålls)")
        point_form.addRow("", self.svg_color)
        self.note = QLabel()
        self.note.setWordWrap(True)
        point_form.addRow(self.note)

        # -- värdets färg ------------------------------------------------------------------------------------------------
        self.value_box = QGroupBox("Värdets färg")
        value_form = QFormLayout(self.value_box)
        self.color = QgsColorButton()
        self.color.setAllowOpacity(False)
        self.color.setShowNoColor(False)
        self.color.setMinimumWidth(120)
        value_form.addRow("Färg", self.color)
        self.arrows = QComboBox()
        for label, value in ARROW_CHOICES:
            self.arrows.addItem(label, value)
        self.arrows.setToolTip("Pilspetsar på temats linjer när inget annat valts i Tilldela innehåll.")
        self.arrows_label = QLabel("Pilspetsar")
        value_form.addRow(self.arrows_label, self.arrows)
        self.reset_color = QPushButton("Återställ färgen")
        value_form.addRow("", self.reset_color)

        # -- förhandsvisning ---------------------------------------------------------------------------------------------
        preview_box = QGroupBox("Förhandsvisning")
        preview_row = QHBoxLayout(preview_box)
        self.previews: dict[str, QLabel] = {}
        for label, _ in GEOMETRIES:
            column = QVBoxLayout()
            image = QLabel()
            image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            image.setMinimumSize(96, 64)
            column.addWidget(image)
            caption = QLabel(label)
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column.addWidget(caption)
            preview_row.addLayout(column)
            self.previews[label] = image

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(self.group_box)
        right_layout.addWidget(self.development_box)
        right_layout.addWidget(self.point_box)
        right_layout.addWidget(self.value_box)
        right_layout.addWidget(preview_box)
        right_layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(right)

        splitter = QSplitter()
        splitter.addWidget(self.tree)
        splitter.addWidget(scroll)
        splitter.setStretchFactor(0, 0)  # listan får inte tränga ihop inställningarna
        splitter.setStretchFactor(1, 1)

        self.reset_all = QPushButton("Återställ allt till förval")
        self.export_button = QPushButton("Spara som fil…")
        self.export_button.setToolTip("Spara inställningarna som en fil, till exempel för att använda dem i nästa plan.")
        self.import_button = QPushButton("Läs in fil…")
        self.import_button.setToolTip("Läs in inställningar som sparats från en annan plan. De ersätter planens.")
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText("Spara")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        bottom = QHBoxLayout()
        bottom.addWidget(self.reset_all)
        bottom.addWidget(self.export_button)
        bottom.addWidget(self.import_button)
        bottom.addStretch(1)
        bottom.addWidget(self.buttons)

        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(splitter, 1)
        layout.addLayout(bottom)

        for signal in (self.dash.currentIndexChanged, self.own_dash.textChanged, self.width.valueChanged,
                       self.shape.currentIndexChanged, self.hollow.toggled, self.band.toggled, self.edge.toggled,
                       self.fill.valueChanged, self.band_opacity.valueChanged, self.area_opacity.valueChanged,
                       self.soft_edge.toggled, self.development_dash.currentIndexChanged, self.arrow_size.valueChanged,
                       self.zoom.valueChanged, self.point_size.valueChanged, self.svg.currentIndexChanged,
                       self.svg_color.toggled, *(spin.valueChanged for spins in self.level_spins.values()
                                                for spin in spins)):
            signal.connect(self._group_changed)
        self.arrows.currentIndexChanged.connect(self._arrows_changed)
        self.choose_svg.clicked.connect(self._choose_svg)
        self.reset_development.clicked.connect(self._reset_group)
        self.color.colorChanged.connect(self._color_changed)
        self.reset_group.clicked.connect(self._reset_group)
        self.reset_color.clicked.connect(self._reset_color)
        self.reset_all.clicked.connect(self._reset_all)
        self.export_button.clicked.connect(self._export)
        self.import_button.clicked.connect(self._import)

        self._mark_changed()
        if self.tree.topLevelItemCount():
            self.tree.setCurrentItem(self.tree.topLevelItem(0))

    # -- resultat ---------------------------------------------------------------------------------------------------------
    def overrides(self) -> Overrides:
        return symbol_settings.clean(Overrides(copy.deepcopy(self._groups), copy.deepcopy(self._colors),
                                               dict(self._symbols)))

    # -- val i trädet -----------------------------------------------------------------------------------------------------
    def select(self, key: str, value: Optional[str] = None) -> None:
        """Väljer en grupp (och ett värde) i trädet."""
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            if top.data(0, KEY_ROLE) != key:
                continue
            if value is None:
                self.tree.setCurrentItem(top)
                return
            for j in range(top.childCount()):
                if top.child(j).data(0, VALUE_ROLE) == value:
                    self.tree.setCurrentItem(top.child(j))
                    return

    def _select(self, item, _previous=None) -> None:
        if item is None:
            return
        self._key = item.data(0, KEY_ROLE)
        self._value = item.data(0, VALUE_ROLE)
        self._show()

    def _show(self) -> None:
        """Visar den valda gruppens och det valda värdets inställningar."""
        key = self._key
        if key is None:
            return
        self._loading = True
        try:
            with styles.overridden(self.overrides()):
                group = styles.group_for(key)
                scheme = styles.development()
            development = key == DEVELOPMENT
            land_use = key == LAND_USE
            self.group_box.setVisible(not development)
            self.development_box.setVisible(development)
            self._show_development(scheme)
            self._show_points(key, group)
            index = self.dash.findData(group.dash)
            self.dash.setCurrentIndex(index if index >= 0 else self.dash.count() - 1)
            self.own_dash.setText(group.dash if index < 0 else "")
            self.own_dash.setVisible(index < 0)
            self.width.setValue(group.width)
            # findData jämför inte Python-tupler i Qt 6, så sök i listan själv
            shape_index = next((i for i, (_, shape, angle) in enumerate(styles.SHAPES)
                                if (shape, angle) == (group.shape, group.angle)), 0)
            self.shape.setCurrentIndex(shape_index)
            self.hollow.setChecked(group.hollow)
            self.band.setChecked(bool(group.band))
            self.edge.setChecked(group.edge)
            alpha = styles.default_fill_alpha(key) if group.fill_alpha is None else group.fill_alpha
            self.fill.setValue(round(alpha * 100 / 255))
            self.hollow.setEnabled(not land_use)
            self.band.setEnabled(not land_use and key not in styles.NO_BAND)
            self.edge.setVisible(land_use)
            self.hollow.setVisible(not land_use)
            self.band.setVisible(not land_use)
            self.group_box.setTitle(f"Gruppens symbol: {self._alias(key)}")
            has_value = self._value is not None
            self.value_box.setEnabled(has_value)
            title = "Värdets färg och pilar" if development else "Värdets färg"
            self.value_box.setTitle(f"{title}: {self._value}" if has_value else f"{title} (välj ett värde)")
            self.arrows.setVisible(development)
            self.arrows_label.setVisible(development)
            if has_value:
                self.color.setColor(_qcolor(self._color_of(key, self._value)))
                if development:
                    wanted = scheme.arrows.get(self._value, styles.arrows_for(self._value))
                    self.arrows.setCurrentIndex(max(self.arrows.findData(wanted), 0))
        finally:
            self._loading = False
        self._update_preview()

    def _show_development(self, scheme: styles.Development) -> None:
        for _, key, name, _, _ in LEVEL_COLUMNS:
            for spin, level in zip(self.level_spins[key], scheme.levels):
                spin.setValue(getattr(level, name))
        self.band_opacity.setValue(round(scheme.band_alpha * 100 / 255))
        self.area_opacity.setValue(round(scheme.area_alpha * 100 / 255))
        self.soft_edge.setChecked(scheme.soft_edge)
        self.development_dash.setCurrentIndex(max(self.development_dash.findData(scheme.dash), 0))
        self.arrow_size.setValue(scheme.arrow_factor)
        self.zoom.setValue(round(scheme.zoom_factor * 100))

    def _show_points(self, key: str, group: styles.Group) -> None:
        development = key == DEVELOPMENT
        self.point_box.setTitle("Punktsymbol (noder)" if development else "Punktsymbol")
        self._point_form.setRowVisible(self.point_size, not development)
        self.point_size.setValue(group.point_size or styles.default_point_size(group.shape))
        self.svg.clear()
        self.svg.addItem(NO_SVG, None)
        for name in sorted(self._symbols):
            self.svg.addItem(name, name)
        self.svg.setCurrentIndex(max(self.svg.findData(group.svg), 0) if group.svg else 0)
        self.svg_color.setChecked(group.svg_color)
        self.svg_color.setEnabled(group.svg is not None)
        self.shape.setEnabled(group.svg is None)
        self.note.setText("Nodernas storlek styrs av schemat (ringen)." if development and group.svg else "")
        self.note.setVisible(bool(self.note.text()))

    @staticmethod
    def _alias(key: str) -> str:
        return next((c.alias for c in model.CATEGORIES if c.key == key), key)

    def _color_of(self, key: str, value: str):
        with styles.overridden(self.overrides()):
            style = styles.style_for(key, value)
        return (style or symbology.FALLBACK).color

    # -- ändringar --------------------------------------------------------------------------------------------------------
    def _point_changes(self) -> dict:
        changes = {"svg": self.svg.currentData(), "svg_color": self.svg_color.isChecked()}
        if self._key != DEVELOPMENT:
            changes["point_size"] = round(self.point_size.value(), 1)
        return changes

    def _development_changed(self) -> None:
        old = self._groups.get(DEVELOPMENT, {})
        wanted = {key: [round(spin.value(), 2) for spin in self.level_spins[key]] for _, key, _, _, _ in LEVEL_COLUMNS}
        default = styles.default_development()
        for key, widget, base in (("band_alpha", self.band_opacity, default.band_alpha),
                                  ("area_alpha", self.area_opacity, default.area_alpha)):
            # oförändrad procent: behåll förvalets värde (procenten avrundas)
            wanted[key] = base if widget.value() == round(base * 100 / 255) else round(widget.value() * 255 / 100)
        wanted.update({"soft_edge": self.soft_edge.isChecked(), "dash": self.development_dash.currentData(),
                       "arrow_factor": round(self.arrow_size.value(), 2), "zoom_factor": self.zoom.value() / 100,
                       **self._point_changes()})
        if "arrows" in old:
            wanted["arrows"] = old["arrows"]
        self._set_group(DEVELOPMENT, symbol_settings.clean_group(DEVELOPMENT, wanted))
        self._loading = True
        try:
            self._show_points(DEVELOPMENT, self._current_group())
        finally:
            self._loading = False

    def _current_group(self) -> styles.Group:
        with styles.overridden(self.overrides()):
            return styles.group_for(self._key)

    def _arrows_changed(self, *_) -> None:
        if self._loading or self._key != DEVELOPMENT or self._value is None:
            return
        changes = dict(self._groups.get(DEVELOPMENT, {}))
        arrows = dict(changes.get("arrows", {}))
        arrows[self._value] = self.arrows.currentData()
        changes["arrows"] = arrows
        self._set_group(DEVELOPMENT, symbol_settings.clean_group(DEVELOPMENT, changes))

    def _choose_svg(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Välj en egen punktsymbol", "", "SVG-bilder (*.svg)")
        if path:
            self.add_svg(path)

    def add_svg(self, path: str) -> Optional[str]:
        """Läser in en SVG-fil som gruppens punktsymbol. Visar varför om den inte går att använda i webbkartor."""
        from pathlib import Path
        try:
            text = Path(path).read_text(encoding="utf-8")
            overrides = Overrides(symbols=self._symbols)
            name = symbol_settings.add_symbol(overrides, Path(path).name, text)
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            QMessageBox.warning(self, "Symbolhanteraren", f"{Path(path).name} kan inte användas: {exc}")
            return None
        self._loading = True
        try:
            self._show_points(self._key, self._current_group())
            self.svg.setCurrentIndex(self.svg.findData(name))
        finally:
            self._loading = False
        self._group_changed()
        return name

    def _group_changed(self, *_) -> None:
        if self._loading or self._key is None:
            return
        if self._key == DEVELOPMENT:
            self._development_changed()
            return
        own = self.dash.currentData() is None
        self.own_dash.setVisible(own)
        dash = self.own_dash.text().strip() if own else self.dash.currentData()
        if not symbol_settings.valid_dash(dash):
            self.own_dash.setStyleSheet(theme.text_style("error"))
            return
        self.own_dash.setStyleSheet("")
        shape, angle = self.shape.currentData()
        wanted = {"dash": dash, "width": round(self.width.value(), 2), "shape": shape, "angle": angle,
                  "fill_alpha": round(self.fill.value() * 255 / 100), "point_size": round(self.point_size.value(), 1)}
        if self._key == LAND_USE:
            wanted["edge"] = self.edge.isChecked()
        else:
            wanted["hollow"] = self.hollow.isChecked()
            if self._key not in styles.NO_BAND:
                wanted["band"] = self.band.isChecked()
        if self.fill.value() == round(styles.default_fill_alpha(self._key) * 100 / 255):
            wanted["fill_alpha"] = styles.default_fill_alpha(self._key)  # oförändrad procent: behåll förvalets värde
        if "point_size" not in self._groups.get(self._key, {}) and \
                self.point_size.value() == styles.default_point_size(self._current_group().shape):
            wanted["point_size"] = None  # storleken följer formens förval tills man ändrar den
        wanted.update({k: v for k, v in self._point_changes().items() if k != "point_size"})
        self._set_group(self._key, symbol_settings.clean_group(self._key, wanted))
        self._loading = True
        try:
            self._show_points(self._key, self._current_group())
        finally:
            self._loading = False

    def _set_group(self, key: str, changes: dict) -> None:
        if changes:
            self._groups[key] = changes
        else:
            self._groups.pop(key, None)
        self._mark_changed()
        self._update_preview()

    def _color_changed(self, color: QColor) -> None:
        if self._loading or self._key is None or self._value is None or not color.isValid():
            return
        rgb = (color.red(), color.green(), color.blue())
        default = styles.default_style(self._key, self._value)
        values = self._colors.setdefault(self._key, {})
        if default is not None and tuple(default.color) == rgb:
            values.pop(self._value, None)
        else:
            values[self._value] = rgb
        if not values:
            self._colors.pop(self._key, None)
        self._mark_changed()
        self._update_preview()

    def _reset_group(self) -> None:
        if self._key is not None:
            self._groups.pop(self._key, None)
            self._mark_changed()
            self._show()

    def _reset_color(self) -> None:
        if self._key is not None and self._value is not None:
            self._colors.get(self._key, {}).pop(self._value, None)
            if not self._colors.get(self._key):
                self._colors.pop(self._key, None)
            self._mark_changed()
            self._show()

    def _reset_all(self) -> None:
        answer = QMessageBox.question(self, "Återställ allt", "Ska alla grupper och färger få pluginets förval igen?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._groups, self._colors, self._symbols = {}, {}, {}
        self._mark_changed()
        self._show()

    def set_overrides(self, overrides: Overrides) -> None:
        overrides = symbol_settings.clean(overrides)
        self._groups, self._colors = copy.deepcopy(overrides.groups), copy.deepcopy(overrides.colors)
        self._symbols = dict(overrides.symbols)
        self._mark_changed()
        self._show()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Spara symbolinställningar", "symboler.json", "JSON (*.json)")
        if not path:
            return
        try:
            symbol_settings.save_file(path, self.overrides())
        except OSError as exc:
            QMessageBox.warning(self, "Symbolhanteraren", f"Kunde inte spara filen: {exc}")

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Läs in symbolinställningar", "", "JSON (*.json)")
        if not path:
            return
        try:
            self.set_overrides(symbol_settings.load_file(path))
        except ValueError as exc:
            QMessageBox.warning(self, "Symbolhanteraren", str(exc))

    # -- visning ----------------------------------------------------------------------------------------------------------
    def _mark_changed(self) -> None:
        """Fetstil för det som ändrats från förvalet, och färgrutor vid värdena."""
        overrides = self.overrides()
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            key = top.data(0, KEY_ROLE)
            changed_colors = overrides.colors.get(key, {})
            font = top.font(0)
            font.setBold(key in overrides.groups or bool(changed_colors))
            top.setFont(0, font)
            for j in range(top.childCount()):
                child = top.child(j)
                value = child.data(0, VALUE_ROLE)
                font = child.font(0)
                font.setBold(value in changed_colors)
                child.setFont(0, font)
                swatch = QPixmap(16, 16)
                swatch.fill(_qcolor(self._color_of(key, value)))
                child.setIcon(0, QIcon(swatch))

    def _update_preview(self) -> None:
        key = self._key
        if key is None:
            return
        value = self._value or next(iter(self.values.get(key, [])), None)
        with styles.overridden(self.overrides()):
            group = styles.group_for(key)
            style = (styles.style_for(key, value) if value else None) or symbology.FALLBACK
            for label, geometry in GEOMETRIES:
                if key == DEVELOPMENT:
                    symbol = symbology.development_symbol(style, styles.development().levels[1], geometry)
                else:
                    symbol = symbology.symbol(style, group, geometry)
                pixmap = QgsSymbolLayerUtils.symbolPreviewPixmap(symbol, QSize(88, 56))
                self.previews[label].setPixmap(pixmap)
