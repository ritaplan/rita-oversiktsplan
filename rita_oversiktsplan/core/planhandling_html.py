"""Webbversion av planhandlingen: Word-dokumentet (.docx) som en enkel HTML-sida. Ren Python.

Varje avsnitt blir ett ``<section>`` med avsnittets bokmärke som ``id`` (``<section id="op_3f2a…">``), så att en
webbkarta kan länka från ett objekt till dess text med adressen ``planhandling.html#op_3f2a…``: samma bokmärkesnamn
som står i planens tabell ``dokumentavsnitt``. Avsnittstypen står i ``data-avsnittstyp``.

Rubrikerna flyttas ner ett steg: dokumentets titel (formatmallen Rubrik/Title, annars planens titel) blir ``<h1>``,
Rubrik 1 blir ``<h2>``, Rubrik 2 ``<h3>`` och så vidare, eftersom en webbsida bör ha en enda ``<h1>``. Med kommer
stycken, fet och kursiv stil, länkar, punkt- och numrerade listor och tabeller; Words formatering i övrigt (typsnitt,
färger, marginaler) gör det inte. Bilder ersätts med sin alternativtext, utom i :func:`content` med ``media``, där
bilderna följer med som filer (webbkartan). Innehållsförteckningar hoppas över.
"""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

from . import planhandling as ph

W = ph.W
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
HYPERLINK = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
EMU_PER_PIXEL = 9525  # Words mått (EMU) per skärmpixel
# bara vanliga bildformat följer med; andra (EMF/WMF från Office, SVG som kan innehålla skript) blir alternativtext
IMAGE_TYPES = {".png": "png", ".jpg": "jpg", ".jpeg": "jpg", ".gif": "gif", ".webp": "webp"}
# Sidbrytningar (bara i :func:`content` med ``pages``): Word skriver ``w:lastRenderedPageBreak`` där sidorna bröts när
# dokumentet senast sparades i Word, och manuella brytningar som ``w:br w:type="page"``. Markörerna nedan används
# medan texten byggs och blir sedan ``<div class="sidbrytning" data-sida="N">`` (N = sidan som slutar där).
PAGE = "\x00SIDA\x00"  # i ett stycke
BREAK = "\x00BRYT\x00"  # mellan block
HIDDEN = "\x00DOLD\x00"  # där innehållsförteckningen stod (dess sidor visas inte)
_BETWEEN = re.compile(r"(?:\s|</?header>|</section>|<section[^>]*>|\x00DOLD\x00)*")

