"""Skapar ett påhittat exempel på planhandling (Word) att prova Skapa bokmärken i planhandling och webbkartan med.

    python tools/skapa_exempel_planhandling.py           # skriver exempel/Exempel_planhandling_Exempelstad.docx

Planhandlingen ser ut som en riktig översiktsplan: försättsblad, innehållsförteckning, förord och kapitel för allt
innehåll som Boverkets föreskrifter (BFS 2024:2) räknar upp, med längre texter, punktlistor, tabeller, kartor, diagram
och illustrationer, och ett kapitel per ort med kommunens utvecklingsområden. Texten står i ``exempeltext/`` och hör
ihop med exempelplanen (``skapa_exempelplan.py``): platserna i texten finns som objekt med samma namn i planen.

Rubrikerna (Rubrik 1–3) är valda så att Skapa bokmärken i planhandling föreslår rätt avsnittstyp, och varje kapitel
börjar på en ny sida. Bilderna ligger i ``tools/exempelbilder`` (görs med ``skapa_exempelbilder.py``) och har olika
bredd (hela textbredden, två tredjedelar, hälften, en tredjedel), så att man ser hur bilder skalar i webbkartan.

Innehållsförteckningen är ett vanligt Word-fält; i filen som skrivs här står rubrikerna utan sidnummer. Öppna och spara
filen i Word (``tools/spara_i_word.ps1``) så uppdateras förteckningen och Word sparar var sidorna bryts.

Ingen QGIS och inga extra paket behövs: Word-filen skrivs direkt som Office Open XML. Kommunen, platserna och texten
är påhittade.
"""
from __future__ import annotations

import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))

import skapa_planhandling_mall as mall  # noqa: E402
from exempeltext import CONTENT, COVER, Bullets, Image, Numbered, Table  # noqa: E402,F401
from exempeltext.typer import Columns  # noqa: E402

OUT = mall.ROOT / "exempel" / "Exempel_planhandling_Exempelstad.docx"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
IMAGES = Path(__file__).resolve().parent / "exempelbilder"
TEXT_WIDTH_CM = 16.0  # A4 med 2,5 cm marginaler
COLUMN_SPACE_CM = 1.25  # avståndet mellan spalterna (708 twips)
EMU_PER_CM = 360_000
TEXT_WIDTH_TWIPS = 9072
GREEN = "1F3A33"
BULLETS, NUMBERS = 1, 2  # numId i numbering.xml


@dataclass
class _Counter:
    image: int = 0
    sections: int = 0  # avsnitt som slutat (spalter)


def run(text: str, props: str = "") -> str:
    rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def paragraph(text: str, style: str = "", props: str = "", run_props: str = "") -> str:
    ppr = (f'<w:pStyle w:val="{style}"/>' if style else "") + props
    return f'<w:p>{f"<w:pPr>{ppr}</w:pPr>" if ppr else ""}{run(text, run_props) if text else ""}</w:p>'


def runs(text: str) -> str:
    """Körningar för en text där **fet** och *kursiv* text markeras med asterisker."""
    out = []
    for index, piece in enumerate(text.split("**")):
        bold = "<w:b/>" if index % 2 else ""
        for inner, part in enumerate(piece.split("*")):
            if part:
                out.append(run(part, bold + ("<w:i/>" if inner % 2 else "")))
    return "".join(out)


def rich(text: str) -> str:
    """Ett stycke med **fet** och *kursiv* text."""
    return f"<w:p>{runs(text)}</w:p>"


def list_items(items: list[str], num_id: int) -> str:
    return "".join(f'<w:p><w:pPr><w:pStyle w:val="Liststycke"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num_id}"/>'
                   f"</w:numPr></w:pPr>{runs(item)}</w:p>" for item in items)


