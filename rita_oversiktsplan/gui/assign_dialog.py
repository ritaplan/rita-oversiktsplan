"""Dialogen "Tilldela innehåll": välj grupp och innehållstyp för en ritad yta, linje eller punkt, och fyll i det som
gäller just det objektet (namn, precisering, kompletterande innehållstyp …). Det som gäller allt innehåll i planen,
som planhändelse och vertikal avgränsning, ställs in under Planens uppgifter och följer med automatiskt."""
from __future__ import annotations

from typing import Optional

from qgis.PyQt.QtCore import QModelIndex, Qt, pyqtSignal
from qgis.PyQt.QtGui import QStandardItem, QStandardItemModel
from qgis.PyQt.QtWidgets import (QCheckBox, QComboBox, QCompleter, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
                                 QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget)

from ..core import model, opkatalog, styles
from ..core.content import Assignment
from . import theme
from .dialog_window import DialogWindow
from .richtext import plain

NONE = "– ingen –"
GEOMETRY_WORDS = {**{suffix: word for suffix, _, word in model.GEOMETRIES}, model.NO_GEOMETRY: "utan geometri"}


# det senaste valet som är förvalt för nästa objekt: namn, precisering och status hör till det enskilda objektet
REMEMBERED = ("innehallstyp_varde", "kompletterandeInnehallstyp", "sambandsniva_varde")
# fält som hör till det enskilda objektet: med flera markerade ändras de bara om man skrivit något nytt
OWN_FIELDS = ("namn", "precisering", "objektidentitet_ri")
MAX_HITS = 40


class _Search(QLineEdit):
    """Sökfältet: förslagen visas medan man skriver, och Retur tar det valda förslaget (eller det första). Med tomt fält går
    Retur vidare till dialogen, som då tilldelar."""

    chosen = pyqtSignal(QModelIndex)

    def __init__(self, find):
        super().__init__()
        self._find = find  # texten -> [(rad, data)]
        self.setPlaceholderText("Sök innehållstyp, t.ex. bostäder")
        self.setClearButtonEnabled(True)
        self.hits = QStandardItemModel(self)
        completer = QCompleter(self.hits, self)
        completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        completer.setMaxVisibleItems(12)
        completer.activated[QModelIndex].connect(lambda index: self._choose(index.row()))
        self.setCompleter(completer)
        self.textEdited.connect(self.update_hits)

    def update_hits(self, text: str) -> None:
        self.hits.clear()
        for label, data in self._find(text) if text.strip() else []:
            item = QStandardItem(label)
            item.setData(data, Qt.ItemDataRole.UserRole)
            self.hits.appendRow(item)

    def _choose(self, row: int) -> None:
        if 0 <= row < self.hits.rowCount():
            self.chosen.emit(self.hits.index(row, 0))

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt-namn
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.text().strip():
            popup = self.completer().popup()
            index = popup.currentIndex() if popup.isVisible() else QModelIndex()
            popup.hide()
            self._choose(index.row() if index.isValid() else 0)
            event.accept()
            return
        super().keyPressEvent(event)