CSS = """
body { font-family: Georgia, "Cambria", serif; line-height: 1.55; max-width: 46rem; margin: 2rem auto; padding: 0 1rem;
  color: #16201e; background: #ffffff; }
h1, h2, h3, h4, h5, h6 { font-family: "Segoe UI", system-ui, sans-serif; line-height: 1.25; }
nav { font-family: "Segoe UI", system-ui, sans-serif; font-size: .9rem; border: 1px solid #d6dedb; border-radius: 8px;
  padding: .5rem 1rem; }
nav ol { list-style: none; padding-left: 0; } nav li { margin: .15rem 0; }
section:target { background: #dcefe9; outline: .5rem solid #dcefe9; }
table { border-collapse: collapse; margin: 1rem 0; } td, th { border: 1px solid #d6dedb; padding: .3rem .6rem;
  vertical-align: top; text-align: left; }
.bild { color: #5a6b66; font-style: italic; }
@media (prefers-color-scheme: dark) { body { background: #0f1514; color: #e4ebe9; } a { color: #74a8ea; }
  section:target { background: #173a33; outline-color: #173a33; } nav, td, th { border-color: #2f3d3a; } }
"""


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class _Converter:
    def __init__(self, parts: dict[str, bytes], types: dict[str, str], media: Optional[dict[str, bytes]] = None,
                 pages: bool = False):
        """``media``: fylls med bildernas filer (namn → innehåll) och bilderna blir ``<img>``; None = alternativtext.
        ``pages``: Words sidbrytningar följer med."""
        self.types = types
        self.pages = pages
        self.cell_break = False  # en sidbrytning inne i tabellen som byggs
        self.word_pages = 0  # sidantalet som Word sparade (se _word_pages); 0 = okänt
        self.text_width = 0  # textytans bredd i Word (EMU), ur dokumentets sidinställning; 0 = okänd
        self.image_widths: dict[int, int] = {}  # bildens element (id) → spaltens bredd där bilden står (EMU)
        self.parts = parts
        self.media = media
        self.images = self._image_relations(parts.get("word/_rels/document.xml.rels", b""))
        styles = parts.get("word/styles.xml", b"").decode("utf-8")
        self.levels = ph.heading_levels(styles) if styles else {}
        self.title_styles = self._title_styles(styles)
        self.links = self._relations(parts.get("word/_rels/document.xml.rels", b""))
        self.list_kinds = self._numbering(parts.get("word/numbering.xml", b""))

    # -- dokumentets delar ---------------------------------------------------------------------------------------
    @staticmethod
    def _title_styles(styles: str) -> set[str]:
        if not styles:
            return set()
        found = set()
        for node in ET.fromstring(styles).findall(W + "style"):
            name = node.find(W + "name")
            if name is not None and name.get(W + "val", "").strip().lower() in ("title", "rubrik"):
                found.add(node.get(W + "styleId"))
        return found

    @staticmethod
    def _relations(data: bytes) -> dict[str, str]:
        if not data:
            return {}
        root = ET.fromstring(data)
        return {rel.get("Id"): rel.get("Target") for rel in root if rel.get("Type") == HYPERLINK}

    @staticmethod
    def _image_relations(data: bytes) -> dict[str, str]:
        """Relation → bildens del i Word-filen (``word/media/image1.png``)."""
        if not data:
            return {}
        root = ET.fromstring(data)
        found = {}
        for rel in root:
            target = rel.get("Target") or ""
            if rel.get("Type") == IMAGE and rel.get("TargetMode") != "External":
                found[rel.get("Id")] = "word/" + target.lstrip("/").removeprefix("word/")
        return found

    @staticmethod
    def _numbering(data: bytes) -> dict[tuple[str, str], str]:
        """(numId, nivå) → "ul" eller "ol"."""
        if not data:
            return {}
        root = ET.fromstring(data)
        abstract = {}
        for node in root.findall(W + "abstractNum"):
            for lvl in node.findall(W + "lvl"):
                fmt = lvl.find(W + "numFmt")
                kind = "ul" if fmt is None or fmt.get(W + "val") in ("bullet", "none") else "ol"
                abstract[(node.get(W + "abstractNumId"), lvl.get(W + "ilvl"))] = kind
        kinds = {}
        for num in root.findall(W + "num"):
            ref = num.find(W + "abstractNumId")
            if ref is None:
                continue
            for (abstract_id, level), kind in abstract.items():
                if abstract_id == ref.get(W + "val"):
                    kinds[(num.get(W + "numId"), level)] = kind
        return kinds

    # -- text i ett stycke ---------------------------------------------------------------------------------------
    def inline(self, node) -> str:
        out = []
        for child in node:
            name = _local(child.tag)
            if name == "r":
                out.append(self.run(child))
            elif name == "hyperlink":
                target = _safe_link(self.links.get(child.get(R + "id")) or (
                    "#" + child.get(W + "anchor") if child.get(W + "anchor") else None))
                text = self.inline(child)
                out.append(f'<a href="{html.escape(target)}">{text}</a>' if target else text)
            elif name in ("ins", "smartTag", "fldSimple", "customXml", "sdt", "sdtContent"):
                out.append(self.inline(child))
            # w:del (borttagen text), w:pPr, bokmärken och kommentarer ger ingen text
        return "".join(out)

    def run(self, run) -> str:
        props = run.find(W + "rPr")
        bold = props is not None and _on(props.find(W + "b"))
        italic = props is not None and _on(props.find(W + "i"))
        parts = []
        for child in run:
            name = _local(child.tag)
            if name == "t":
                parts.append(html.escape(child.text or ""))
            elif name == "tab":
                parts.append(" ")
            elif name == "br" and child.get(W + "type") == "page":
                parts.append(PAGE if self.pages else "<br>")
            elif name == "br" and child.get(W + "type") == "column":
                continue
            elif name in ("br", "cr"):
                parts.append("<br>")
            elif name == "lastRenderedPageBreak" and self.pages:
                parts.append(PAGE)
            elif name in ("drawing", "pict") or (name == "AlternateContent" and child.find(f".//{WP}docPr") is not None):
                parts.append(self.image(child))
        text = "".join(parts)
        if PAGE in text and (bold or italic):  # brytningen läggs före körningen, så att <strong> hålls helt
            text = PAGE + text.replace(PAGE, "")
        if text.replace(PAGE, "") == "":
            return text
        if text and bold:
            text = f"<strong>{text}</strong>"
        if text and italic:
            text = f"<em>{text}</em>"
        return text

    def image(self, node) -> str:
        doc_pr = node.find(f".//{WP}docPr")
        alt = (doc_pr.get("descr") or doc_pr.get("title") or "").strip() if doc_pr is not None else ""
        blip = node.find(f".//{A}blip")
        part = self.images.get(blip.get(R + "embed")) if blip is not None else None
        kind = IMAGE_TYPES.get(Path(part).suffix.lower()) if part else None
        if self.media is None or kind is None or part not in self.parts:
            return f'<span class="bild">[Bild{": " + html.escape(alt) if alt else ""}]</span>'
        name = f"bild{len(self.media) + 1}.{kind}"
        for known, data in self.media.items():  # samma bild flera gånger: en fil
            if data is self.parts[part]:
                name = known
        self.media[name] = self.parts[part]
        extent = node.find(f".//{WP}extent")
        size = ""
        if extent is not None and (extent.get("cx") or "").isdigit():
            cx = int(extent.get("cx"))
            size = f' width="{round(cx / EMU_PER_PIXEL)}"'
            if (extent.get("cy") or "").isdigit():
                size += f' height="{round(int(extent.get("cy")) / EMU_PER_PIXEL)}"'
            # samma andel av spaltens bredd som i Word (utan spalter: textytans): bilden skalar med sidan, och en bild
            # som fyller sin spalt fyller texten på webben, där texten står i en spalt
            width = self.image_widths.get(id(node), self.text_width)
            if width:
                size += f' style="width: {min(100.0, 100 * cx / width):.1f}%"'
        return f'<img src="bilder/{name}" alt="{html.escape(alt)}"{size} loading="lazy">'

    def paragraph(self, node) -> str:
        """Styckets text, med sidbrytningar före och efter stycket när ``pages`` gäller."""
        text = self.inline(node).strip()
        if not self.pages:
            return text
        props = node.find(W + "pPr")
        if props is not None:
            if _on(props.find(W + "pageBreakBefore")):
                text = PAGE + text
            section = props.find(W + "sectPr")
            kind = section.find(W + "type") if section is not None else None
            if section is not None and (kind is None or kind.get(W + "val") != "continuous"):
                text += PAGE
        return text

    # -- stycken, listor och tabeller ----------------------------------------------------------------------------
    @staticmethod
    def style(paragraph) -> str:
        style = paragraph.find(f"{W}pPr/{W}pStyle")
        return style.get(W + "val") if style is not None else ""

    def heading_level(self, paragraph) -> Optional[int]:
        level = self.levels.get(self.style(paragraph))
        return level if level and _plain(paragraph) else None

    @staticmethod
    def bookmark(paragraph) -> Optional[str]:
        for start in paragraph.iter(W + "bookmarkStart"):
            name = start.get(W + "name", "")
            if name.startswith(ph.BOOKMARK_PREFIX):
                return name
        return None

    def list_item(self, paragraph) -> Optional[tuple[str, int, str]]:
        """(ul/ol, nivå, listans id) för ett stycke i en punkt- eller numrerad lista."""
        num = paragraph.find(f"{W}pPr/{W}numPr")
        if num is None:
            return None
        num_id = num.find(W + "numId")
        level = num.find(W + "ilvl")
        num_id = num_id.get(W + "val") if num_id is not None else None
        level = level.get(W + "val") if level is not None else "0"
        if not num_id or num_id == "0":
            return None
        return self.list_kinds.get((num_id, level), "ul"), int(level), num_id

    def table(self, table) -> str:
        rows = []
        for tr in table.findall(W + "tr"):
            header = tr.find(f"{W}trPr/{W}tblHeader") is not None
            cells = []
            for tc in tr.findall(W + "tc"):
                tag = "th" if header else "td"
                content = "".join(self.blocks(list(tc), in_cell=True))
                cells.append(f"<{tag}>{content}</{tag}>")
            rows.append("<tr>" + "".join(cells) + "</tr>")
        return "<table>\n" + "\n".join(rows) + "\n</table>"

    def blocks(self, nodes, in_cell: bool = False) -> list[str]:
        """Stycken, listor och tabeller (inte rubriker; de sköts av ``convert``)."""
        out: list[str] = []
        lists: list[tuple[str, int, str]] = []  # öppna listor: (ul/ol, nivå, listans id)

        def close(to_level: int = -1) -> None:
            """Stänger listorna djupare än ``to_level`` (alla med -1)."""
            while lists and lists[-1][1] > to_level:
                out.append(f"</li></{lists.pop()[0]}>")

        for node in nodes:
            name = _local(node.tag)
            if name == "p":
                text = self.paragraph(node)
                item = self.list_item(node)
                if in_cell and PAGE in text:  # inne i en tabell: sidan bryts efter tabellen
                    self.cell_break = True
                    text = text.replace(PAGE, "").strip()
                if item is None:
                    close()
                    if PAGE in text:  # stycket delas där sidan bröts
                        pieces = [piece.strip() for piece in text.split(PAGE)]
                        out.append(BREAK.join(f"<p{self.align(node)}>{piece}</p>" if piece else "" for piece in pieces))
                    elif text:
                        out.append(text if in_cell and len(nodes) == 1 else f"<p{self.align(node)}>{text}</p>")
                    continue
                if PAGE in text:  # en punkt i en lista: sidan bryts före punkten och listan börjar om
                    text = text.replace(PAGE, "").strip()
                    close()
                    out.append(BREAK)
                kind, level, num_id = item
                if lists and level < lists[-1][1]:
                    close(level)
                if lists and level == lists[-1][1] and (kind, num_id) != lists[-1][::2]:
                    close(level - 1)  # en annan lista på samma nivå
                if not lists or level > lists[-1][1]:
                    out.append(f"<{kind}><li>{text}")  # ny lista, eller en underlista i punkten ovanför
                    lists.append((kind, level, num_id))
                else:
                    out.append(f"</li><li>{text}")
            elif name == "tbl":
                close()
                self.cell_break = False
                out.append(self.table(node))
                if self.cell_break:
                    out.append(BREAK)
            elif name == "sdt":
                close()
                if not _is_toc(node):
                    content = node.find(W + "sdtContent")
                    if content is not None:
                        out += self.blocks(list(content), in_cell)
        close()
        return out

    # -- hela dokumentet -----------------------------------------------------------------------------------------
    @staticmethod
    def align(paragraph) -> str:
        """Centrerat eller högerställt stycke (Words styckejustering) som klass."""
        jc = paragraph.find(f"{W}pPr/{W}jc")
        value = jc.get(W + "val") if jc is not None else ""
        return {"center": ' class="centrerad"', "right": ' class="hoger"', "end": ' class="hoger"'}.get(value, "")

    @staticmethod
    def _section_width(section, columns: bool = True) -> int:
        """Bredden i EMU som text och bilder har i ett avsnitt: sidans bredd minus marginalerna, och med ``columns``
        en spalts bredd när avsnittet har spalter (olika breda spalter: den bredaste)."""
        size = section.find(W + "pgSz") if section is not None else None
        margins = section.find(W + "pgMar") if section is not None else None
        try:
            twips = int(size.get(W + "w")) - int(margins.get(W + "left", "0")) - int(margins.get(W + "right", "0"))
        except (AttributeError, TypeError, ValueError):
            return 0
        cols = section.find(W + "cols") if columns else None
        if cols is not None:
            widths = [int(c.get(W + "w")) for c in cols.findall(W + "col") if (c.get(W + "w") or "").isdigit()]
            count = int(cols.get(W + "num")) if (cols.get(W + "num") or "").isdigit() else 1
            space = int(cols.get(W + "space")) if (cols.get(W + "space") or "").isdigit() else 720  # Words standard
            if cols.get(W + "equalWidth") in ("0", "false") and widths:
                twips = max(widths)
            elif count > 1:
                twips = (twips - space * (count - 1)) // count
        return max(0, twips) * 635  # 1 twip = 635 EMU

    def _page_width(self, body) -> int:
        """Textytans bredd i EMU: sidans bredd minus marginalerna (sista avsnittets sidinställning)."""
        return self._section_width(body.find(W + "sectPr"), columns=False)

    def _column_widths(self, body) -> dict[int, int]:
        """Spaltbredden för varje bild i dokumentet. Ett avsnitt slutar med stycket som har avsnittets sidinställning
        (``w:pPr/w:sectPr``); det sista avsnittets står sist i dokumentet."""
        found: dict[int, int] = {}
        waiting: list = []

        def assign(section) -> None:
            width = self._section_width(section)
            if width:
                for node in waiting:
                    for element in node.iter():
                        if _local(element.tag) in ("drawing", "pict", "AlternateContent"):
                            found[id(element)] = width
            waiting.clear()

        for node in body:
            if _local(node.tag) == "sectPr":
                assign(node)
                continue
            waiting.append(node)
            section = node.find(f"{W}pPr/{W}sectPr") if _local(node.tag) == "p" else None
            if section is not None:
                assign(section)
        return found

    def convert(self, body, fallback_title: str) -> tuple[str, str, list[tuple[Optional[str], str, int]]]:
        """(titel, innehåll, [(bokmärke eller None, rubrik, nivå)])."""
        self.text_width = self._page_width(body)
        self.image_widths = self._column_widths(body)
        title = None
        parts: list[str] = []
        toc: list[tuple[Optional[str], str, int]] = []
        pending: list = []  # stycken m.m. som väntar på att skrivas
        open_section = False

        def flush() -> None:
            if pending:
                parts.extend(self.blocks(pending))
                pending.clear()

        nodes: list = []
        for node in body:  # innehåll i innehållskontroller (utom innehållsförteckningar) räknas som brödtext
            if _local(node.tag) == "sdt" and not _is_toc(node):
                content = node.find(W + "sdtContent")
                nodes += list(content) if content is not None else []
            elif _local(node.tag) == "sdt":
                nodes.append(HIDDEN)  # innehållsförteckningen visas inte, men dess sidor räknas
            elif _local(node.tag) != "sectPr":
                nodes.append(node)
        for node in nodes:
            if node is HIDDEN:
                flush()
                if self.pages:
                    parts.append(HIDDEN)
                continue
            if _local(node.tag) == "p":
                if title is None and not toc and not open_section and self.style(node) in self.title_styles \
                        and _plain(node):
                    flush()
                    title = _plain(node)
                    if PAGE in self.paragraph(node):
                        parts.append(BREAK)
                    continue
                level = self.heading_level(node)
                if level:
                    flush()
                    heading = self.paragraph(node)
                    if PAGE in heading:  # sidan bryts före rubriken (även om Word lagt brytningen efter den)
                        parts.append(BREAK)
                    if open_section:
                        parts.append("</section>")
                    elif parts:  # det som står före första rubriken
                        parts[:] = ["<header>", *parts, "</header>"]
                    bookmark = self.bookmark(node)
                    attributes = ""
                    if bookmark:
                        attributes = f' id="{html.escape(bookmark)}"'
                        if self.types.get(bookmark):
                            attributes += f' data-avsnittstyp="{html.escape(self.types[bookmark])}"'
                    toc.append((bookmark, _plain(node), level))
                    tag = f"h{min(level + 1, 6)}"
                    parts.append(f"<section{attributes}>\n<{tag}>{heading.replace(PAGE, '').strip()}</{tag}>")
                    open_section = True
                    continue
            pending.append(node)
        flush()
        if open_section:
            parts.append("</section>")
        return title or fallback_title, _number_pages("\n".join(parts), self.word_pages), toc