def table(part: Table) -> str:
    border = f'<w:{{0}} w:val="single" w:sz="4" w:space="0" w:color="C9C9C2"/>'
    borders = "".join(border.format(side) for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    columns = len(part.rows[0])
    grid = "".join(f'<w:gridCol w:w="{TEXT_WIDTH_TWIPS // columns}"/>' for _ in range(columns))
    xml = []
    if part.caption:
        xml.append(paragraph(part.caption, "Bildtext", "<w:keepNext/>"))
    xml.append(f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{borders}</w:tblBorders>'
               f'<w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/></w:tblCellMar>'
               f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>')
    for index, row in enumerate(part.rows):
        header = index == 0
        shade = f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="E6EDE9"/></w:tcPr>' if header else ""
        trpr = "<w:trPr><w:tblHeader/></w:trPr>" if header else ""
        cells = "".join(f'<w:tc>{shade}<w:p><w:pPr><w:pStyle w:val="Tabelltext"/></w:pPr>'
                        f'{run(cell, "<w:b/>" if header else "")}</w:p></w:tc>' for cell in row)
        xml.append(f"<w:tr>{trpr}{cells}</w:tr>")
    xml.append("</w:tbl>")
    if part.source:
        xml.append(paragraph(part.source, "Kalla"))
    else:
        xml.append(paragraph("", props='<w:spacing w:after="0"/>'))
    return "".join(xml)


def png_size(data: bytes) -> tuple[int, int]:
    """Bredd och höjd i pixlar ur PNG-filens huvud."""
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def drawing(picture: Image, number: int, width_cm: float = TEXT_WIDTH_CM) -> str:
    width_px, height_px = png_size((IMAGES / picture.file).read_bytes())
    cx = round(width_cm * picture.share * EMU_PER_CM)
    cy = round(cx * height_px / width_px)
    alt = escape(picture.alt, {'"': "&quot;"})
    return (
        f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{number}" name="Bild {number}" descr="{alt}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
        f'<pic:nvPicPr><pic:cNvPr id="{number}" name="{escape(picture.file)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="rIdBild{number}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing>')


def image(picture: Image, number: int, width_cm: float = TEXT_WIDTH_CM) -> str:
    """Bilden i ett eget centrerat stycke (som Word infogar den), följd av bildtexten. ``width_cm`` är bredden som
    bildens andel gäller (textens eller spaltens)."""
    return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/></w:pPr>'
            f'<w:r>{drawing(picture, number, width_cm)}</w:r></w:p>'
            + paragraph(picture.caption, "Bildtext", '<w:jc w:val="center"/>'))


def pictures() -> list[Image]:
    found = [COVER.image]
    for _, _, parts in CONTENT:
        for part in parts:
            found += [p for p in (part.parts if isinstance(part, Columns) else [part]) if isinstance(p, Image)]
    return found


PAGE = ('<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" '
        'w:header="708" w:footer="567" w:gutter="0"/>')


def section_break(count: int, first: bool = False) -> str:
    """Ett tomt stycke som avslutar ett avsnitt med ``count`` spalter; nästa avsnitt börjar på samma sida. Det första
    avsnittet har sidfoten och försättsbladet utan sidfot (titlePg), de följande ärver sidfoten."""
    footer = '<w:footerReference w:type="default" r:id="rIdSidfot"/>' if first else ""
    title_page = "<w:titlePg/>" if first else ""
    cols = f'<w:cols w:num="{count}" w:space="708"/>' if count > 1 else ""
    return (f'<w:p><w:pPr><w:sectPr>{footer}<w:type w:val="continuous"/>{PAGE}{cols}{title_page}</w:sectPr>'
            '</w:pPr></w:p>')


def headings() -> list[tuple[int, str]]:
    return [(level, heading) for level, heading, _ in CONTENT]


def cover() -> str:
    """Försättsbladet: kommunens namn, titel, bild, skede och beslut. Slutar med en sidbrytning."""
    page = '<w:r><w:br w:type="page"/></w:r>'
    return (paragraph(COVER.kommun.upper(), "Omslagsetikett")
            + paragraph(COVER.title, "Rubrik")
            + paragraph(COVER.subtitle, "Underrubrik")
            + f'<w:p><w:pPr><w:spacing w:before="240" w:after="240"/><w:jc w:val="center"/></w:pPr>'
              f'<w:r>{drawing(COVER.image, 1)}</w:r></w:p>'
            + paragraph(COVER.stage, "Omslagsskede")
            + "".join(paragraph(line, "Omslagstext") for line in COVER.lines)
            + f'<w:p><w:pPr><w:pStyle w:val="Omslagstext"/></w:pPr>{page}</w:p>')


def table_of_contents() -> str:
    """Innehållsförteckningen som ett TOC-fält i en innehållskontroll, som Word gör den. Posterna står utan
    sidnummer tills fältet uppdateras i Word."""
    entries = [(level, heading) for level, heading in headings() if level <= 2]
    rows = []
    for index, (level, heading) in enumerate(entries):
        start = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> '
                 'TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                 if index == 0 else "")
        end = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if index == len(entries) - 1 else ""
        rows.append(f'<w:p><w:pPr><w:pStyle w:val="Innehall{level}"/></w:pPr>{start}{run(heading)}{end}</w:p>')
    return ('<w:sdt><w:sdtPr><w:docPartObj><w:docPartGallery w:val="Table of Contents"/><w:docPartUnique/>'
            '</w:docPartObj></w:sdtPr><w:sdtContent>' + paragraph("Innehåll", "Innehallsrubrik") + "".join(rows)
            + '</w:sdtContent></w:sdt>')


def document_xml() -> str:
    counter = _Counter(image=1)  # bild 1 är omslaget
    body = [cover(), table_of_contents()]
    for level, heading, parts in CONTENT:
        style = f"Rubrik{level}"
        props = "<w:pageBreakBefore/>" if level == 1 else ""  # varje kapitel på en ny sida
        body.append(paragraph(heading, style, props))
        for part in parts:
            if isinstance(part, Columns):
                body.append(section_break(1, first=not counter.sections))  # texten före spalterna
                counter.sections += 1
                column_cm = (TEXT_WIDTH_CM - COLUMN_SPACE_CM * (part.count - 1)) / part.count
                for inner in part.parts:
                    if isinstance(inner, Image):
                        counter.image += 1
                        body.append(image(inner, counter.image, column_cm))
                    else:
                        body.append(rich(inner))
                body.append(section_break(part.count))
                continue
            if isinstance(part, Image):
                counter.image += 1
                body.append(image(part, counter.image))
            elif isinstance(part, Table):
                body.append(table(part))
            elif isinstance(part, Bullets):
                body.append(list_items(part.items, BULLETS))
            elif isinstance(part, Numbered):
                body.append(list_items(part.items, NUMBERS))
            else:
                body.append(rich(part))
    if counter.sections:  # sista avsnittet fortsätter på samma sida som spalterna
        section = f'<w:sectPr><w:type w:val="continuous"/>{PAGE}</w:sectPr>'
    else:
        section = f'<w:sectPr><w:footerReference w:type="default" r:id="rIdSidfot"/>{PAGE}<w:titlePg/></w:sectPr>'
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="{mall.W}" '
            f'xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}"><w:body>'
            + "".join(body) + section + "</w:body></w:document>")


