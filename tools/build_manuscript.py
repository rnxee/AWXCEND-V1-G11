"""Assemble the CS 3110 manuscript (.docx) from the Markdown drafts in docs/.

Uses the instructor's template for its title page, styles and table-of-contents field, and fills the rest
from the Markdown files in the order of the template. Mermaid diagrams are inserted as the PNGs in
docs/manuscript/figures/ (named <markdown file stem>_<block number>.png).

    py tools/build_manuscript.py <path to CS3110_Capstone_Manuscript_Template.docx> [output.docx]

Needs python-docx. After opening the result in Word, right-click the table of contents and choose
Update Field so its page numbers are filled in.
"""
import re
import sys
from copy import deepcopy
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FIGURES = DOCS / "manuscript" / "figures"
TITLE_PAGE_END = 14  # body elements 0..14 of the template are the title page
TITLE_FILL = {
    "[SYSTEM NAME]": "AWXCEND",
    "[Team Name]": "Batag",
    "[Full Name, Role (for example Requirements Lead)]": "Gelorenz D. Sta. Ana, Team Lead and UI",
    "Version [1.0.0]": "Version 1.2.0",
    "Release tag [v1.0.0]": "Release tag v1.2.0",
    "[December 10, 2026]": "December 10, 2026",
}
MEMBER_SLOTS = ["Renz Angelo S. Priela, Backend", "Jay Marion B. Ubante, Documentation"]
EXTRA_MEMBERS = ["Ydonna Pearl B. Quiaño, Documentation"]  # the template has three member lines
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*?\*|\[[^\]]+\]\([^)]+\))")


def add_inline(par, text: str) -> None:
    text = re.sub(r'<a id="[^"]*"></a>', "", text).replace("<br/>", " ")
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = par.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = par.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9)
        elif part.startswith("[") and "](" in part:
            par.add_run(part[1:part.index("](")].replace("`", ""))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part)