def _number_pages(text: str, word_pages: int = 0) -> str:
    """Markörerna blir numrerade sidbrytningar. Flera brytningar i rad (Words egen och en manuell på samma ställe)
    blir en, och en brytning först eller sist i dokumentet tas bort. Finns det sidor får också den sista sidan ett
    slut (``sidslut``).

    Innehållsförteckningens sidor visas inte, och Word skriver inte var de bryts. Är ``word_pages`` (sidantalet som
    Word sparade) större än antalet sidor som visas, hoppar numreringen efter förteckningen fram lika många steg, så
    att sidnumren blir desamma som i Word. Varje brytning har numret på sidan ovanför (``data-sida``) och på sidan
    nedanför (``data-nasta``)."""
    if BREAK not in text:
        return text.replace(HIDDEN, "")
    # en brytning sist i ett avsnitt hamnar mellan avsnitten, så att avsnittet slutar på sin sida
    text = re.sub(re.escape(BREAK) + r"(\s*)(</section>|</header>)", lambda m: m.group(1) + m.group(2) + BREAK, text)
    pattern = re.compile(re.escape(BREAK) + "(" + _BETWEEN.pattern + ")" + re.escape(BREAK))
    while True:
        merged = pattern.sub(lambda m: m.group(1) + BREAK, text)
        if merged == text:
            break
        text = merged
    start = _BETWEEN.match(text).end()
    if text.startswith(BREAK, start):
        text = text[:start] + text[start + len(BREAK):]
    end = re.search("(" + re.escape(BREAK) + ")" + _BETWEEN.pattern + r"\Z", text)
    if end:
        text = text[:end.start(1)] + text[end.end(1):]
    pieces = text.split(BREAK)
    if len(pieces) == 1:
        return text.replace(HIDDEN, "")
    hidden = max(0, word_pages - len(pieces)) if HIDDEN in text else 0
    out = []
    page = label = 1
    for index, piece in enumerate(pieces):
        if index:
            out.append(f'<div class="sidbrytning" data-sida="{label}" data-nasta="{page}" aria-hidden="true"></div>')
        label = page
        page += 1
        if hidden and HIDDEN in piece:
            page += hidden
            hidden = 0
        out.append(piece.replace(HIDDEN, ""))
    out.append(f'\n<div class="sidslut" data-sida="{label}" aria-hidden="true"></div>')
    return "".join(out)


