"""Texten i exemplet på planhandling (``skapa_exempel_planhandling.py``): en påhittad översiktsplan för Exempelstads
kommun. ``CONTENT`` är en lista av (nivå, rubrik, delar) i dokumentets ordning; en del är ett stycke (str), en
punktlista, en numrerad lista, en tabell, en bild eller delar i spalter. Texten är uppdelad i tre filer bara för att de inte ska bli för
långa."""
from .typer import Bullets, Columns, Cover, Image, Numbered, Table
from . import del1_inledning, del2_orter_och_mark, del3_hansyn_och_konsekvenser

COVER = Cover(
    kommun="Exempelstads kommun",
    title="Översiktsplan för Exempelstads kommun 2045",
    subtitle="Staden vid ån – orterna vid sjöarna",
    image=Image("omslag.png", 1.0, "Exempelstad vid Storfjärden en sommarkväll, med skogsåsar i bakgrunden",
                "Försättsbild"),
    stage="Antagandehandling",
    lines=["Antagen av kommunfullmäktige den 12 juni 2028, § 45. Laga kraft den 10 juli 2028.",
           "Diarienummer KS 2027/0042",
           "",
           "Påhittat exempel för att prova Rita Översiktsplan. Kommunen, platserna, personerna och besluten finns "
           "inte på riktigt."],
)

CONTENT = del1_inledning.CONTENT + del2_orter_och_mark.CONTENT + del3_hansyn_och_konsekvenser.CONTENT

__all__ = ["Bullets", "CONTENT", "COVER", "Columns", "Cover", "Image", "Numbered", "Table"]
