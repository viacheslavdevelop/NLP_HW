#!/usr/bin/env python3
"""Сборка отчёта MiniWiki из report.md в DOCX.

Скрипт не выдумывает данные: отсутствие рисунка, источника, листинга,
данных титула или counts приводит к ошибке. Для черновой сборки с местами
под скриншоты предусмотрен флаг --draft.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parents[1]
FONT_SERIF = "Liberation Serif"
FONT_MONO = "DejaVu Sans"
FONT_SANS = "Liberation Sans"
FIG_WIDTH_CM = 12.5
MAX_FIG_HEIGHT_CM = 20.0
BODY_WIDTH_CM = 16.5

STRUCTURAL = {
    "РЕФЕРАТ",
    "СОДЕРЖАНИЕ",
    "ПЕРЕЧЕНЬ СОКРАЩЕНИЙ",
    "ВВЕДЕНИЕ",
    "ЗАКЛЮЧЕНИЕ",
    "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ",
    "ПРИЛОЖЕНИЕ А",
    "ПРИЛОЖЕНИЕ Б",
}

MARKER_RE = re.compile(r"\[\[([A-ZА-Я]+)(?::([^\]]*))?\]\]")
INLINE_RE = re.compile(r"(\*\*.+?\*\*|\*[^*\n]+?\*|`[^`\n]+?`)")
# Английские термины и технологии, которые по правилам оформления
# выделяются курсивом. Продукты (MiniWiki, GigaIDE, GigaCode, Wiki.js)
# в этот список не входят.
ITALIC_TERMS_RE = re.compile(
    r"(?<![\w./-])(?:"
    r"front matter|human gates|session handoff|REST API|"
    r"harness|skills?|prompts?|contexts?|workflows?|checks?|blockers|"
    r"reader|editor|admin|OpenAPI|Markdown|CSRF|XSS|RBAC|SQL|HTTP|JSON|"
    r"URL|ZIP|Docker|FastAPI|Python|SQLite|Jinja2|pytest|ruff"
    r")(?![\w./-])"
)
URL_RE = re.compile(r"https?://\S+")
_FIGURES: dict[str, int] = {}
_TABLES: dict[str, int] = {}
_SOURCES: dict[str, int] = {}
FIG_MARKER_RE = re.compile(r"\[\[FIGURE:([^|\]]+)\|([^|\]]+)\|([^\]]+)\]\]")
TABLE_MARKER_RE = re.compile(r"\[\[TABLE:([^|\]]+)\|([^\]]+)\]\]")


class ReportError(Exception):
    pass


@dataclass
class Source:
    key: str
    description: str
    url: str
    accessed: str
    sections: str

    @property
    def is_electronic(self) -> bool:
        return bool(self.url)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Собрать DOCX отчёта MiniWiki")
    parser.add_argument("--source", default=str(ROOT / "report.md"))
    parser.add_argument("--meta", default=str(ROOT / "report_meta.json"))
    parser.add_argument("--sources", default=str(ROOT / "SOURCES.md"))
    parser.add_argument("--out", default=str(ROOT / "build" / "Отчет_MiniWiki.docx"))
    parser.add_argument("--draft", action="store_true", help="разрешить места под отсутствующие скриншоты")
    parser.add_argument(
        "--toc-pages",
        default=None,
        help="JSON-файл с номерами страниц для статического содержания",
    )
    return parser.parse_args()


def parse_sources(path: Path) -> list[Source]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == "## Реестр":
            start = i + 1
            break
    if start is None:
        raise ReportError("SOURCES.md: не найден раздел '## Реестр'")
    rows: list[Source] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5:
            continue
        if cells[0] == "key" or set(cells[0]) <= {"-", ":"}:
            continue
        rows.append(Source(*cells))
    if not rows:
        raise ReportError("SOURCES.md: реестр пуст")
    keys = [s.key for s in rows]
    dupes = [k for k, n in Counter(keys).items() if n > 1]
    if dupes:
        raise ReportError(f"SOURCES.md: повторяющиеся ключи: {dupes}")
    return rows


def collect_numbering(text: str) -> tuple[dict[str, int], dict[str, int]]:
    figures = {}
    for i, m in enumerate(FIG_MARKER_RE.finditer(text), start=1):
        figures[m.group(1)] = i
    tables = {}
    for i, m in enumerate(TABLE_MARKER_RE.finditer(text), start=1):
        tables[m.group(1)] = i
    return figures, tables


def set_run_font(run, font: str, size: float, bold: bool | None = None, italic: bool | None = None) -> None:
    run.font.name = font
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font)
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    lang.set(qn("w:val"), "ru-RU")
    lang.set(qn("w:eastAsia"), "ru-RU")


def set_repeat_table_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def prevent_row_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    cantSplit = OxmlElement("w:cantSplit")
    trPr.append(cantSplit)


def set_cell_margins(table, top=0.05, bottom=0.05, left=0.1, right=0.1) -> None:
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for edge, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(int(value * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


def set_table_width(table, width_cm: float = BODY_WIDTH_CM) -> None:
    tblPr = table._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(int(width_cm * 567)))
    tblW.set(qn("w:type"), "dxa")


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "2"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)


def add_field_char(paragraph, kind: str, dirty: bool = False) -> None:
    run = paragraph.add_run()
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), kind)
    if dirty:
        el.set(qn("w:dirty"), "true")
    run._r.append(el)


def add_toc_entries(doc, entries: list[tuple[int, str]], pages: dict[str, int]) -> None:
    """Создать содержание как результат поля TOC.

    Word воспринимает такие абзацы как обновляемое поле: при F9 он
    пересоберёт записи, сохранив правильные стили и номера страниц.
    """
    if not entries:
        raise ReportError("в report.md не найдены заголовки для содержания")
    for idx, (level, title) in enumerate(entries):
        p = doc.add_paragraph(style=f"TOC{min(level, 3)}")
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(0 if level == 1 else 0.75)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(BODY_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )
        if idx == 0:
            add_field_char(p, "begin", dirty=True)
            instr_run = p.add_run()
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = ' TOC \\o "1-3" \\h \\z \\u '
            instr_run._r.append(instr)
            add_field_char(p, "separate")
        p.add_run(title)
        p.add_run("\t")
        p.add_run(str(pages.get(title, 1)))
        if idx == len(entries) - 1:
            add_field_char(p, "end")


def collect_toc_entries(text: str) -> list[tuple[int, str]]:
    entries: list[tuple[int, str]] = []
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            if title in {"РЕФЕРАТ", "СОДЕРЖАНИЕ"}:
                continue
            entries.append((1, title))
        elif line.startswith("## "):
            entries.append((2, line[3:].strip()))
    return entries


def disable_hyphenation(paragraph) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    el = OxmlElement("w:suppressAutoHyphens")
    el.set(qn("w:val"), "true")
    pPr.append(el)


def set_outline_level(paragraph, level: int) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    el = pPr.get_or_add_outlineLvl()
    el.set(qn("w:val"), str(level))


def hide_from_toc(doc) -> None:
    """Убрать абзацы титула и колонтитулов из поля TOC.

    В шаблоне шапка вуза оформлена стилем заголовка, поэтому без явного
    outlineLvl = 9 она попадает в содержание.
    """
    for paragraph in doc.paragraphs:
        set_outline_level(paragraph, 9)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    set_outline_level(paragraph, 9)
    for section in doc.sections:
        for paragraph in section.header.paragraphs:
            set_outline_level(paragraph, 9)
        for paragraph in section.footer.paragraphs:
            set_outline_level(paragraph, 9)


def add_style(doc, name, *, font=FONT_SERIF, size=14, bold=False, italic=False,
              align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line=1.25, line=1.5,
              before=0, after=0, keep_next=False, page_break=False,
              outline=None, base="Normal"):
    styles = doc.styles
    style = styles.add_style(name, 1)  # WD_STYLE_TYPE.PARAGRAPH
    if base and base in styles:
        style.base_style = styles[base]
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "ru-RU")
    lang.set(qn("w:eastAsia"), "ru-RU")
    rPr.append(lang)
    pf = style.paragraph_format
    pf.alignment = align
    pf.first_line_indent = Cm(first_line)
    pf.left_indent = Cm(0)
    pf.right_indent = Cm(0)
    pf.line_spacing = line
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep_next
    pf.page_break_before = page_break
    pf.widow_control = True
    pPr = style.element.get_or_add_pPr()
    hyp = pPr.find(qn("w:suppressAutoHyphens"))
    if hyp is None:
        hyp = OxmlElement("w:suppressAutoHyphens")
        pPr.insert_element_before(
            hyp,
            "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
            "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
            "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle",
            "w:rPr", "w:sectPr", "w:pPrChange",
        )
    hyp.set(qn("w:val"), "true")
    if outline is not None:
        ol = pPr.get_or_add_outlineLvl()
        ol.set(qn("w:val"), str(outline))
    return style


def build_styles(doc) -> None:
    add_style(doc, "Body")
    add_style(doc, "StructHeading", bold=False, align=WD_ALIGN_PARAGRAPH.CENTER,
              first_line=0, keep_next=True, page_break=True)
    add_style(doc, "SectionHeading", bold=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              first_line=1.25, keep_next=True, page_break=True, outline=0)
    add_style(doc, "SubsectionHeading", bold=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              first_line=1.25, keep_next=True, outline=1)
    add_style(doc, "PointHeading", bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              first_line=1.25, keep_next=True, outline=2)
    add_style(doc, "FigureCaption", align=WD_ALIGN_PARAGRAPH.CENTER,
              first_line=0, keep_next=True)
    add_style(doc, "TableCaption", align=WD_ALIGN_PARAGRAPH.LEFT,
              first_line=0, keep_next=True)
    add_style(doc, "TableText", size=12, align=WD_ALIGN_PARAGRAPH.LEFT,
              first_line=0, line=1.0)
    add_style(doc, "TableHeader", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
              first_line=0, line=1.0)
    add_style(doc, "Code", font=FONT_MONO, size=11, align=WD_ALIGN_PARAGRAPH.LEFT,
              first_line=0, line=1.0)
    add_style(doc, "AppendixNote", align=WD_ALIGN_PARAGRAPH.CENTER,
              first_line=0)
    add_style(doc, "ListingHeading", bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
              first_line=0, keep_next=True)
    add_style(doc, "TOC1", first_line=0, align=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(doc, "TOC2", first_line=0, align=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(doc, "TOC3", first_line=0, align=WD_ALIGN_PARAGRAPH.LEFT)


def add_empty(doc, style="Body") -> None:
    p = doc.add_paragraph(style=style)
    p.paragraph_format.first_line_indent = Cm(0)


def ensure_empty(doc) -> None:
    """Добавить пустую строку, если её ещё нет перед заголовком."""
    if not doc.paragraphs:
        add_empty(doc)
        return
    last = doc.paragraphs[-1]
    if last.text.strip() or last._p.xpath(".//w:drawing"):
        add_empty(doc)


def resolve_markers(text: str) -> str:
    def repl(m: re.Match) -> str:
        kind, payload = m.group(1), m.group(2) or ""
        if kind == "REF":
            keys = [k.strip() for k in payload.split(",")]
            nums = []
            for key in keys:
                if key not in _SOURCES:
                    raise ReportError(f"неизвестный источник: {key}")
                nums.append(str(_SOURCES[key]))
            return "[" + ", ".join(nums) + "]"
        if kind == "FIGREF":
            if payload not in _FIGURES:
                raise ReportError(f"неизвестная ссылка на рисунок: {payload}")
            return str(_FIGURES[payload])
        if kind == "TABREF":
            if payload not in _TABLES:
                raise ReportError(f"неизвестная ссылка на таблицу: {payload}")
            return str(_TABLES[payload])
        raise ReportError(f"неизвестный маркер: {m.group(0)}")

    return MARKER_RE.sub(repl, text)


def add_plain_runs(paragraph, text: str, size: int, bold: bool) -> None:
    """Добавить текст, выделив курсивом английские термины.

    URL и пути не разбиваются: термины внутри них остаются обычными.
    """
    url_spans = [(m.start(), m.end()) for m in URL_RE.finditer(text)]
    pos = 0
    for m in ITALIC_TERMS_RE.finditer(text):
        if any(start <= m.start() < end for start, end in url_spans):
            continue
        if m.start() > pos:
            run = paragraph.add_run(text[pos:m.start()])
            set_run_font(run, FONT_SERIF, size, bold=bold)
        run = paragraph.add_run(m.group(0))
        set_run_font(run, FONT_SERIF, size, bold=bold, italic=True)
        pos = m.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        set_run_font(run, FONT_SERIF, size, bold=bold)


def add_inline(paragraph, text: str, size=14, base_bold=False) -> None:
    text = resolve_markers(text)
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            add_plain_runs(paragraph, text[pos:m.start()], size, base_bold)
        token = m.group(0)
        if token.startswith("**"):
            add_plain_runs(paragraph, token[2:-2], size, True)
        elif token.startswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, FONT_MONO, 11, bold=False)
        else:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, FONT_SERIF, size, bold=base_bold, italic=True)
        pos = m.end()
    if pos < len(text):
        add_plain_runs(paragraph, text[pos:], size, base_bold)


def add_paragraph(doc, text: str, style="Body", size=14, align=None) -> None:
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    add_inline(p, text, size=size, base_bold=style in {"TableHeader", "ListingHeading"})
    return p


def set_cell_text(cell, text: str, *, bold=False, size=14) -> None:
    # Оставляем форматирование первого run, удаляем лишние run и абзацы.
    paragraphs = cell.paragraphs
    first = paragraphs[0]
    for extra in paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    runs = first.runs
    if runs:
        first_run = runs[0]
        for run in runs[1:]:
            run._element.getparent().remove(run._element)
    else:
        first_run = first.add_run()
    first_run.text = text
    if first_run.font.size is None:
        first_run.font.size = Pt(size)
    if bold:
        first_run.font.bold = True
    first.alignment = WD_ALIGN_PARAGRAPH.LEFT


def replace_title(doc, meta: dict, draft: bool) -> None:
    student = meta.get("student", {}).get("name_genitive", "").strip()
    if not student:
        if not draft:
            raise ReportError("report_meta.json: не заполнено student.name_genitive")
        student = "____________________________"
    course = str(meta.get("student", {}).get("course", "")).strip()
    group = str(meta.get("student", {}).get("group", "")).strip()
    direction = str(meta.get("direction", "")).strip()
    teacher_position = str(meta.get("teacher", {}).get("position", "")).strip()
    teacher_name = str(meta.get("teacher", {}).get("name", "")).strip()
    discipline = str(meta.get("discipline", "")).strip()
    topic = str(meta.get("topic", "")).strip()
    completed = str(meta.get("completed_date", "")).strip()

    if not all([course, group, direction, teacher_position, teacher_name, discipline, topic, completed]):
        raise ReportError("report_meta.json: не заполнены обязательные поля титула")

    t0 = doc.tables[0]
    set_cell_text(t0.cell(2, 1), discipline, size=13)
    set_cell_text(t0.cell(3, 1), topic, size=13)

    t1 = doc.tables[1]
    set_cell_text(t1.cell(0, 3), student, size=13)
    set_cell_text(t1.cell(2, 3), course, size=13)
    set_cell_text(t1.cell(2, 5), group, size=13)
    if " информационные" in direction:
        line1, line2 = direction.split(" информационные", 1)
        set_cell_text(t1.cell(3, 3), line1, size=13)
        set_cell_text(t1.cell(4, 3), "информационные" + line2, size=13)
    else:
        set_cell_text(t1.cell(3, 3), direction, size=13)
        set_cell_text(t1.cell(4, 3), "", size=13)
    set_cell_text(t1.cell(6, 3), teacher_position, size=13)
    set_cell_text(t1.cell(8, 3), teacher_name, size=13)
    set_cell_text(t1.cell(10, 3), completed, size=13)

    # Убираем подсказки шаблона.
    for row in (1, 5, 7, 9, 11, 13):
        set_cell_text(t1.cell(row, 3), "", size=13)

    # Проверяем, что шаблонные значения не остались.
    all_text = "\n".join(p.text for p in doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                all_text += "\n" + cell.text
    for forbidden in ("Иванова", "Ивана Ивановича", "ФИТ-241", "фамилия, имя, отчество полностью",
                      "дата, подпись студента", "дата, подпись руководителя", "код, наименование",
                      "должность, ученая степень, звание", "фамилия, инициалы"):
        if forbidden in all_text:
            raise ReportError(f"титул: осталась шаблонная строка {forbidden!r}")

    hide_from_toc(doc)


def add_body_section(doc) -> object:
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(1.5)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    # Шаблон имеет отдельный колонтитул первой страницы. В основной
    # секции он не нужен: иначе на странице реферата появляются два номера.
    section.different_first_page_header_footer = False
    header = section.header
    header.is_linked_to_previous = False
    for p in list(header.paragraphs):
        p._element.getparent().remove(p._element)
    header.add_paragraph()
    footer = section.footer
    footer.is_linked_to_previous = False
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)
    p = footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.0
    add_page_field(p)
    for run in p.runs:
        set_run_font(run, FONT_SERIF, 14)
    # Нумерация начинается со 2.
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:start"), "2")
    return section


def set_update_fields(doc) -> None:
    settings = doc.settings.element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")


def placeholder_image(path: Path, caption: str, source_name: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1440, 900), "#f7f7f7")
    draw = ImageDraw.Draw(img)
    for x in range(0, 1440, 24):
        draw.line((x, 0, x, 18), fill="#888888", width=3)
        draw.line((x, 882, x, 900), fill="#888888", width=3)
    for y in range(0, 900, 24):
        draw.line((0, y, 18, y), fill="#888888", width=3)
        draw.line((1422, y, 1440, y), fill="#888888", width=3)
    font_path = Path.home() / "Library/Fonts/LiberationSans-Regular.ttf"
    bold_path = Path.home() / "Library/Fonts/LiberationSans-Bold.ttf"
    try:
        font_big = ImageFont.truetype(str(bold_path), 54)
        font = ImageFont.truetype(str(font_path), 34)
        font_small = ImageFont.truetype(str(font_path), 26)
    except OSError:
        font_big = font = font_small = ImageFont.load_default()
    draw.text((720, 330), "МЕСТО ДЛЯ СКРИНШОТА", font=font_big, fill="#333333", anchor="mm")
    draw.text((720, 430), source_name, font=font, fill="#333333", anchor="mm")
    draw.text((720, 500), caption, font=font_small, fill="#555555", anchor="mm")
    draw.text((720, 610), "Файл будет добавлен студентом", font=font_small, fill="#777777", anchor="mm")
    img.save(path, "PNG")
    return path


def image_size_cm(path: Path) -> tuple[float, float]:
    with Image.open(path) as im:
        w, h = im.size
    width = FIG_WIDTH_CM
    height = width * h / w
    if height > MAX_FIG_HEIGHT_CM:
        height = MAX_FIG_HEIGHT_CM
        width = height * w / h
    return width, height


def add_figure(doc, number: int, caption: str, rel_path: str, draft: bool) -> None:
    path = (ROOT / rel_path).resolve()
    if not path.exists():
        if not draft:
            raise ReportError(f"рисунок {number}: файл не найден: {path}")
        path = placeholder_image(ROOT / "build" / "placeholders" / (Path(rel_path).stem + ".png"),
                                 caption, Path(rel_path).name)
    add_empty(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.keep_with_next = True
    width, height = image_size_cm(path)
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width), height=Cm(height))
    cap = doc.add_paragraph(style="FigureCaption")
    add_inline(cap, f"Рисунок {number} – {caption}")
    add_empty(doc)


def add_table(doc, number: int, caption: str, rows: list[list[str]]) -> None:
    if not rows:
        raise ReportError(f"таблица {number}: пустая таблица")
    cols = len(rows[0])
    if any(len(r) != cols for r in rows):
        raise ReportError(f"таблица {number}: разное число столбцов")
    add_empty(doc)
    cap = doc.add_paragraph(style="TableCaption")
    add_inline(cap, f"Таблица {number} – {caption}")
    table = doc.add_table(rows=len(rows), cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_table_borders(table)
    set_table_width(table)
    set_cell_margins(table)
    for r_idx, row in enumerate(rows):
        tr = table.rows[r_idx]
        prevent_row_split(tr)
        if r_idx == 0:
            set_repeat_table_header(tr)
        for c_idx, text in enumerate(row):
            cell = tr.cells[c_idx]
            cell.width = Cm(BODY_WIDTH_CM / cols)
            cell.text = ""
            p = cell.paragraphs[0]
            p.style = doc.styles["TableHeader" if r_idx == 0 else "TableText"]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_inline(p, text, size=12, base_bold=(r_idx == 0))
    add_empty(doc)


def add_code_block(doc, text: str) -> None:
    add_empty(doc)
    for line in text.splitlines():
        wrapped = textwrap.wrap(
            line,
            width=80,
            replace_whitespace=False,
            drop_whitespace=False,
            subsequent_indent="    ",
        ) or [""]
        for part in wrapped:
            p = doc.add_paragraph(style="Code")
            run = p.add_run(part.rstrip())
            set_run_font(run, FONT_MONO, 11, bold=False)
    add_empty(doc)


def add_listing(doc, key: str, rel_path: str) -> None:
    path = (PROJECT_ROOT / rel_path).resolve()
    if not path.exists():
        raise ReportError(f"листинг {key}: файл не найден: {path}")
    p = doc.add_paragraph(style="ListingHeading")
    add_inline(p, f"{key} Файл {rel_path}", base_bold=True)
    add_code_block(doc, path.read_text(encoding="utf-8").rstrip("\n"))


def parse_pipe_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= {"-", ":"} for c in cells):
            continue
        rows.append(cells)
    return rows


def read_report(path: Path) -> str:
    if not path.exists():
        raise ReportError(f"не найден report.md: {path}")
    return path.read_text(encoding="utf-8")


def build(args: argparse.Namespace) -> None:
    meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    sources = parse_sources(Path(args.sources))
    text = read_report(Path(args.source))
    toc_pages: dict[str, int] = {}
    if args.toc_pages:
        raw_pages = json.loads(Path(args.toc_pages).read_text(encoding="utf-8"))
        toc_pages = {str(k): int(v) for k, v in raw_pages.items()}

    figures, tables = collect_numbering(text)
    source_numbers = {s.key: i for i, s in enumerate(sources, start=1)}
    global _FIGURES, _TABLES, _SOURCES
    _FIGURES, _TABLES, _SOURCES = figures, tables, source_numbers
    cited = set(re.findall(r"\[\[REF:([^\]]+)\]\]", text))
    unknown = sorted(cited - set(source_numbers))
    if unknown:
        raise ReportError(f"неизвестные ключи источников: {unknown}")
    uncited = sorted(set(source_numbers) - cited)
    if uncited:
        raise ReportError(f"источники без ссылок в тексте: {uncited}")

    if not args.draft:
        if not meta.get("student", {}).get("name_genitive", "").strip():
            raise ReportError("финальная сборка: не заполнено ФИО студента")
        if any(v <= 0 for v in meta.get("counts", {}).values()):
            raise ReportError("финальная сборка: counts должны быть заполнены после проверки PDF")
        missing = []
        for m in FIG_MARKER_RE.finditer(text):
            if not (ROOT / m.group(3)).resolve().exists():
                missing.append(m.group(3))
        if missing:
            raise ReportError("финальная сборка: отсутствуют рисунки: " + ", ".join(missing))

    template = ROOT / "templates" / "title.docx"
    if not template.exists():
        raise ReportError(f"не найден шаблон титула: {template}")
    doc = Document(str(template))
    build_styles(doc)
    replace_title(doc, meta, args.draft)
    add_body_section(doc)
    set_update_fields(doc)

    lines = text.splitlines()
    i = 0
    first_heading = True
    appendix_note = 0
    heading_stack: list[str] = []
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            add_code_block(doc, "\n".join(code_lines))
            continue
        if stripped.startswith("# "):
            title = stripped[2:].strip()
            is_section = bool(re.match(r"^\d+\s", title))
            if is_section:
                add_empty(doc)
                p = doc.add_paragraph(style="SectionHeading")
                add_inline(p, title, base_bold=True)
                set_outline_level(p, 0)
                add_empty(doc)
                heading_stack = [title]
            else:
                p = doc.add_paragraph(style="StructHeading")
                add_inline(p, title)
                if first_heading:
                    p.paragraph_format.page_break_before = False
                first_heading = False
                if title in {"РЕФЕРАТ", "СОДЕРЖАНИЕ"}:
                    set_outline_level(p, 9)
                else:
                    set_outline_level(p, 0)
                add_empty(doc)
                heading_stack = [title]
                appendix_note = 2 if title.startswith("ПРИЛОЖЕНИЕ") else 0
            i += 1
            continue
        if stripped.startswith("## "):
            title = stripped[3:].strip()
            ensure_empty(doc)
            p = doc.add_paragraph(style="SubsectionHeading")
            add_inline(p, title, base_bold=True)
            set_outline_level(p, 1)
            add_empty(doc)
            heading_stack = heading_stack[:1] + [title]
            i += 1
            continue
        if stripped.startswith("### "):
            title = stripped[4:].strip()
            ensure_empty(doc)
            p = doc.add_paragraph(style="PointHeading")
            add_inline(p, title)
            set_outline_level(p, 2)
            add_empty(doc)
            heading_stack = heading_stack[:2] + [title]
            i += 1
            continue
        if stripped.startswith("[[FIGURE:"):
            m = FIG_MARKER_RE.fullmatch(stripped)
            if not m:
                raise ReportError(f"неверный маркер рисунка: {stripped}")
            key, caption, rel_path = m.groups()
            if key not in figures:
                raise ReportError(f"неизвестный ключ рисунка: {key}")
            add_figure(doc, figures[key], caption, rel_path, args.draft)
            i += 1
            continue
        if stripped.startswith("[[TABLE:"):
            m = TABLE_MARKER_RE.fullmatch(stripped)
            if not m:
                raise ReportError(f"неверный маркер таблицы: {stripped}")
            key, caption = m.groups()
            if key not in tables:
                raise ReportError(f"неизвестный ключ таблицы: {key}")
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            add_table(doc, tables[key], caption, parse_pipe_table(table_lines))
            continue
        if stripped == "[[SOURCES]]":
            for num, source in enumerate(sources, start=1):
                p = doc.add_paragraph(style="Body")
                p.paragraph_format.first_line_indent = Cm(1.25)
                add_inline(p, f"{num} {source.description}")
            i += 1
            continue
        if stripped == "[[COUNTS]]":
            counts = meta.get("counts", {})
            pages = int(counts.get("pages", 0))
            fig_count = len(figures)
            tab_count = len(tables)
            src_count = len(sources)
            p = doc.add_paragraph(style="Body")
            add_inline(p, f"Отчет {pages} с., {fig_count} рис., {tab_count} табл., {src_count} источн.")
            i += 1
            continue
        if stripped == "[[TOC]]":
            add_toc_entries(doc, collect_toc_entries(text), toc_pages)
            i += 1
            continue
        if stripped == "[[PAGEBREAK]]":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            i += 1
            continue
        if stripped.startswith("[[LISTING:"):
            m = re.fullmatch(r"\[\[LISTING:([^|\]]+)\|([^\]]+)\]\]", stripped)
            if not m:
                raise ReportError(f"неверный маркер листинга: {stripped}")
            add_listing(doc, m.group(1), m.group(2))
            i += 1
            continue
        if stripped.startswith("[[FRAGMENT:"):
            m = re.fullmatch(r"\[\[FRAGMENT:([^|\]]+)\|([^\]]+)\]\]", stripped)
            if not m:
                raise ReportError(f"неверный маркер фрагмента: {stripped}")
            add_listing(doc, m.group(1), m.group(2))
            i += 1
            continue
        if stripped.startswith("[["):
            # Неизвестный маркер — лучше остановиться, чем оставить его в DOCX.
            raise ReportError(f"неизвестный маркер: {stripped}")
        # Обычный абзац или элемент списка.
        style = "Body"
        align = None
        if appendix_note > 0 and not stripped.startswith(("1)", "2)", "3)", "4)", "5)", "а)", "б)", "в)")):
            style = "AppendixNote"
            appendix_note -= 1
        p = doc.add_paragraph(style=style)
        if align is not None:
            p.alignment = align
        add_inline(p, stripped)
        i += 1

    # Номера рисунков и таблиц должны быть использованы в ссылках.
    used_figs = set(re.findall(r"\[\[FIGREF:([^\]]+)\]\]", text))
    used_tabs = set(re.findall(r"\[\[TABREF:([^\]]+)\]\]", text))
    unknown_figs = sorted(used_figs - set(figures))
    unknown_tabs = sorted(used_tabs - set(tables))
    if unknown_figs:
        raise ReportError(f"неизвестные ссылки на рисунки: {unknown_figs}")
    if unknown_tabs:
        raise ReportError(f"неизвестные ссылки на таблицы: {unknown_tabs}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print(f"Собрано: {out}")
    print(f"Рисунков: {len(figures)}, таблиц: {len(tables)}, источников: {len(sources)}")
    if args.draft:
        print("Режим черновика: отсутствующие скриншоты заменены местами.")


def main() -> int:
    args = parse_args()
    try:
        build(args)
    except ReportError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