SAFE_SCHEMES = ("http://", "https://", "mailto:", "#")


def _safe_link(target: Optional[str]) -> Optional[str]:
    """Bara vanliga webbadresser, e-post och ankare blir länkar på webbsidan. En länk som ``javascript:`` eller en
    lokal fil i Word-dokumentet blir vanlig text, så att den publicerade sidan inte kan köra kod eller peka in på
    någons dator."""
    if not target:
        return None
    return target if target.strip().lower().startswith(SAFE_SCHEMES) else None


def _on(node) -> bool:
    return node is not None and node.get(W + "val", "true") not in ("0", "false", "off")


def _plain(paragraph) -> str:
    return " ".join("".join(t.text or "" for t in paragraph.iter(W + "t")).split())


def _is_toc(sdt) -> bool:
    gallery = sdt.find(f"{W}sdtPr/{W}docPartObj/{W}docPartGallery")
    return gallery is not None and "Contents" in (gallery.get(W + "val") or "")


def content(docx: str | Path, types: Optional[dict[str, str]] = None, title: str = "",
            media: Optional[dict[str, bytes]] = None,
            pages: bool = False) -> tuple[str, str, list[tuple[Optional[str], str, int]]]:
    """Planhandlingens titel, innehåll (HTML utan sidram) och rubriker ``[(bokmärke eller None, rubrik, nivå)]``.
    Med ``media`` följer bilderna med: de fylls i som filer (namn → innehåll) och ska sparas i mappen ``bilder``.
    Med ``pages`` blir Words sidbrytningar ``<div class="sidbrytning" data-sida="N">``: där sidorna bröts när
    dokumentet senast sparades i Word, och manuella brytningar. Ett dokument som aldrig sparats i Word (till exempel
    bara i LibreOffice) har bara de manuella."""
    docx = Path(docx)
    parts = ph._read_zip(docx)
    if "word/document.xml" not in parts:
        raise ph.DocxError("Filen är inget Word-dokument (word/document.xml saknas).")
    root = ET.fromstring(parts["word/document.xml"])
    body = root.find(W + "body")
    if body is None:
        raise ph.DocxError("Dokumentet saknar brödtext (w:body).")
    converter = _Converter(parts, types or {}, media, pages)
    converter.word_pages = _word_pages(parts) if pages else 0
    return converter.convert(body, title or docx.stem)