def set_borders(table) -> None:
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "808080")
        borders.append(el)
    table._tbl.tblPr.append(borders)


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def add_table(doc, rows: list[str]) -> None:
    head, body = cells(rows[0]), [cells(r) for r in rows[2:]]
    table = doc.add_table(rows=1 + len(body), cols=len(head))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_borders(table)
    weights = []
    for c in range(len(head)):
        lengths = sorted(len(row[c]) if c < len(row) else 0 for row in [head, *body])
        weights.append(max(10, min(lengths[len(lengths) // 2] + 4, 90)))
    widths = [Inches(6.3 * w / sum(weights)) for w in weights]
    for r, values in enumerate([head, *body]):
        for c in range(len(head)):
            cell = table.rows[r].cells[c]
            cell.width = widths[c]
            par = cell.paragraphs[0]
            add_inline(par, values[c] if c < len(values) else "")
            for run in par.runs:
                run.font.size = Pt(8.5)
                if r == 0:
                    run.bold = True
    doc.add_paragraph()


def style(doc, name: str):
    """The template names its styles "Heading 1" etc., which python-docx can't look up by name."""
    return next(st for st in doc.styles if st.name == name)


def heading(doc, text: str, level: int):
    return doc.add_paragraph(text, style=style(doc, f"Heading {level}"))


def render(doc, path: Path, shift: int = 0, skip: tuple[str, ...] = (), only: tuple[str, ...] = ()) -> None:
    """Append one Markdown file. `skip`/`only` filter level-2 sections by heading text."""
    lines = path.read_text(encoding="utf-8").splitlines()
    figure = 0
    i, section_on = 0, True
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^(#{1,4}) (.*)", line)
        if m:
            level, title = len(m.group(1)), m.group(2).strip()
            if level == 2 and (skip or only):
                section_on = (title not in skip) and (not only or title in only)
            if level == 1 and (skip or only):
                i += 1
                continue
            if section_on:
                heading(doc, re.sub(r"\*\*|`", "", title), min(level + shift, 4))
            i += 1
            continue
        if not section_on:
            i += 1
            continue
        if line.startswith("```"):
            lang, block = line[3:].strip(), []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            if lang == "mermaid":
                png = FIGURES / f"{path.stem}_{figure}.png"
                figure += 1
                if png.exists():
                    with Image.open(png) as im:
                        ratio = im.height / im.width
                    width = min(6.0, 7.5 / ratio)  # never taller than 7.5 in, so it fits under its heading
                    doc.add_picture(str(png), width=Inches(width))
                    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                continue
            for code in block:
                doc.add_paragraph(code, style=style(doc, "Code"))
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        stripped = line.strip()
        if not stripped or stripped == "---":
            i += 1
            continue
        if stripped.startswith("*Figure") and stripped.endswith("*"):
            par = doc.add_paragraph(style=style(doc, "Caption"))
            add_inline(par, stripped[1:-1])
        elif stripped.startswith("> **Rewrite:"):
            par = doc.add_paragraph()
            run = par.add_run(stripped[4:-2])
            run.bold = True
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif stripped.startswith(">"):
            par = doc.add_paragraph()
            add_inline(par, stripped.lstrip("> "))
            for run in par.runs:
                run.italic = True
        elif re.match(r"^(\s*)([-*]|\d+\.) ", line):
            indent = len(line) - len(line.lstrip())
            marker, rest = line.strip().split(" ", 1)
            par = doc.add_paragraph(style=style(doc, "List Paragraph"))
            par.paragraph_format.left_indent = Inches(0.25 + 0.25 * (indent // 2))
            par.paragraph_format.first_line_indent = Inches(-0.2)
            par.add_run("• " if marker in "-*" else marker + " ")
            add_inline(par, rest)
        else:
            add_inline(doc.add_paragraph(), stripped)
        i += 1


def fill_title_page(paragraphs) -> None:
    slots = iter(MEMBER_SLOTS)
    last_member = None
    for par in paragraphs:
        text = par.text
        new = text
        for old, value in TITLE_FILL.items():
            new = new.replace(old, value)
        if new == "[Full Name, Role]":
            new = next(slots, new)
        if new != text and par.runs:
            par.runs[0].text = new
            for run in par.runs[1:]:
                run.text = ""
            last_member = par if new in MEMBER_SLOTS else last_member
    for name in reversed(EXTRA_MEMBERS):
        copy = deepcopy(last_member._p)
        last_member._p.addnext(copy)
        runs = copy.findall(qn("w:r"))
        for k, r in enumerate(runs):
            for t in r.findall(qn("w:t")):
                t.text = name if k == 0 else ""


def main() -> int:
    template = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "CS3110_Capstone_Manuscript_Template.docx"
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else DOCS / "manuscript" / "AWXCEND_CS3110_Manuscript.docx"
    doc = docx.Document(str(template))
    body = doc.element.body
    elements = [el for el in body if not el.tag.endswith("sectPr")]
    toc_heading = next(el for el in elements if el.tag.endswith("p") and "".join(el.itertext()).startswith("Table of Contents"))
    toc_field = next(el for el in elements if el.tag.endswith("sdt"))
    for el in elements[TITLE_PAGE_END + 1:]:
        body.remove(el)
    fill_title_page(doc.paragraphs[:TITLE_PAGE_END + 1])
    for section in doc.sections:
        for part in (section.header, section.first_page_header):
            for par in part.paragraphs:
                for run in par.runs:  # only runs holding a placeholder, so page-number fields survive
                    if "[System Name]" in run.text or "[1.0.0]" in run.text:
                        run.text = run.text.replace("[System Name]", "AWXCEND").replace("[1.0.0]", "1.2.0")
    sect = body[-1]

    front = DOCS / "manuscript" / "front_matter.md"
    render(doc, front, shift=-1, only=("Abstract", "Document Revision History"))
    sect.addprevious(toc_heading)
    sect.addprevious(toc_field)
    doc.add_page_break()
    render(doc, front, shift=-1, only=("AI Use Disclosure", "Acknowledgments"))
    doc.add_page_break()
    render(doc, DOCS / "srs" / "srs.md")
    doc.add_page_break()
    render(doc, DOCS / "architecture" / "architecture.md")
    heading(doc, "Architecture Decision Records (full text)", 2)
    for adr in sorted((DOCS / "architecture" / "adr").glob("ADR-*.md")):
        render(doc, adr, shift=2)
    render(doc, DOCS / "architecture" / "diagrams.md", shift=1)
    doc.add_page_break()
    render(doc, DOCS / "testing" / "test_report.md")
    doc.add_page_break()
    render(doc, DOCS / "planning" / "project_management.md")
    doc.add_page_break()
    render(doc, DOCS / "manuscript" / "impact_ethics_learning.md")
    doc.add_page_break()
    render(doc, DOCS / "references.md")
    doc.save(str(output))
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
