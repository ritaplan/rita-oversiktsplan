"""Pluginets verktyg i QGIS kortkommandodialog (Inställningar → Kortkommandon), så att användaren kan ge dem genvägar. Inga
genvägar är förvalda, så inget krockar med QGIS egna eller andra tilläggs genvägar. Samma sätt som i Rita Detaljplan
(``gui/plan_toolbar.py`` där)."""
from __future__ import annotations

from typing import Iterable

from qgis.gui import QgsGui
from qgis.PyQt import sip
from qgis.PyQt.QtGui import QAction
from qgis.PyQt.QtWidgets import QWidget


class Shortcuts:
    """Varje funktion får en osynlig ombudsåtgärd med ett unikt namn som utlöser den riktiga knappen. Dialogen visar bara
    ``QAction`` (inte ``QShortcut``), och registrerades de riktiga knapparna skulle QGIS skriva över deras tips och spara
    genvägen på knappens text. Ett tryck gör samma sak som ett klick."""

    def __init__(self, prefix: str):
        self._prefix = prefix
        self._manager = self._parent = None
        self.proxies: list[QAction] = []

    def register(self, named: Iterable[tuple[str, QAction]], parent: QWidget, manager=None) -> list[QAction]:
        self.unregister()
        self._manager, self._parent = manager or QgsGui.shortcutsManager(), parent
        for name, action in named:
            proxy = QAction(action.icon(), self._prefix + name, parent)  # samma ikon som knappen visas i dialogen
            proxy.triggered.connect(lambda _checked=False, target=action: target.trigger())
            parent.addAction(proxy)  # en åtgärd behöver sitta i ett fönster för att dess genväg ska fungera
            if self._manager.registerAction(proxy, ""):
                self.proxies.append(proxy)
            else:
                parent.removeAction(proxy)
                sip.delete(proxy)
        return list(self.proxies)

    def unregister(self) -> None:
        """Tar bort genvägarna (och därmed deras plats i kortkommandodialogen)."""
        for proxy in self.proxies:
            try:
                self._manager.unregisterAction(proxy)
                self._parent.removeAction(proxy)
                sip.delete(proxy)  # direkt (inte deleteLater): hanteraren ska inte hinna se både gamla och nya
            except (RuntimeError, AttributeError):  # redan borttagen
                pass
        self.proxies.clear()