def _word_pages(parts: dict[str, bytes]) -> int:
    """Sidantalet som Word sparade (docProps/app.xml), om dokumentet senast sparades i Word (har Words egna
    sidbrytningar); annars 0. Andra program skriver också ett sidantal, men utan brytningarna stämmer det inte med
    sidorna som visas."""
    if b"lastRenderedPageBreak" not in parts.get("word/document.xml", b""):
        return 0
    match = re.search(rb"<(?:\w+:)?Pages>(\d+)</(?:\w+:)?Pages>", parts.get("docProps/app.xml", b""))
    return int(match.group(1)) if match else 0


def to_html(docx: str | Path, types: Optional[dict[str, str]] = None, title: str = "") -> str:
    """HTML-sidan för en planhandling (med bokmärken). ``types``: bokmärke → avsnittstyp."""
    docx = Path(docx)
    page_title, body, toc = content(docx, types, title)
    nav = ""
    if toc:
        items = "\n".join(  # rubriker utan bokmärke står med, men utan länk
            f'<li style="margin-left:{(level - 1) * 1.2}rem">'
            + (f'<a href="#{html.escape(ident)}">{html.escape(text)}</a>' if ident else html.escape(text)) + "</li>"
            for ident, text, level in toc)
        nav = f'<nav aria-label="Innehåll">\n<ol>\n{items}\n</ol>\n</nav>\n'
    return (f'<!doctype html>\n<html lang="sv">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{html.escape(page_title)}</title>\n"
            f'<meta name="generator" content="Rita Översiktsplan">\n<style>{CSS}</style>\n</head>\n<body>\n'
            f"<h1>{html.escape(page_title)}</h1>\n{nav}<main>\n{body}\n</main>\n</body>\n</html>\n")