FOOTER = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:ftr xmlns:w="{mall.W}">'
          '<w:p><w:pPr><w:pStyle w:val="Sidfot"/><w:tabs><w:tab w:val="right" w:pos="9072"/></w:tabs></w:pPr>'
          + run(f"{COVER.title}, {COVER.stage.lower()}") + '<w:r><w:tab/></w:r>'
          '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
          '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>2</w:t></w:r>'
          '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')

NUMBERING = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:numbering xmlns:w="{mall.W}">'
             '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0">'
             '<w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="360" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
             '<w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0">'
             '<w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="360" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
             f'<w:num w:numId="{BULLETS}"><w:abstractNumId w:val="0"/></w:num>'
             f'<w:num w:numId="{NUMBERS}"><w:abstractNumId w:val="1"/></w:num></w:numbering>')


def _style(style_id: str, name: str, ppr: str = "", rpr: str = "", based: str = "Normal", custom: bool = True,
           next_style: str = "") -> str:
    attrs = ' w:customStyle="1"' if custom else ""
    nxt = f'<w:next w:val="{next_style}"/>' if next_style else ""
    return (f'<w:style w:type="paragraph"{attrs} w:styleId="{style_id}"><w:name w:val="{name}"/>'
            f'<w:basedOn w:val="{based}"/>{nxt}<w:qFormat/>'
            f'{f"<w:pPr>{ppr}</w:pPr>" if ppr else ""}{f"<w:rPr>{rpr}</w:rPr>" if rpr else ""}</w:style>')


