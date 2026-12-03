#!/usr/bin/env python3
"""Build editable Word documents and PDF strategy handoff artifacts.

Uses Python's standard library for Office Open XML. PDF export can use installed
LibreOffice or pycairo. No network access or package installation is required
in the provided workspace.

    python3 docs/strategies/source/build_documents.py
    python3 docs/strategies/source/build_documents.py --docx-only

The input is UTF-8 JSON: {"documents": [{"filename": "product-strategy",
"title": "Product Strategy", "subtitle": "...", "date": "December 3, 2026",
"author": "...", "revision": "...", "pages": [{"kicker": "01 / FOUNDATION",
"title": "...", "blocks": [...]}]}]}.

Block types: p(text), h2(text), bullets(items), table(headers, rows,
optional widths), and callout(title, text). All content is plain Unicode text.
Pages begin explicitly; content that is too long can flow onto extra pages.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import os
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
XML = "http://www.w3.org/XML/1998/namespace"
ET.register_namespace("w", W)
ET.register_namespace("r", R)
NAVY = "193747"
TEAL = "12635D"
MUTED = "526671"
PALE = "EDF5F3"
LINE = "CCDAD9"
TEXT = "263F4B"
WIDTH = 10368  # Letter width less two 0.65 inch margins, in twips.
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
for prefix, uri in [("wp", WP), ("a", A), ("pic", PIC)]:
    ET.register_namespace(prefix, uri)


def tag(name: str) -> str:
    return f"{{{W}}}{name}"


def el(parent, name: str, attrs: dict | None = None):
    return ET.SubElement(parent, tag(name), {tag(k): str(v) for k, v in (attrs or {}).items()})


def xml_bytes(root):
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def run(parent, text, *, bold=False, color=None, size=None):
    r = el(parent, "r")
    if bold or color or size:
        props = el(r, "rPr")
        if bold:
            el(props, "b")
        if color:
            el(props, "color", {"val": color})
        if size:
            el(props, "sz", {"val": size})
    # Preserve line breaks without placing literal newlines in a text node.
    for i, line in enumerate(str(text).split("\n")):
        if i:
            el(r, "br")
        t = el(r, "t")
        t.set(f"{{{XML}}}space", "preserve")
        t.text = line
    return r


def paragraph(parent, text="", style="Normal", *, before=False, bullet=False,
              bold=False, color=None, size=None, align=None):
    p = el(parent, "p")
    props = el(p, "pPr")
    el(props, "pStyle", {"val": style})
    if before:
        el(props, "pageBreakBefore")
    if bullet:
        num = el(props, "numPr")
        el(num, "ilvl", {"val": 0})
        el(num, "numId", {"val": 1})
    if align:
        el(props, "jc", {"val": align})
    run(p, text, bold=bold, color=color, size=size)
    return p


def table(parent, headers, rows, widths=None):
    columns = len(headers)
    if not columns:
        raise ValueError("A table needs at least one header")
    if any(len(row) != columns for row in rows):
        raise ValueError("All table rows must have the same length as headers")
    if widths is None:
        widths = [1 / columns] * columns
    if len(widths) != columns or any(float(x) <= 0 for x in widths):
        raise ValueError("Table widths must contain one positive weight per column")
    total = sum(float(x) for x in widths)
    col_widths = [round(WIDTH * float(x) / total) for x in widths]
    col_widths[-1] = WIDTH - sum(col_widths[:-1])
    tbl = el(parent, "tbl")
    props = el(tbl, "tblPr")
    el(props, "tblW", {"w": WIDTH, "type": "dxa"})
    el(props, "tblLayout", {"type": "fixed"})
    borders = el(props, "tblBorders")
    for name in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        el(borders, name, {"val": "single", "sz": 4, "color": LINE})
    margins = el(props, "tblCellMar")
    for name, value in [("top", 95), ("left", 120), ("bottom", 95), ("right", 120)]:
        el(margins, name, {"w": value, "type": "dxa"})
    grid = el(tbl, "tblGrid")
    for width in col_widths:
        el(grid, "gridCol", {"w": width})
    for row_index, row in enumerate([headers] + rows):
        tr = el(tbl, "tr")
        tr_props = el(tr, "trPr")
        el(tr_props, "cantSplit")
        if row_index == 0:
            el(tr_props, "tblHeader")
        for index, value in enumerate(row):
            cell = el(tr, "tc")
            cell_props = el(cell, "tcPr")
            el(cell_props, "tcW", {"w": col_widths[index], "type": "dxa"})
            el(cell_props, "vAlign", {"val": "top"})
            if row_index == 0:
                el(cell_props, "shd", {"fill": TEAL, "val": "clear"})
            elif row_index % 2 == 0:
                el(cell_props, "shd", {"fill": "F5F8F8", "val": "clear"})
            paragraph(cell, value, "TableText", bold=row_index == 0,
                      color="FFFFFF" if row_index == 0 else TEXT)
    # Word requires a paragraph after a table before a subsequent section.
    paragraph(parent, "", "TableSpacer")


def callout(parent, title, text):
    tbl = el(parent, "tbl")
    props = el(tbl, "tblPr")
    el(props, "tblW", {"w": WIDTH, "type": "dxa"})
    borders = el(props, "tblBorders")
    el(borders, "left", {"val": "single", "sz": 20, "color": TEAL})
    margins = el(props, "tblCellMar")
    for name, value in [("top", 130), ("left", 170), ("bottom", 130), ("right", 170)]:
        el(margins, name, {"w": value, "type": "dxa"})
    tr = el(tbl, "tr")
    el(el(tr, "trPr"), "cantSplit")
    cell = el(tr, "tc")
    cp = el(cell, "tcPr")
    el(cp, "tcW", {"w": WIDTH, "type": "dxa"})
    el(cp, "shd", {"fill": PALE, "val": "clear"})
    if title:
        paragraph(cell, title, "CalloutTitle")
    paragraph(cell, text, "CalloutText")
    paragraph(parent, "", "TableSpacer")


def images(document, base):
    records = []
    for page in document["pages"]:
        for block in page.get("blocks", []):
            if block.get("type") != "image":
                continue
            path = Path(block["path"])
            if not path.is_absolute():
                path = base / path
            data = path.read_bytes()
            if data[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"Only PNG images are supported: {path}")
            pxw, pxh = struct.unpack(">II", data[16:24])
            width = min(float(block.get("width_inches", 6.9)), WIDTH / 1440)
            height = float(block.get("height_inches", width * pxh / pxw))
            record = {"index": len(records) + 1, "path": path, "data": data,
                      "width": width, "height": height}
            block["_image"] = record
            records.append(record)
    return records


def image_block(parent, block):
    record = block["_image"]
    index = record["index"]
    cx, cy = round(record["width"] * 914400), round(record["height"] * 914400)
    p = paragraph(parent, "", "Normal", align="center")
    drawing = el(el(p, "r"), "drawing")
    inline = ET.SubElement(drawing, f"{{{WP}}}inline", {"distT": "0", "distB": "0", "distL": "0", "distR": "0"})
    ET.SubElement(inline, f"{{{WP}}}extent", {"cx": str(cx), "cy": str(cy)})
    ET.SubElement(inline, f"{{{WP}}}docPr", {"id": str(index), "name": f"Figure {index}",
        "descr": block.get("caption", "Strategy diagram")})
    graphic = ET.SubElement(inline, f"{{{A}}}graphic")
    graphic_data = ET.SubElement(graphic, f"{{{A}}}graphicData", {"uri": PIC})
    pic = ET.SubElement(graphic_data, f"{{{PIC}}}pic")
    nonvisual = ET.SubElement(pic, f"{{{PIC}}}nvPicPr")
    ET.SubElement(nonvisual, f"{{{PIC}}}cNvPr", {"id": str(index), "name": record["path"].name})
    ET.SubElement(nonvisual, f"{{{PIC}}}cNvPicPr")
    fill = ET.SubElement(pic, f"{{{PIC}}}blipFill")
    ET.SubElement(fill, f"{{{A}}}blip", {f"{{{R}}}embed": f"rIdImage{index}"})
    stretch = ET.SubElement(fill, f"{{{A}}}stretch")
    ET.SubElement(stretch, f"{{{A}}}fillRect")
    shape = ET.SubElement(pic, f"{{{PIC}}}spPr")
    transform = ET.SubElement(shape, f"{{{A}}}xfrm")
    ET.SubElement(transform, f"{{{A}}}off", {"x": "0", "y": "0"})
    ET.SubElement(transform, f"{{{A}}}ext", {"cx": str(cx), "cy": str(cy)})
    geometry = ET.SubElement(shape, f"{{{A}}}prstGeom", {"prst": "rect"})
    ET.SubElement(geometry, f"{{{A}}}avLst")
    if block.get("caption"):
        paragraph(parent, block["caption"], "Caption")


def styles():
    root = ET.Element(tag("styles"))
    defaults = el(root, "docDefaults")
    rpr = el(el(defaults, "rPrDefault"), "rPr")
    el(rpr, "rFonts", {"ascii": "DejaVu Sans", "hAnsi": "DejaVu Sans", "cs": "DejaVu Sans"})
    el(rpr, "sz", {"val": 21})
    el(rpr, "color", {"val": TEXT})
    el(rpr, "lang", {"val": "en-US"})
    ppr = el(el(defaults, "pPrDefault"), "pPr")
    el(ppr, "spacing", {"after": 90, "line": 276, "lineRule": "auto"})
    el(ppr, "widowControl")
    definitions = [
        ("Normal", "Normal", 21, TEXT, False, 0, 90, False),
        ("DocTitle", "Document Title", 50, NAVY, True, 0, 130, True),
        ("Subtitle", "Subtitle", 24, MUTED, False, 0, 130, True),
        ("PageTitle", "Heading 1", 36, NAVY, True, 0, 145, True),
        ("Heading2", "Heading 2", 24, TEAL, True, 145, 65, True),
        ("Kicker", "Kicker", 17, TEAL, True, 0, 85, True),
        ("Meta", "Document Metadata", 17, MUTED, False, 0, 140, True),
        ("Bullet", "Bullet", 21, TEXT, False, 0, 60, False),
        ("TableText", "Table Text", 18, TEXT, False, 0, 15, False),
        ("TableSpacer", "Table Spacer", 6, TEXT, False, 0, 25, False),
        ("CalloutTitle", "Callout Title", 20, TEAL, True, 0, 50, True),
        ("CalloutText", "Callout Text", 20, TEXT, False, 0, 10, False),
        ("Header", "Header", 16, MUTED, False, 0, 0, False),
        ("Footer", "Footer", 16, MUTED, False, 0, 0, False),
        ("Caption", "Caption", 17, MUTED, False, 0, 90, False),
    ]
    for sid, name, size, color, bold, before, after, keep in definitions:
        st = el(root, "style", {"type": "paragraph", "styleId": sid})
        if sid == "Normal":
            st.set(tag("default"), "1")
        el(st, "name", {"val": name})
        if sid != "Normal":
            el(st, "basedOn", {"val": "Normal"})
        el(st, "next", {"val": "Normal"})
        pp = el(st, "pPr")
        line = 255 if sid in {"TableText", "CalloutText"} else 276
        if sid == "TableSpacer":
            line = 80
        el(pp, "spacing", {"before": before, "after": after, "line": line, "lineRule": "auto"})
        if keep:
            el(pp, "keepNext")
            el(pp, "keepLines")
        if sid == "PageTitle":
            el(pp, "outlineLvl", {"val": 0})
        if sid == "Heading2":
            el(pp, "outlineLvl", {"val": 1})
        if sid == "Header":
            pb = el(pp, "pBdr")
            el(pb, "bottom", {"val": "single", "sz": 5, "space": 6, "color": LINE})
        rp = el(st, "rPr")
        el(rp, "sz", {"val": size})
        el(rp, "color", {"val": color})
        if bold:
            el(rp, "b")
    return root


def numbering():
    root = ET.Element(tag("numbering"))
    abstract = el(root, "abstractNum", {"abstractNumId": 0})
    el(abstract, "multiLevelType", {"val": "singleLevel"})
    level = el(abstract, "lvl", {"ilvl": 0})
    el(level, "start", {"val": 1})
    el(level, "numFmt", {"val": "bullet"})
    el(level, "lvlText", {"val": "•"})
    el(level, "lvlJc", {"val": "left"})
    pp = el(level, "pPr")
    el(pp, "ind", {"left": 250, "hanging": 210})
    rp = el(level, "rPr")
    el(rp, "rFonts", {"ascii": "DejaVu Sans", "hAnsi": "DejaVu Sans"})
    num = el(root, "num", {"numId": 1})
    el(num, "abstractNumId", {"val": 0})
    return root


def relationships(items):
    root = ET.Element(f"{{{PKG}}}Relationships")
    for rid, kind, target in items:
        ET.SubElement(root, f"{{{PKG}}}Relationship", {
            "Id": rid, "Type": f"{R}/{kind}", "Target": target})
    return root


def header(document):
    root = ET.Element(tag("hdr"))
    paragraph(root, f"MATERIAL DERAILLEUR  /  BWORKS     •     {document['title'].upper()}", "Header")
    return root


def footer(document):
    root = ET.Element(tag("ftr"))
    p = paragraph(root, f"{document.get('date', '')}     •     Material Derailleur", "Footer")
    props = p.find(tag("pPr"))
    tabs = el(props, "tabs")
    el(tabs, "tab", {"val": "right", "pos": WIDTH})
    r = el(p, "r")
    el(r, "tab")
    run(p, "Page ")
    for field_name, following in [("PAGE", " of "), ("NUMPAGES", "")]:
        field = el(p, "fldSimple", {"instr": f" {field_name} "})
        run(field, "1")
        run(p, following)
    return root


def document_xml(document):
    root = ET.Element(tag("document"))
    body = el(root, "body")
    pages = document.get("pages", [])
    if not pages:
        raise ValueError(f"{document.get('filename')}: documents need at least one page")
    for page_index, page in enumerate(pages):
        paragraph(body, page.get("kicker", "STRATEGY & HANDOFF"), "Kicker", before=page_index > 0)
        if page_index == 0:
            paragraph(body, document["title"], "DocTitle")
            if document.get("subtitle"):
                paragraph(body, document["subtitle"], "Subtitle")
            meta = [document.get("date", ""), document.get("author", ""), document.get("revision", "")]
            paragraph(body, "  •  ".join(str(x) for x in meta if x), "Meta")
            if page.get("title") and page["title"] != document["title"]:
                paragraph(body, page["title"], "Heading2")
        else:
            paragraph(body, page.get("title", ""), "PageTitle")
        for block in page.get("blocks", []):
            kind = block.get("type", "p")
            if kind == "p":
                paragraph(body, block["text"])
            elif kind == "h2":
                paragraph(body, block["text"], "Heading2")
            elif kind == "bullets":
                for item in block["items"]:
                    paragraph(body, item, "Bullet", bullet=True)
            elif kind == "table":
                table(body, block["headers"], block["rows"], block.get("widths"))
            elif kind == "callout":
                callout(body, block.get("title", ""), block["text"])
            elif kind == "image":
                image_block(body, block)
            else:
                raise ValueError(f"Unsupported block type: {kind}")
    section = el(body, "sectPr")
    for kind, rid in [("headerReference", "rIdHeader"), ("footerReference", "rIdFooter")]:
        reference = el(section, kind, {"type": "default"})
        reference.set(f"{{{R}}}id", rid)
    el(section, "pgSz", {"w": 12240, "h": 15840})
    el(section, "pgMar", {"top": 936, "right": 936, "bottom": 936, "left": 936,
                            "header": 400, "footer": 400, "gutter": 0})
    return root


def content_types():
    ns = "http://schemas.openxmlformats.org/package/2006/content-types"
    root = ET.Element(f"{{{ns}}}Types")
    for extension, content_type in [("rels", "application/vnd.openxmlformats-package.relationships+xml"),
                                    ("xml", "application/xml"), ("png", "image/png")]:
        ET.SubElement(root, f"{{{ns}}}Default", {"Extension": extension, "ContentType": content_type})
    for name, suffix in [("document", "document.main"), ("styles", "styles"),
                         ("numbering", "numbering"), ("header1", "header"),
                         ("footer1", "footer"), ("settings", "settings")]:
        ET.SubElement(root, f"{{{ns}}}Override", {"PartName": f"/word/{name}.xml",
            "ContentType": f"application/vnd.openxmlformats-officedocument.wordprocessingml.{suffix}+xml"})
    ET.SubElement(root, f"{{{ns}}}Override", {"PartName": "/docProps/core.xml",
        "ContentType": "application/vnd.openxmlformats-package.core-properties+xml"})
    return root


def core_properties(document):
    cp = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
    dc = "http://purl.org/dc/elements/1.1/"
    root = ET.Element(f"{{{cp}}}coreProperties")
    for name, text in [("title", document["title"]), ("subject", document.get("subtitle", "")),
                       ("creator", document.get("author", "Material Derailleur"))]:
        ET.SubElement(root, f"{{{dc}}}{name}").text = text
    ET.SubElement(root, f"{{{cp}}}keywords").text = "Material Derailleur, BWorks, strategy, handoff"
    return root


def write_docx(document, outdir):
    name = str(document["filename"])
    if Path(name).name != name or name in {"", ".", ".."}:
        raise ValueError(f"Filename must be a simple basename: {name!r}")
    if name.lower().endswith((".docx", ".pdf")):
        name = Path(name).stem
    target = outdir / f"{name}.docx"
    records = images(document, outdir)
    settings = ET.Element(tag("settings"))
    el(settings, "updateFields", {"val": "true"})
    parts = {
        "[Content_Types].xml": content_types(),
        "_rels/.rels": relationships([("rId1", "officeDocument", "word/document.xml")]),
        "word/document.xml": document_xml(document),
        "word/styles.xml": styles(),
        "word/numbering.xml": numbering(),
        "word/header1.xml": header(document),
        "word/footer1.xml": footer(document),
        "word/settings.xml": settings,
        "word/_rels/document.xml.rels": relationships([
            ("rIdStyles", "styles", "styles.xml"),
            ("rIdNumbering", "numbering", "numbering.xml"),
            ("rIdHeader", "header", "header1.xml"),
            ("rIdFooter", "footer", "footer1.xml"),
            ("rIdSettings", "settings", "settings.xml"),
        ] + [(f"rIdImage{record['index']}", "image", f"media/image{record['index']}.png")
             for record in records]),
        "docProps/core.xml": core_properties(document),
    }
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path, root in parts.items():
            archive.writestr(path, xml_bytes(root))
        for record in records:
            archive.writestr(f"word/media/image{record['index']}.png", record["data"])
    return target


def export_pdfs(files, outdir):
    executable = shutil.which("libreoffice") or shutil.which("soffice")
    if not executable:
        raise RuntimeError("LibreOffice is not installed; DOCX files were generated successfully")
    with tempfile.TemporaryDirectory(prefix="md-strategy-lo-", dir="/tmp") as profile:
        environment = os.environ.copy()
        environment["GSETTINGS_BACKEND"] = "memory"
        environment["SAL_USE_VCLPLUGIN"] = "svp"
        for variable, directory in [("XDG_RUNTIME_DIR", "runtime"), ("XDG_CONFIG_HOME", "config"),
                                    ("XDG_CACHE_HOME", "cache")]:
            path = Path(profile) / directory
            path.mkdir(mode=0o700)
            environment[variable] = str(path)
        command = [executable, f"-env:UserInstallation={Path(profile).as_uri()}",
                   "--headless", "--convert-to", "pdf:writer_pdf_Export", "--outdir", str(outdir),
                   *[str(path) for path in files]]
        result = subprocess.run(command, text=True, capture_output=True, timeout=180, env=environment)
        if result.stdout.strip():
            print(result.stdout.strip())
        if result.returncode:
            raise RuntimeError(f"PDF export failed ({result.returncode}): {result.stderr.strip()}")
        missing = [str(path.with_suffix(".pdf")) for path in files if not path.with_suffix(".pdf").is_file()]
        if missing:
            raise RuntimeError(f"LibreOffice did not create expected PDF(s): {', '.join(missing)}. "
                               f"Details: {result.stderr.strip()}")


def export_cairo(document, target):
    """Render the same manuscript using installed Cairo, without Office.

    The fallback is useful in managed environments where LibreOffice cannot
    start. Text remains selectable; DOCX and PDF use the same manuscript but
    their automatic line wrapping may differ.
    """
    import cairo

    class Renderer:
        def __init__(self):
            self.pages = []
            self.y = 0
            self.left = 46.8
            self.width = 518.4
            self.bottom = 745.2

        def color(self, hexcolor):
            self.ctx.set_source_rgb(*(int(hexcolor[i:i + 2], 16) / 255 for i in (0, 2, 4)))

        def layout(self, text, width, size=10.5, bold=False):
            self.ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                                      cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
            self.ctx.set_font_size(size)
            lines = []
            for source_line in str(text).split("\n"):
                line = ""
                for word in source_line.split():
                    candidate = f"{line} {word}".strip()
                    if self.ctx.text_extents(candidate).x_advance <= width:
                        line = candidate
                        continue
                    if line:
                        lines.append(line)
                        line = ""
                    if self.ctx.text_extents(word).x_advance <= width:
                        line = word
                        continue
                    # Wrap long reference URLs without clipping page margins.
                    for character in word:
                        if line and self.ctx.text_extents(line + character).x_advance > width:
                            lines.append(line)
                            line = ""
                        line += character
                lines.append(line)
            return lines, size * 1.36

        def height(self, text, width, size=10.5, bold=False):
            lines, leading = self.layout(text, width, size, bold)
            return len(lines) * leading

        def text(self, x, y, text, width, size=10.5, bold=False, color=TEXT):
            lines, leading = self.layout(text, width, size, bold)
            self.color(color)
            for index, line in enumerate(lines):
                self.ctx.move_to(x, y + size + index * leading)
                self.ctx.show_text(line)
            return len(lines) * leading

        def new_page(self, continuation=False):
            self.surface = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, (0, 0, 612, 792))
            self.ctx = cairo.Context(self.surface)
            self.pages.append(self.surface)
            self.color("FFFFFF")
            self.ctx.paint()
            self.text(self.left, 21, f"MATERIAL DERAILLEUR  /  BWORKS     •     {document['title'].upper()}",
                      self.width, 7.4, color=MUTED)
            self.color(LINE)
            self.ctx.set_line_width(.5)
            self.ctx.move_to(self.left, 37)
            self.ctx.line_to(565.2, 37)
            self.ctx.stroke()
            self.y = 48
            if continuation:
                self.y += self.text(self.left, self.y, "CONTINUED", self.width, 8, True, TEAL) + 6

        def ensure(self, amount):
            if self.y + amount > self.bottom:
                self.new_page(continuation=True)

        def para(self, text, size=10.5, bold=False, color=TEXT, before=0, after=5,
                 indent=0, keep=0):
            height = self.height(text, self.width - indent, size, bold)
            self.ensure(before + height + after + keep)
            self.y += before
            self.text(self.left + indent, self.y, text, self.width - indent, size, bold, color)
            self.y += height + after

        def table(self, block):
            headers, rows = block["headers"], block["rows"]
            weights = block.get("widths", [1] * len(headers))
            total = sum(weights)
            widths = [self.width * weight / total for weight in weights]

            def row_height(row):
                return max(self.height(value, width - 12, 9) for value, width in zip(row, widths)) + 12

            def draw_row(row, header=False, stripe=False):
                height = max(self.height(value, width - 12, 9, header)
                             for value, width in zip(row, widths)) + 12
                x = self.left
                for value, width in zip(row, widths):
                    self.color(TEAL if header else "F5F8F8" if stripe else "FFFFFF")
                    self.ctx.rectangle(x, self.y, width, height)
                    self.ctx.fill_preserve()
                    self.color(LINE)
                    self.ctx.set_line_width(.45)
                    self.ctx.stroke()
                    self.text(x + 6, self.y + 6, value, width - 12, 9, header,
                              "FFFFFF" if header else TEXT)
                    x += width
                self.y += height

            header_height = row_height(headers)
            self.ensure(header_height + (row_height(rows[0]) if rows else 0))
            draw_row(headers, True)
            for index, row in enumerate(rows):
                height = row_height(row)
                if self.y + height > self.bottom:
                    self.new_page(continuation=True)
                    draw_row(headers, True)
                draw_row(row, stripe=index % 2 == 1)
            self.y += 7

        def callout(self, block):
            title = block.get("title", "")
            title_height = self.height(title, self.width - 24, 10, True) + 4 if title else 0
            height = title_height + self.height(block["text"], self.width - 24, 10) + 18
            self.ensure(height + 7)
            self.color(PALE)
            self.ctx.rectangle(self.left, self.y, self.width, height)
            self.ctx.fill()
            self.color(TEAL)
            self.ctx.rectangle(self.left, self.y, 3, height)
            self.ctx.fill()
            if title:
                self.text(self.left + 12, self.y + 9, title, self.width - 24, 10, True, TEAL)
            self.text(self.left + 12, self.y + 9 + title_height, block["text"], self.width - 24, 10)
            self.y += height + 7

        def image(self, block):
            record = block["_image"]
            width, height = record["width"] * 72, record["height"] * 72
            caption = block.get("caption", "")
            caption_height = self.height(caption, self.width, 8.5) + 8 if caption else 0
            self.ensure(height + caption_height + 7)
            self.ctx.save()
            self.ctx.translate(self.left + (self.width - width) / 2, self.y)
            surface = cairo.ImageSurface.create_from_png(str(record["path"]))
            self.ctx.scale(width / surface.get_width(), height / surface.get_height())
            self.ctx.set_source_surface(surface)
            self.ctx.paint()
            self.ctx.restore()
            self.y += height + 5
            if caption:
                self.para(caption, 8.5, color=MUTED, after=7)

    renderer = Renderer()
    for index, page in enumerate(document["pages"]):
        renderer.new_page()
        renderer.para(page.get("kicker", "STRATEGY & HANDOFF"), 8.5, True, TEAL, after=7, keep=32)
        if index == 0:
            renderer.para(document["title"], 25, True, NAVY, after=8, keep=32)
            if document.get("subtitle"):
                renderer.para(document["subtitle"], 12, color=MUTED, after=9, keep=24)
            values = [document.get("date", ""), document.get("author", ""), document.get("revision", "")]
            renderer.para("  •  ".join(str(value) for value in values if value), 8.5, color=MUTED, after=12)
            if page.get("title") and page["title"] != document["title"]:
                renderer.para(page["title"], 12, True, TEAL, after=7, keep=30)
        else:
            renderer.para(page.get("title", ""), 18, True, NAVY, after=10, keep=30)
        for block in page.get("blocks", []):
            kind = block.get("type", "p")
            if kind == "p":
                renderer.para(block["text"])
            elif kind == "h2":
                renderer.para(block["text"], 12, True, TEAL, before=6, after=5, keep=30)
            elif kind == "bullets":
                for item in block["items"]:
                    renderer.para("•  " + item, indent=5, after=4)
            elif kind == "table":
                renderer.table(block)
            elif kind == "callout":
                renderer.callout(block)
            elif kind == "image":
                renderer.image(block)
    surface = cairo.PDFSurface(str(target), 612, 792)
    surface.set_metadata(cairo.PDF_METADATA_TITLE, document["title"])
    surface.set_metadata(cairo.PDF_METADATA_AUTHOR, document.get("author", "Material Derailleur"))
    surface.set_metadata(cairo.PDF_METADATA_SUBJECT, document.get("subtitle", ""))
    for index, page_surface in enumerate(renderer.pages, start=1):
        context = cairo.Context(surface)
        context.set_source_surface(page_surface)
        context.paint()
        renderer.ctx = context
        renderer.text(46.8, 765, f"{document.get('date', '')}     •     Material Derailleur", 390, 8, color=MUTED)
        renderer.text(475, 765, f"Page {index} of {len(renderer.pages)}", 91, 8, color=MUTED)
        context.show_page()
    surface.finish()
    print(f"Cairo PDF pages: {len(renderer.pages)} ({target.name})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "manuscripts.json")
    parser.add_argument("--outdir", type=Path, default=HERE.parent)
    parser.add_argument("--docx-only", action="store_true", help="Skip LibreOffice PDF export")
    parser.add_argument("--pdf-engine", choices=["auto", "libreoffice", "cairo"], default="auto",
                        help="auto falls back to Cairo if LibreOffice cannot start")
    args = parser.parse_args()
    source = json.loads(args.input.read_text(encoding="utf-8"))
    documents = source["documents"]
    if not documents:
        raise ValueError("Input documents list is empty")
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    files = [write_docx(document, outdir) for document in documents]
    for path in files:
        print(f"DOCX: {path}")
    if not args.docx_only:
        if args.pdf_engine == "cairo":
            for document, path in zip(documents, files):
                export_cairo(document, path.with_suffix(".pdf"))
        else:
            try:
                export_pdfs(files, outdir)
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                if args.pdf_engine == "libreoffice":
                    raise
                print(f"LibreOffice unavailable; using selectable-text Cairo PDF: {error}", file=sys.stderr)
                for document, path in zip(documents, files):
                    export_cairo(document, path.with_suffix(".pdf"))
        for path in files:
            print(f"PDF:  {path.with_suffix('.pdf')}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