def write(docx: str | Path, destination: str | Path, types: Optional[dict[str, str]] = None, title: str = "") -> Path:
    destination = Path(destination)
    destination.write_text(to_html(docx, types, title), encoding="utf-8")
    return destination


def html_name(docx: str | Path) -> Path:
    """Webbversionens namn: samma som Word-filen, med .html."""
    return Path(docx).with_suffix(".html")


# -- typsnitt -------------------------------------------------------------------------------------------------------
DEFAULT_THEME_FONTS = {"major": "Aptos Display", "minor": "Aptos"}
_FONT_NAME = re.compile(r"[^\w \-]")  # namnet hamnar i CSS: bara bokstäver, siffror, mellanslag och bindestreck


def _theme_fonts(parts: dict[str, bytes]) -> dict[str, str]:
    """Temats typsnitt: ``{"major": rubriker, "minor": brödtext}`` (``word/theme/theme1.xml``)."""
    data = parts.get("word/theme/theme1.xml")
    if not data:  # dokumentet har inget eget tema: Words standardtema (Office 2023 och senare)
        return dict(DEFAULT_THEME_FONTS)
    root = ET.fromstring(data)
    found = {}
    for kind in ("major", "minor"):
        latin = root.find(f".//{A}{kind}Font/{A}latin")
        if latin is not None and latin.get("typeface"):
            found[kind] = latin.get("typeface")
    return found