class AssignDialog(DialogWindow):
    def __init__(self, suffix: str, lookups: dict[str, list[str]], current: Optional[dict] = None,
                 category: Optional[model.Category] = None, parent=None, last: Optional[Assignment] = None,
                 others: int = 0):
        """``suffix`` är geometrin (polygon, line, point), ``lookups`` värdena i planens uppslagstabeller och
        ``current``/``category`` det objektet redan har, när man byter typ på tilldelat innehåll. ``last`` är det senaste
        valet, som är förvalt för otilldelad geometri, och ``others`` hur många andra objekt som är markerade och kan få
        samma innehåll."""
        super().__init__(parent)
        self.lookups = lookups
        self.catalog = opkatalog.bundled()
        self.categories = model.categories_for(suffix)
        self.setWindowTitle(f"Tilldela innehåll – {GEOMETRY_WORDS[suffix]}")
        self.setMinimumWidth(520)

        self.search = _Search(self.find_types)
        self.search.chosen.connect(self._found)
        self.group = QComboBox()
        for c in self.categories:
            self.group.addItem(c.alias, c.key)
        self.value = QComboBox()
        self.complement = QComboBox()
        self.sambandsniva = QComboBox()
        self.namn = QLineEdit()
        self.namn.setPlaceholderText("Valfritt, t.ex. ett områdes namn")
        self.precisering = QPlainTextEdit()
        self.precisering.setPlaceholderText("Kommunens precisering av innehållet (valfritt)")
        self.precisering.setFixedHeight(4 * self.precisering.fontMetrics().lineSpacing() + 14)
        self.utbyggnadsordning = QComboBox()
        self.utbyggnadsordning.setEditable(True)  # planens etapper, eller egen text
        self.utbyggnadsordning.addItem("")
        self.utbyggnadsordning.addItems(lookups.get("utbyggnadsordning", []))
        self.utbyggnadsordning.lineEdit().setPlaceholderText("Ingen etapp")
        self.utbyggnadsordning.setToolTip("Etappen i planens utbyggnadsordning (ställs in under Planens uppgifter, "
                                          "fliken Utbyggnadsordning). Tom för befintlig eller bevarad användning.")
        self.status = QComboBox()
        self.status.setEditable(True)  # förslagen och planens egna ord, eller egen text
        self.status.addItem("")
        for word in dict.fromkeys((*model.STATUS_SUGGESTIONS, *lookups.get(model.STATUS_FIELD, []))):
            self.status.addItem(word)
        self.status.lineEdit().setPlaceholderText("Valfritt, t.ex. befintlig, utvecklad eller ny")
        self.status.setToolTip("Användningsstatus i Lantmäteriets specifikation: om användningen till exempel är "
                               "befintlig, utvecklad eller ny. Kommunen väljer och beskriver själv orden. Följer med "
                               "i exporten.")
        self.riksintresse = QLineEdit()
        self.riksintresse.setPlaceholderText("Id hos den myndighet som pekat ut riksintresset (valfritt)")
        self.riksintresse.setToolTip("Riksintressets identitet i den ansvariga myndighetens data, till exempel "
                                     "Naturvårdsverkets eller Trafikverkets. Följer med i exporten som en extern "
                                     "referens.")
        self.arrow_end = QCheckBox("där linjen slutar")
        self.arrow_start = QCheckBox("där linjen börjar")
        self.arrow_end.setToolTip("En pilspets i linjens sista punkt, där du slutade rita.")
        self.arrow_start.setToolTip("En pilspets i linjens första punkt, där du började rita.")
        self.arrows = QWidget()
        arrows_row = QHBoxLayout(self.arrows)
        arrows_row.setContentsMargins(0, 0, 0, 0)
        arrows_row.addWidget(self.arrow_end)
        arrows_row.addWidget(self.arrow_start)
        arrows_row.addStretch(1)
        self._arrows_touched = False  # följer temat tills man själv kryssar
        for box in (self.arrow_end, self.arrow_start):
            box.clicked.connect(lambda *_: setattr(self, "_arrows_touched", True))
        self.complement.currentIndexChanged.connect(self._default_arrows)
        self.suffix = suffix
        self.description = plain(QLabel())
        self.description.setWordWrap(True)
        theme.mute(self.description)  # dämpad färg

        self.form = QFormLayout()
        self.form.addRow("Sök", self.search)
        self.form.addRow("Grupp", self.group)
        self.form.addRow("Innehållstyp", self.value)
        self.form.addRow("", self.description)
        self.form.addRow("Kompletterande", self.complement)
        self.form.addRow("Sambandsnivå", self.sambandsniva)
        self.form.addRow("Namn", self.namn)
        self.form.addRow("Precisering", self.precisering)
        self.form.addRow("Utbyggnadsordning", self.utbyggnadsordning)
        self.form.addRow("Användningsstatus", self.status)
        self.form.addRow("Riksintressets id", self.riksintresse)
        self.form.addRow("Pilspets", self.arrows)
        note = QLabel("Planhändelse, vertikal avgränsning och andra uppgifter som gäller allt innehåll ställs in "
                      "under Planens uppgifter.")
        note.setWordWrap(True)
        theme.mute(note)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Tilldela")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(self.form)
        layout.addWidget(note)
        word = {"polygon": "ytorna", "line": "linjerna", "point": "punkterna"}.get(suffix, "objekten")
        one = {"polygon": "ytan", "line": "linjen", "point": "punkten"}.get(suffix, "objektet")
        self.chk_all = QCheckBox(f"Ge även de {others} andra markerade {word} samma innehåll" if others > 1
                                 else f"Ge även den andra markerade {one} samma innehåll")
        self.chk_all.setToolTip("Namn, precisering och riksintressets id ändras bara på de andra om du skriver något nytt.")
        self.chk_all.setChecked(others > 0)
        self.chk_all.setVisible(others > 0)
        layout.addWidget(self.chk_all)
        layout.addWidget(self.buttons)

        self.group.currentIndexChanged.connect(self._on_group)
        self.value.currentIndexChanged.connect(self._on_value)
        if current is None and category is None and last is not None and last.category in self.categories:
            category = last.category
            current = {name: last.values.get(name) for name in REMEMBERED}
        if category is not None and category in self.categories:
            self.group.setCurrentIndex(self.categories.index(category))
        self._on_group()
        if current:
            self._fill(current)
        self._own = {name: self.assignment().values.get(name) for name in OWN_FIELDS}
        self.search.setFocus()

    # -- sök ----------------------------------------------------------------------------
    def find_types(self, text: str) -> list[tuple[str, tuple]]:
        """Innehållstyperna, i alla grupper som geometrin kan ha, som innehåller alla orden i sitt namn, sin grupp eller
        katalogens beskrivning. De som har orden i namnet kommer först."""
        words = text.casefold().split()
        hits = []
        for index, category in enumerate(self.categories):
            for value in self.lookups.get(category.lookup, []):
                found = self._catalog_entry(category, value)
                name = value.casefold()
                everything = f"{name} {category.alias} {found.beskrivning if found is not None else ''}".casefold()
                if all(w in everything for w in words):
                    rank = 0 if name.startswith(words[0]) else 1 if all(w in name for w in words) else 2
                    hits.append((rank, index, len(hits), f"{value}  –  {category.alias}", (category.key, value)))
        return [(label, data) for _, _, _, label, data in sorted(hits)[:MAX_HITS]]

    def _found(self, index: QModelIndex) -> None:
        key, value = index.data(Qt.ItemDataRole.UserRole)
        self.group.setCurrentIndex(self.group.findData(key))
        self.value.setCurrentIndex(self.value.findText(value))
        self.search.clear()
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setFocus()  # Retur en gång till tilldelar

    # -- grupp och värden ---------------------------------------------------------------
    def category(self) -> model.Category:
        return self.categories[self.group.currentIndex()]

    def _has(self, field: str) -> bool:
        """Om lagret som objektet hamnar i har fältet (geometrin avgör: pilspetsar finns bara för linjer)."""
        layer_defs = [d for d in model.CONTENT_LAYERS if d.category == self.category()]
        layer_def = next((d for d in layer_defs if d.name.endswith(f"_{self.suffix}")), layer_defs[0])
        return any(f.name == field for f in layer_def.fields)

    def _default_arrows(self, *_) -> None:
        if self._arrows_touched:
            return
        end, start = styles.default_arrows(self.complement.currentData())
        self.arrow_end.setChecked(end)
        self.arrow_start.setChecked(start)

    def arrow_value(self) -> Optional[str]:
        """Fältets värde: tomt så länge kryssen är temats standard (då följer pilarna temat), annars valet."""
        chosen = (self.arrow_end.isChecked(), self.arrow_start.isChecked())
        if chosen == styles.default_arrows(self.complement.currentData()):
            return None
        return {(True, False): model.ARROW_END, (False, True): model.ARROW_START, (True, True): model.ARROW_BOTH,
                (False, False): model.ARROW_NONE}[chosen]

    def _on_group(self, *_):
        category = self.category()
        self.value.blockSignals(True)
        self.value.clear()
        self.value.addItems(self.lookups.get(category.lookup, []))
        self.value.blockSignals(False)
        self._fill_combo(self.complement, self.lookups.get(category.kompletterande, []) if category.kompletterande
                         else [])
        self._fill_combo(self.sambandsniva, self.lookups.get(model.SAMBANDSNIVA_LOOKUP.name, [])
                         if self._has("sambandsniva_varde") else [])
        # Boverkets tabeller har kolumnen för kompletterande innehållstyp överallt, men bara Mark- och
        # vattenanvändning och Utvecklingsinriktning har en kompletterande lista i ÖP-katalogen.
        self.form.setRowVisible(self.complement, category.kompletterande is not None)
        for widget, field in ((self.sambandsniva, "sambandsniva_varde"), (self.precisering, "precisering"),
                              (self.utbyggnadsordning, "utbyggnadsordning"), (self.status, model.STATUS_FIELD),
                              (self.riksintresse, "objektidentitet_ri"), (self.arrows, model.ARROW_FIELD)):
            self.form.setRowVisible(widget, self._has(field))
        self._default_arrows()
        self._on_value()

    def _fill_combo(self, combo: QComboBox, values: list[str]) -> None:
        combo.clear()
        combo.addItem(NONE, None)
        for value in values:
            combo.addItem(value, value)

    def _catalog_entry(self, category: model.Category, value: str):
        lookup = next(l for l in model.LOOKUPS if l.name == category.lookup)
        return self.catalog.find(lookup.category, value, lookup.group, lookup.itself)

    def _on_value(self, *_):
        found = self._catalog_entry(self.category(), self.value.currentText())
        self.description.setText(found.beskrivning if found is not None else "")
        self.form.setRowVisible(self.description, bool(self.description.text()))

    def _fill(self, current: dict) -> None:
        index = self.value.findText(str(current.get("innehallstyp_varde") or ""))
        if index >= 0:
            self.value.setCurrentIndex(index)
        for combo, field in ((self.complement, "kompletterandeInnehallstyp"), (self.sambandsniva, "sambandsniva_varde")):
            index = combo.findData(current.get(field))
            if index >= 0:
                combo.setCurrentIndex(index)
        self.namn.setText(str(current.get("namn") or ""))
        self.precisering.setPlainText(str(current.get("precisering") or ""))
        self.utbyggnadsordning.setCurrentText(str(current.get("utbyggnadsordning") or ""))
        self.status.setCurrentText(str(current.get(model.STATUS_FIELD) or ""))
        self.riksintresse.setText(str(current.get("objektidentitet_ri") or ""))
        chosen = {model.ARROW_END: (True, False), model.ARROW_START: (False, True), model.ARROW_BOTH: (True, True),
                  model.ARROW_NONE: (False, False)}.get(current.get(model.ARROW_FIELD))
        if chosen is not None:
            self.arrow_end.setChecked(chosen[0])
            self.arrow_start.setChecked(chosen[1])
            self._arrows_touched = True
        else:
            self._default_arrows()

    # -- resultat -----------------------------------------------------------------------
    def assignment(self) -> Assignment:
        values: dict[str, object] = {"innehallstyp_varde": self.value.currentText() or None,
                                     "namn": self.namn.text().strip() or None}
        if self.category().kompletterande is not None:
            values["kompletterandeInnehallstyp"] = self.complement.currentData()
        if self._has("sambandsniva_varde"):
            values["sambandsniva_varde"] = self.sambandsniva.currentData()
        if self._has("precisering"):
            values["precisering"] = self.precisering.toPlainText().strip() or None
        if self._has("utbyggnadsordning"):
            values["utbyggnadsordning"] = self.utbyggnadsordning.currentText().strip() or None
        if self._has(model.STATUS_FIELD):
            values[model.STATUS_FIELD] = model.normalized_status(self.status.currentText())
        if self._has("objektidentitet_ri"):
            values["objektidentitet_ri"] = self.riksintresse.text().strip() or None
        if self._has(model.ARROW_FIELD):
            values[model.ARROW_FIELD] = self.arrow_value()
        return Assignment(self.category(), values)

    def includes_others(self) -> bool:
        return self.chk_all.isChecked() and not self.chk_all.isHidden()

    def assignment_for_others(self) -> Assignment:
        """Tilldelningen till de andra markerade objekten: de behåller sitt eget namn, sin precisering och sitt
        riksintresse-id om man inte skrivit något nytt."""
        chosen = self.assignment()
        values = {name: value for name, value in chosen.values.items()
                  if name not in OWN_FIELDS or value != self._own.get(name)}
        return Assignment(chosen.category, values)
