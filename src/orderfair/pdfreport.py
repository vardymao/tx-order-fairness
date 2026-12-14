"""Render the Markdown report to PDF with DejaVu, so γ and other symbols survive."""

from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

IMAGE_RE = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<path>[^)]+)\)")


class ReportPDF(FPDF):
    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("DejaVu", "", 8)
        self.set_text_color(90, 90, 90)
        self.cell(
            0,
            8,
            f"Mao, transaction-order fairness simulation  ·  {self.page_no()}",
            align="C",
        )


def render_markdown(markdown_path: Path, pdf_path: Path) -> None:
    pdf = ReportPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_font("DejaVu", "", SANS)
    pdf.add_font("DejaVu", "B", SANS_BOLD)
    pdf.add_font("DejaVuMono", "", MONO)
    pdf.set_margins(16, 16, 16)
    pdf.add_page()
    pdf.set_font("DejaVu", "", 10.5)
    _write_blocks(pdf, markdown_path.read_text(encoding="utf-8"), markdown_path.parent)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(pdf_path))


def _write_blocks(pdf: ReportPDF, text: str, base: Path) -> None:
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.strip().startswith("<!--"):
            index += 1
            continue
        if line.startswith("```"):
            index += 1
            body: list[str] = []
            while index < len(lines) and not lines[index].startswith("```"):
                body.append(lines[index])
                index += 1
            index += 1
            _code(pdf, "\n".join(body))
            continue
        if line.startswith("|"):
            table: list[str] = []
            while index < len(lines) and lines[index].startswith("|"):
                table.append(lines[index])
                index += 1
            _table(pdf, table)
            continue
        image = IMAGE_RE.match(line.strip())
        if image:
            _image(pdf, base / image.group("path"), image.group("alt"))
            index += 1
            continue
        if line.startswith("#"):
            _heading(pdf, line)
            index += 1
            continue
        if line.strip() in ("---", "***"):
            pdf.ln(2)
            y = pdf.get_y()
            pdf.set_draw_color(180, 180, 180)
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
            pdf.ln(3)
            index += 1
            continue
        if line.startswith("- "):
            items: list[str] = []
            while index < len(lines) and lines[index].startswith("- "):
                items.append(lines[index][2:])
                index += 1
            for item in items:
                _rich(pdf, "• " + item, size=10.5)
            pdf.ln(1)
            continue
        if not line.strip():
            pdf.ln(2)
            index += 1
            continue
        paragraph = [line.strip()]
        index += 1
        while index < len(lines) and lines[index].strip() and not _block_start(lines[index]):
            paragraph.append(lines[index].strip())
            index += 1
        _rich(pdf, " ".join(paragraph), size=10.5)
        pdf.ln(1)


def _block_start(line: str) -> bool:
    return (
        line.startswith("#")
        or line.startswith("|")
        or line.startswith("```")
        or line.startswith("- ")
        or line.startswith("![")
        or line.strip().startswith("<!--")
        or line.strip() in ("---", "***")
    )


def _heading(pdf: ReportPDF, line: str) -> None:
    level = len(line) - len(line.lstrip("#"))
    text = line[level:].strip()
    size = {1: 16, 2: 13, 3: 11.5}.get(level, 11)
    pdf.ln(1 if level > 1 else 2)
    pdf.set_x(pdf.l_margin)
    pdf.set_font("DejaVu", "B", size)
    pdf.set_text_color(20, 20, 20)
    pdf.multi_cell(0, size * 0.45, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    pdf.set_font("DejaVu", "", 10.5)
    pdf.set_text_color(0, 0, 0)


def _rich(pdf: ReportPDF, text: str, *, size: float) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.set_font("DejaVu", "", size)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(
        0,
        size * 0.48,
        text,
        markdown=True,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )


def _code(pdf: ReportPDF, body: str) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.set_font("DejaVuMono", "", 8)
    pdf.set_fill_color(245, 245, 245)
    pdf.multi_cell(
        0,
        4,
        body,
        fill=True,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1)
    pdf.set_font("DejaVu", "", 10.5)


def _table(pdf: ReportPDF, raw_rows: list[str]) -> None:
    rows = []
    for raw in raw_rows:
        cells = [cell.strip() for cell in raw.strip().strip("|").split("|")]
        if cells and set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    if not rows:
        return
    pdf.set_font("DejaVu", "", 7.5)
    pdf.set_text_color(0, 0, 0)
    with pdf.table(first_row_as_headings=True, line_height=3.6) as table:
        for row in rows:
            handle = table.row()
            for cell in row:
                handle.cell(cell)
    pdf.ln(2)
    pdf.set_font("DejaVu", "", 10.5)


def _image(pdf: ReportPDF, path: Path, alt: str) -> None:
    if not path.is_file():
        _rich(pdf, f"(missing figure: {alt})", size=10)
        return
    if pdf.get_y() > pdf.h - 90:
        pdf.add_page()
    pdf.image(str(path), x=pdf.l_margin, w=pdf.epw)
    pdf.ln(2)