def fonts(docx: str | Path) -> dict[str, str]:
    """Dokumentets typsnitt som Word använder dem: ``{"text": brödtexten, "rubrik": Rubrik 1, "titel": titeln}``.

    Läses ur formatmallarna (Normal, Rubrik 1 och Rubrik/Title, med det de bygger på) och dokumentets standard; ett
    typsnitt från temat (*+Brödtext*, *+Rubriker*) slås upp i dokumentets tema. Saknas något utelämnas det. Typsnittet
    följer inte med som fil: webbläsaren använder det om det finns på datorn."""
    parts = ph._read_zip(Path(docx))
    data = parts.get("word/styles.xml")
    if not data:
        return {}
    root = ET.fromstring(data)
    theme = _theme_fonts(parts)

    def name_of(fonts_node) -> Optional[str]:
        if fonts_node is None:
            return None
        name = fonts_node.get(W + "ascii") or fonts_node.get(W + "hAnsi")
        if not name:
            ref = fonts_node.get(W + "asciiTheme") or fonts_node.get(W + "hAnsiTheme") or ""
            name = theme.get("major" if ref.startswith("major") else "minor") if ref else None
        name = _FONT_NAME.sub("", name or "").strip()
        return name or None

    defaults = name_of(root.find(f"{W}docDefaults/{W}rPrDefault/{W}rPr/{W}rFonts"))
    styles = {node.get(W + "styleId"): node for node in root.findall(W + "style")}

    def style_font(style_id: Optional[str], seen: frozenset = frozenset()) -> Optional[str]:
        node = styles.get(style_id) if style_id else None
        if node is None or style_id in seen:
            return defaults
        own = name_of(node.find(f"{W}rPr/{W}rFonts"))
        if own:
            return own
        based = node.find(W + "basedOn")
        return style_font(based.get(W + "val") if based is not None else None, seen | {style_id})

    normal = next((key for key, node in styles.items()
                   if node.get(W + "type") == "paragraph" and node.get(W + "default") == "1"), None)
    levels = ph.heading_levels(data.decode("utf-8"))
    heading = next((key for key, level in levels.items() if level == 1), None)
    title = next(iter(_Converter._title_styles(data.decode("utf-8"))), None)
    found = {"text": style_font(normal), "rubrik": style_font(heading) if heading else None,
             "titel": style_font(title) if title else None}
    return {key: value for key, value in found.items() if value}