STYLES = mall.STYLES.replace("</w:styles>", "".join((
    _style("Underrubrik", "Subtitle", '<w:spacing w:after="120"/>', f'<w:color w:val="{GREEN}"/><w:sz w:val="32"/>',
           custom=False),
    _style("Omslagsetikett", "Omslagsetikett", '<w:spacing w:before="1200" w:after="120"/>',
           '<w:b/><w:color w:val="6B7672"/><w:spacing w:val="40"/><w:sz w:val="20"/>'),
    _style("Omslagsskede", "Omslagsskede", '<w:spacing w:before="240" w:after="60"/>',
           f'<w:b/><w:color w:val="{GREEN}"/><w:sz w:val="28"/>'),
    _style("Omslagstext", "Omslagstext", '<w:spacing w:after="0"/>', '<w:color w:val="43484D"/><w:sz w:val="20"/>'),
    _style("Innehallsrubrik", "TOC Heading", '<w:spacing w:after="240"/>',
           f'<w:color w:val="{GREEN}"/><w:sz w:val="36"/>', custom=False),
    _style("Innehall1", "toc 1", '<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9062"/></w:tabs>'
           '<w:spacing w:before="120" w:after="40"/>', "<w:b/>", custom=False),
    _style("Innehall2", "toc 2", '<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9062"/></w:tabs>'
           '<w:spacing w:after="20"/><w:ind w:left="220"/>', custom=False),
    _style("Liststycke", "List Paragraph", '<w:spacing w:after="60"/><w:ind w:left="720"/>', custom=False),
    _style("Bildtext", "caption", '<w:spacing w:before="60" w:after="240"/>',
           '<w:i/><w:color w:val="43484D"/><w:sz w:val="19"/>', custom=False),
    _style("Tabelltext", "Tabelltext", '<w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/>',
           '<w:sz w:val="19"/>'),
    _style("Kalla", "Källa", '<w:spacing w:before="40" w:after="240"/>', '<w:color w:val="6B7672"/><w:sz w:val="17"/>'),
    _style("Sidfot", "footer", "", '<w:color w:val="6B7672"/><w:sz w:val="17"/>', custom=False),
)) + "</w:styles>")


def write(destination: Path = OUT) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    content_types = mall.CONTENT_TYPES.replace(
        '<Default Extension="xml"', '<Default Extension="png" ContentType="image/png"/><Default Extension="xml"'
    ).replace("</Types>",
              '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.'
              'wordprocessingml.numbering+xml"/>'
              '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.'
              'wordprocessingml.footer+xml"/></Types>')
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    relations = "".join(f'<Relationship Id="rIdBild{n}" Type="{rel}image" Target="media/bild{n}.png"/>'
                        for n in range(1, len(pictures()) + 1))
    relations += (f'<Relationship Id="rIdNumrering" Type="{rel}numbering" Target="numbering.xml"/>'
                  f'<Relationship Id="rIdSidfot" Type="{rel}footer" Target="footer1.xml"/>')
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", mall.RELS)
        archive.writestr("word/_rels/document.xml.rels",
                         mall.DOCUMENT_RELS.replace("</Relationships>", relations + "</Relationships>"))
        for n, picture in enumerate(pictures(), start=1):
            archive.writestr(f"word/media/bild{n}.png", (IMAGES / picture.file).read_bytes())
        archive.writestr("word/document.xml", document_xml())
        archive.writestr("word/styles.xml", STYLES)
        archive.writestr("word/numbering.xml", NUMBERING)
        archive.writestr("word/footer1.xml", FOOTER)
    return destination


if __name__ == "__main__":
    print(f"Skapade {write()}")
