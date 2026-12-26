"""Panelen "Kontrollera planen": det som kontrollen mot Lantmäteriets format för översiktsplan hittar, samma kontroll som i
Leverans och export. Den ligger i nederkant av QGIS och kan vara öppen medan man rättar (se ``CheckPanel``)."""
from __future__ import annotations

from ..core.export_lm import FEL, VARNING, Problem
from .check_panel import CheckPanel

MARKS = {FEL: "✘", VARNING: "▲"}
COLORS = {FEL: "error", VARNING: "warning"}


class ProblemPanel(CheckPanel):
    FILTERS = ((FEL, "Fel"), (VARNING, "Varningar"))

    def __init__(self, run, show, parent=None):
        super().__init__(run, show, parent)
        self.filters[FEL].setToolTip("Fel stoppar en leverans till NGP.")
        self.filters[VARNING].setToolTip("Varningar bör ses över, men stoppar inte.")
        self.reload()

    def summary_text(self) -> str:
        errors = sum(1 for p in self.issues if p.level == FEL)
        warnings = len(self.issues) - errors
        if not self.issues:
            return "Kontrollen hittade inget att anmärka på."
        return f"{errors} fel, {warnings} {'varning' if warnings == 1 else 'varningar'}"

    def severity(self, issue: Problem) -> str:
        return issue.level

    def text(self, issue: Problem) -> str:
        return f"{MARKS[issue.level]}  {issue.text}"

    def colour(self, issue: Problem) -> str:
        return COLORS[issue.level]

    def locatable(self, issue: Problem) -> bool:
        return bool(issue.layer) and issue.fid is not None