# Gränser för det som tas över från Word, så att texten går att läsa på en skärm även om dokumentet har något extremt.
_LINE_HEIGHT = (1.25, 2.4)  # radhöjd (CSS line-height)
_SPACE_AFTER = (0.0, 2.0)  # avstånd efter stycke, i em
_HEADING_SIZE = (0.8, 3.5)  # rubrikens storlek i förhållande till brödtexten
# Words "enkelt radavstånd" är typsnittets egen radhöjd, för de flesta typsnitt ungefär 1,2 gånger teckenstorleken.
_SINGLE_LINE = 1.2


def _clamp(value: float, limits: tuple[float, float]) -> float:
    return round(min(max(value, limits[0]), limits[1]), 3)


def formatting(docx: str | Path) -> dict:
    """Dokumentets formatering som förhållanden, inte exakta mått, så att texten skalar på webben.

    ``{"radavstand": radhöjd, "styckeavstand": em efter stycke, "rubriker": {"1": {"storlek": em, "farg": "#rrggbb"}},
    "titel": {...}}``. Storlekarna är i förhållande till brödtexten (formatmallen Normal), avståndet efter ett stycke
    likaså. Läses ur formatmallarna med det de bygger på och dokumentets standard. Saknas något utelämnas det, och
    webbkartan använder sitt eget värde. Teckenavstånd och indrag tas inte med."""
    parts = ph._read_zip(Path(docx))
    data = parts.get("word/styles.xml")
    if not data:
        return {}
    root = ET.fromstring(data)
    styles = {node.get(W + "styleId"): node for node in root.findall(W + "style")}
    defaults = {"rPr": root.find(f"{W}docDefaults/{W}rPrDefault/{W}rPr"),
                "pPr": root.find(f"{W}docDefaults/{W}pPrDefault/{W}pPr")}

    def value(style_id: Optional[str], kind: str, element: str, attribute: str = "val") -> Optional[str]:
        """Egenskapen i formatmallen, annars i den mall den bygger på, annars dokumentets standard."""
        seen = set()
        while style_id and style_id in styles and style_id not in seen:
            seen.add(style_id)
            node = styles[style_id].find(f"{W}{kind}/{W}{element}")
            if node is not None and node.get(W + attribute) is not None:
                return node.get(W + attribute)
            based = styles[style_id].find(W + "basedOn")
            style_id = based.get(W + "val") if based is not None else None
        node = defaults[kind].find(W + element) if defaults[kind] is not None else None
        return node.get(W + attribute) if node is not None else None

    def number(text: Optional[str]) -> Optional[float]:
        try:
            return float(text) if text is not None else None
        except ValueError:
            return None

    def size(style_id) -> float:  # punkter; Words standard är 10 pt när inget anges
        half_points = number(value(style_id, "rPr", "sz"))
        return half_points / 2 if half_points else 10.0

    def color(style_id) -> Optional[str]:
        found = value(style_id, "rPr", "color")
        return f"#{found.lower()}" if found and re.fullmatch(r"[0-9A-Fa-f]{6}", found) else None

    normal = next((key for key, node in styles.items()
                   if node.get(W + "type") == "paragraph" and node.get(W + "default") == "1"), None)
    text_size = size(normal)
    result: dict = {}
    line = number(value(normal, "pPr", "spacing", "line"))
    if line:
        rule = value(normal, "pPr", "spacing", "lineRule") or "auto"
        # auto: 240 = enkelt; exact och atLeast: twips (1/20 punkt)
        height = line / 240 * _SINGLE_LINE if rule == "auto" else line / 20 / text_size
        result["radavstand"] = _clamp(height, _LINE_HEIGHT)
    after = number(value(normal, "pPr", "spacing", "after"))
    if after is not None:
        result["styckeavstand"] = _clamp(after / 20 / text_size, _SPACE_AFTER)

    def heading(style_id) -> dict:
        found = {"storlek": _clamp(size(style_id) / text_size, _HEADING_SIZE)}
        if color(style_id):
            found["farg"] = color(style_id)
        return found

    levels = ph.heading_levels(data.decode("utf-8"))
    headings = {}
    for style_id, level in sorted(levels.items(), key=lambda item: item[1]):
        if level <= 5 and str(level) not in headings:
            headings[str(level)] = heading(style_id)
    if headings:
        result["rubriker"] = headings
    title = next(iter(_Converter._title_styles(data.decode("utf-8"))), None)
    if title:
        result["titel"] = heading(title)
    return result
