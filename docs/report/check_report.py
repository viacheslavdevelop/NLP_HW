#!/usr/bin/env python3
"""Формальная проверка собранного отчёта MiniWiki.

Скрипт открывает DOCX, при наличии PDF проверяет его, формирует
qa_report.md и возвращает:
  0 – ошибок нет (предупреждения допустимы);
  1 – есть ошибки;
  2 – не удалось открыть файл или разобрать аргументы.

Проверки соответствуют F-01…F-40 из docs/REPORT_PLAN.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parents[1]
FONT_SERIF = "Liberation Serif"
FONT_MONO = "DejaVu Sans"
BODY_WIDTH_CM = 16.5
CM_TOLERANCE = 0.05
SIZE_TOLERANCE = 0.1

STRUCTURAL_ORDER = [
    "РЕФЕРАТ",
    "СОДЕРЖАНИЕ",
    "ПЕРЕЧЕНЬ СОКРАЩЕНИЙ",
    "ВВЕДЕНИЕ",
    "1 ",
    "2 ",
    "3 ",
    "4 ",
    "ЗАКЛЮЧЕНИЕ",
    "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ",
    "ПРИЛОЖЕНИЕ А",
    "ПРИЛОЖЕНИЕ Б",
]

ABBREVIATIONS = {
    "API",
    "CSRF",
    "MVP",
    "ORM",
    "RBAC",
    "REST",
    "SQL",
    "URL",
    "XSS",
    "ZIP",
}

KNOWN_ABBREVIATIONS = {
    "API",
    "CSRF",
    "MVP",
    "ORM",
    "RBAC",
    "REST",
    "SQL",
    "URL",
    "XSS",
    "ZIP",
    "PDF",
    "DOCX",
    "HTML",
    "HTTP",
    "JSON",
    "YAML",
    "PNG",
    "CDN",
    "CSS",
    "JS",
}

# Термины, которые по правилам должны быть курсивом. Продукты и имена
# файлов сюда не входят: MiniWiki, GigaIDE, GigaCode, Wiki.js.
ITALIC_TERMS = [
    "harness",
    "skill",
    "skills",
    "prompt",
    "context",
    "workflow",
    "checks",
    "front matter",
    "human gates",
    "session handoff",
    "blockers",
    "reader",
    "editor",
    "admin",
    "OpenAPI",
    "Markdown",
    "Docker",
    "FastAPI",
    "Python",
    "SQLite",
    "Jinja2",
    "pytest",
    "ruff",
]

COLLOQUIAL = [
    "просто",
    "вообще",
    "круто",
    "удобно",
    "очень",
    "весьма",
    "немного",
    "кстати",
    "вот",
    "как бы",
]


@dataclass
class Issue:
    check_id: str
    level: str
    message: str
    where: str = ""


@dataclass
class Source:
    key: str
    description: str
    url: str
    accessed: str
    sections: str


def style_chain(style):
    seen = set()
    while style is not None and id(style) not in seen:
        seen.add(id(style))
        yield style
        style = style.base_style


def style_value(style, attr):
    for item in style_chain(style):
        value = getattr(item.font, attr)
        if value is not None:
            return value
    return None


def run_value(run, attr):
    value = getattr(run.font, attr)
    if value is not None:
        return value
    return style_value(run._parent.style, attr)


def run_font_name(run):
    for item in [run.font.name]:
        if item:
            return item
    for style in style_chain(run._parent.style):
        name = style.font.name
        if name:
            return name
        rpr = style.element.rPr
        if rpr is not None:
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is not None:
                for attr in ("w:ascii", "w:hAnsi"):
                    value = rfonts.get(qn(attr))
                    if value:
                        return value
    return None


def run_size_pt(run):
    value = run.font.size
    if value is None:
        for style in style_chain(run._parent.style):
            value = style.font.size
            if value is not None:
                break
    return value.pt if value is not None else None


def paragraph_attr(paragraph, attr):
    value = getattr(paragraph.paragraph_format, attr)
    if value is not None:
        return value
    for style in style_chain(paragraph.style):
        value = getattr(style.paragraph_format, attr)
        if value is not None:
            return value
    return None


def cm(value):
    return round(value.cm, 2) if value is not None else None


def has_drawing(paragraph: Paragraph) -> bool:
    return bool(paragraph._p.findall(".//" + qn("w:drawing")))


def is_empty_paragraph(paragraph: Paragraph) -> bool:
    return not paragraph.text.strip() and not has_drawing(paragraph)


def table_text(table: Table) -> str:
    return "\n".join(cell.text for row in table.rows for cell in row.cells)


def parse_sources(path: Path) -> list[Source]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == "## Реестр":
            start = i + 1
            break
    if start is None:
        raise ValueError("SOURCES.md: не найден раздел '## Реестр'")
    sources = []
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
        sources.append(Source(*cells))
    if not sources:
        raise ValueError("SOURCES.md: реестр пуст")
    return sources


class Checker:
    def __init__(self, docx: Path, meta_path: Path, sources_path: Path,
                 pdf: Path | None, draft: bool):
        self.docx = docx
        self.meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.sources = parse_sources(sources_path)
        self.pdf = pdf
        self.draft = draft
        self.issues: list[Issue] = []
        self.checks_run = 0
        self.doc = Document(str(docx))

        children = list(self.doc.element.body.iterchildren())
        self.section_break = None
        for i, child in enumerate(children):
            if child.tag == qn("w:p"):
                ppr = child.find(qn("w:pPr"))
                if ppr is not None and ppr.find(qn("w:sectPr")) is not None:
                    self.section_break = i
                    break

        self.blocks: list[tuple[str, object]] = []
        for child in children:
            if child.tag == qn("w:p"):
                self.blocks.append(("p", Paragraph(child, self.doc)))
            elif child.tag == qn("w:tbl"):
                self.blocks.append(("table", Table(child, self.doc)))

        self.body_blocks = self.blocks[self.section_break + 1:] if self.section_break is not None else self.blocks
        self.title_blocks = self.blocks[: self.section_break + 1] if self.section_break is not None else []

        self.body_paragraphs = [obj for kind, obj in self.body_blocks if kind == "p"]
        self.body_tables = [obj for kind, obj in self.body_blocks if kind == "table"]
        self.headings = [
            (p.style.name, p.text.strip(), idx)
            for idx, (kind, p) in enumerate(self.body_blocks)
            if kind == "p" and p.style.name in {
                "StructHeading", "SectionHeading", "SubsectionHeading", "PointHeading"
            } and p.text.strip()
        ]
        self.figure_captions = [
            (idx, p) for idx, (kind, p) in enumerate(self.body_blocks)
            if kind == "p" and p.style.name == "FigureCaption" and p.text.strip()
        ]
        self.table_captions = [
            (idx, p) for idx, (kind, p) in enumerate(self.body_blocks)
            if kind == "p" and p.style.name == "TableCaption" and p.text.strip()
        ]

    # ---------- служебное ----------

    def add(self, check_id: str, level: str, message: str, where: str = "") -> None:
        self.issues.append(Issue(check_id, level, message, where))

    def error(self, check_id: str, message: str, where: str = "") -> None:
        self.add(check_id, "error", message, where)

    def warning(self, check_id: str, message: str, where: str = "") -> None:
        self.add(check_id, "warning", message, where)

    def begin(self) -> None:
        self.checks_run += 1

    def text_between(self, start: str, end: str | None = None) -> str:
        result = []
        active = False
        for kind, obj in self.body_blocks:
            if kind == "p" and obj.style.name == "StructHeading":
                text = obj.text.strip()
                if text == start:
                    active = True
                    continue
                if active and end and text == end:
                    break
            if active:
                if kind == "p":
                    result.append(obj.text)
                else:
                    result.append(table_text(obj))
        return "\n".join(result)

    def body_text(self, include_tables: bool = False) -> str:
        parts = [p.text for p in self.body_paragraphs if p.style.name != "Code"]
        if include_tables:
            parts.extend(table_text(t) for t in self.body_tables)
        return "\n".join(parts)

    def all_text(self, include_tables: bool = True) -> str:
        parts = [p.text for p in self.doc.paragraphs]
        if include_tables:
            parts.extend(table_text(t) for t in self.doc.tables)
        return "\n".join(parts)

    # ---------- F-01…F-09: страница, поля, основной текст ----------

    def check_page_and_margins(self) -> None:
        self.begin()
        sections = self.doc.sections
        if len(sections) < 2:
            self.error("F-01", "документ должен содержать минимум две секции: титул и основной текст")
            return
        for i, section in enumerate(sections):
            w, h = section.page_width.cm, section.page_height.cm
            if abs(w - 21.0) > 0.05 or abs(h - 29.7) > 0.05:
                self.error("F-01", f"секция {i + 1}: размер {w:.2f}×{h:.2f} см, ожидается A4 21×29,7", f"секция {i + 1}")

        title = sections[0]
        expected_title = (1.83, 1.5, 2.0, 2.0)
        actual_title = (title.top_margin.cm, title.right_margin.cm, title.bottom_margin.cm, title.left_margin.cm)
        if any(abs(a - b) > CM_TOLERANCE for a, b in zip(actual_title, expected_title)):
            self.error(
                "F-03",
                "поля титула " + "/".join(f"{v:.2f}" for v in actual_title) +
                ", ожидается 1,83/1,5/2/2",
                "секция 1",
            )

        body = sections[1]
        expected_body = (2.0, 1.5, 2.0, 3.0)
        actual_body = (body.top_margin.cm, body.right_margin.cm, body.bottom_margin.cm, body.left_margin.cm)
        if any(abs(a - b) > CM_TOLERANCE for a, b in zip(actual_body, expected_body)):
            self.error(
                "F-02",
                "поля основного текста " + "/".join(f"{v:.2f}" for v in actual_body) +
                ", ожидается 2/1,5/2/3",
                "секция 2",
            )

        self.check_body_style()
        self.check_body_paragraphs()

    def check_body_style(self) -> None:
        style = self.doc.styles["Body"]
        name = style.font.name
        size = style.font.size.pt if style.font.size else None
        first = style.paragraph_format.first_line_indent.cm if style.paragraph_format.first_line_indent else None
        line = style.paragraph_format.line_spacing
        align = style.paragraph_format.alignment
        if name != FONT_SERIF:
            self.error("F-04", f"стиль Body: шрифт {name!r}, ожидается {FONT_SERIF!r}", "стиль Body")
        if size is None or abs(size - 14) > SIZE_TOLERANCE:
            self.error("F-05", f"стиль Body: размер {size}, ожидается 14 пт", "стиль Body")
        if line is None or abs(line - 1.5) > 0.01:
            self.error("F-06", f"стиль Body: интервал {line}, ожидается 1,5", "стиль Body")
        if first is None or abs(first - 1.25) > 0.02:
            self.error("F-07", f"стиль Body: отступ {first}, ожидается 1,25 см", "стиль Body")
        if align != WD_ALIGN_PARAGRAPH.JUSTIFY:
            self.error("F-08", "стиль Body: выравнивание не по ширине", "стиль Body")

    def check_body_paragraphs(self) -> None:
        for p in self.body_paragraphs:
            if p.style.name != "Body" or not p.text.strip():
                continue
            where = p.text[:60]
            if "\t" in p.text or p._p.findall(".//" + qn("w:tab")):
                self.error("F-09", "в абзаце есть табуляция", where)
            for run in p.runs:
                if not run.text.strip():
                    continue
                font = run_font_name(run)
                size = run_size_pt(run)
                if font == FONT_MONO and size is not None and abs(size - 11) <= SIZE_TOLERANCE:
                    continue  # встроенный код
                if font != FONT_SERIF:
                    self.error("F-04", f"шрифт {font!r}, ожидается {FONT_SERIF!r}", where)
                if size is None or abs(size - 14) > SIZE_TOLERANCE:
                    self.error("F-05", f"размер {size}, ожидается 14 пт", where)
            line = paragraph_attr(p, "line_spacing")
            if line is None or abs(line - 1.5) > 0.01:
                self.error("F-06", f"интервал {line}, ожидается 1,5", where)
            first = paragraph_attr(p, "first_line_indent")
            first_cm = first.cm if first is not None else 0
            if abs(first_cm - 1.25) > 0.02:
                self.error("F-07", f"отступ {first_cm:.2f} см, ожидается 1,25", where)
            align = paragraph_attr(p, "alignment")
            if align != WD_ALIGN_PARAGRAPH.JUSTIFY:
                self.error("F-08", "выравнивание не по ширине", where)

    # ---------- F-10…F-13: заголовки ----------

    def check_headings(self) -> None:
        self.begin()
        for style, text, _ in self.headings:
            if style == "StructHeading":
                if text != text.upper():
                    self.error("F-10", f"структурный заголовок не в верхнем регистре: {text!r}", text)
                bold = style_value(self.doc.styles[style], "bold")
                if bold:
                    self.error("F-10", "структурный заголовок выделен полужирным", text)
                p = next(p for p in self.body_paragraphs if p.text.strip() == text and p.style.name == style)
                if paragraph_attr(p, "alignment") != WD_ALIGN_PARAGRAPH.CENTER:
                    self.error("F-10", "структурный заголовок не по центру", text)
                first = paragraph_attr(p, "first_line_indent")
                if first is not None and abs(first.cm) > 0.01:
                    self.error("F-10", "у структурного заголовка есть абзацный отступ", text)
            elif style == "SectionHeading":
                if not text[:1].isdigit():
                    self.error("F-11", f"раздел не начинается с номера: {text!r}", text)
                if text.endswith("."):
                    self.error("F-11", "заголовок раздела заканчивается точкой", text)
                if "Глава" in text:
                    self.error("F-11", "использовано слово «Глава»", text)
                p = next(p for p in self.body_paragraphs if p.text.strip() == text and p.style.name == style)
                if not style_value(self.doc.styles[style], "bold"):
                    self.error("F-11", "заголовок раздела не полужирный", text)
                first = paragraph_attr(p, "first_line_indent")
                if first is None or abs(first.cm - 1.25) > 0.02:
                    self.error("F-11", "у заголовка раздела отступ не 1,25 см", text)
                if not paragraph_attr(p, "page_break_before"):
                    self.error("F-11", "раздел не начинается с новой страницы", text)
            elif style == "SubsectionHeading":
                if text.endswith("."):
                    self.error("F-12", "заголовок подраздела заканчивается точкой", text)
                p = next(p for p in self.body_paragraphs if p.text.strip() == text and p.style.name == style)
                if not style_value(self.doc.styles[style], "bold"):
                    self.error("F-12", "заголовок подраздела не полужирный", text)
                first = paragraph_attr(p, "first_line_indent")
                if first is None or abs(first.cm - 1.25) > 0.02:
                    self.error("F-12", "у заголовка подраздела отступ не 1,25 см", text)
            elif style == "PointHeading":
                if text.endswith("."):
                    self.error("F-13", "заголовок пункта заканчивается точкой", text)
                p = next(p for p in self.body_paragraphs if p.text.strip() == text and p.style.name == style)
                if style_value(self.doc.styles[style], "bold"):
                    self.error("F-13", "заголовок пункта выделен полужирным", text)
                first = paragraph_attr(p, "first_line_indent")
                if first is None or abs(first.cm - 1.25) > 0.02:
                    self.error("F-13", "у заголовка пункта отступ не 1,25 см", text)

    # ---------- F-14…F-19: подписи, ссылки, пустые строки ----------

    def check_captions(self) -> None:
        self.begin()
        self.fig_numbers = []
        self.tab_numbers = []
        for idx, p in self.figure_captions:
            text = p.text.strip()
            m = re.fullmatch(r"Рисунок (\d+) – (.+)", text)
            if not m:
                self.error("F-14", f"неверная подпись рисунка: {text!r}", text)
                continue
            number = int(m.group(1))
            name = m.group(2).strip()
            self.fig_numbers.append(number)
            if name.endswith("."):
                self.error("F-14", "подпись рисунка заканчивается точкой", text)
            if name and not name[0].isupper():
                self.error("F-14", "название рисунка начинается со строчной буквы", text)
            if name.startswith("«") and name.endswith("»"):
                self.error("F-14", "название рисунка заключено в кавычки", text)
            if paragraph_attr(p, "alignment") != WD_ALIGN_PARAGRAPH.CENTER:
                self.error("F-14", "подпись рисунка не по центру", text)
            first = paragraph_attr(p, "first_line_indent")
            if first is not None and abs(first.cm) > 0.01:
                self.error("F-14", "у подписи рисунка есть абзацный отступ", text)
            self.check_figure_blank_lines(idx, text)
        for idx, p in self.table_captions:
            text = p.text.strip()
            m = re.fullmatch(r"Таблица (\d+) – (.+)", text)
            if not m:
                self.error("F-15", f"неверная подпись таблицы: {text!r}", text)
                continue
            number = int(m.group(1))
            name = m.group(2).strip()
            self.tab_numbers.append(number)
            if name.endswith("."):
                self.error("F-15", "подпись таблицы заканчивается точкой", text)
            if name and not name[0].isupper():
                self.error("F-15", "название таблицы начинается со строчной буквы", text)
            if name.startswith("«") and name.endswith("»"):
                self.error("F-15", "название таблицы заключено в кавычки", text)
            if paragraph_attr(p, "alignment") == WD_ALIGN_PARAGRAPH.CENTER:
                self.error("F-15", "подпись таблицы выровнена по центру, ожидается слева", text)
            first = paragraph_attr(p, "first_line_indent")
            if first is not None and abs(first.cm) > 0.01:
                self.error("F-15", "у подписи таблицы есть абзацный отступ", text)
            self.check_table_blank_lines(idx, text)

        for numbers, check_id, kind in (
            (self.fig_numbers, "F-18", "рисунков"),
            (self.tab_numbers, "F-18", "таблиц"),
        ):
            if numbers != list(range(1, len(numbers) + 1)):
                self.error(check_id, f"нарушена последовательная нумерация {kind}: {numbers}")

        self.check_references()

    def check_figure_blank_lines(self, idx: int, where: str) -> None:
        if idx < 2:
            self.error("F-19", "перед рисунком нет пустой строки", where)
            return
        before_image = self.body_blocks[idx - 2]
        image = self.body_blocks[idx - 1]
        after = self.body_blocks[idx + 1] if idx + 1 < len(self.body_blocks) else None
        if not (before_image[0] == "p" and is_empty_paragraph(before_image[1])):
            self.error("F-19", "перед рисунком нет пустой строки", where)
        if not (image[0] == "p" and has_drawing(image[1])):
            self.error("F-19", "подпись рисунка не следует сразу за изображением", where)
        if after is None or after[0] != "p" or not is_empty_paragraph(after[1]):
            self.error("F-19", "после подписи рисунка нет пустой строки", where)

    def check_table_blank_lines(self, idx: int, where: str) -> None:
        before = self.body_blocks[idx - 1] if idx > 0 else None
        after = self.body_blocks[idx + 1] if idx + 1 < len(self.body_blocks) else None
        after_table = self.body_blocks[idx + 2] if idx + 2 < len(self.body_blocks) else None
        if before is None or before[0] != "p" or not is_empty_paragraph(before[1]):
            self.error("F-19", "перед таблицей нет пустой строки", where)
        if after is None or after[0] != "table":
            self.error("F-19", "подпись таблицы не следует сразу за подписью", where)
        elif after_table is None or after_table[0] != "p" or not is_empty_paragraph(after_table[1]):
            self.error("F-19", "после таблицы нет пустой строки", where)

    def check_references(self) -> None:
        for kind, captions, ref_re, check_id in (
            ("рисунок", self.figure_captions, r"(?:рисунке|рисунок|рисунком)\s+(\d+)", "F-16"),
            ("таблица", self.table_captions, r"(?:таблице|таблица|таблицей)\s+(\d+)", "F-17"),
        ):
            for idx, p in captions:
                m = re.search(r"(\d+)", p.text)
                if not m:
                    continue
                number = int(m.group(1))
                before_text = "\n".join(
                    block[1].text for block in self.body_blocks[:idx]
                    if block[0] == "p" and block[1].style.name not in {"FigureCaption", "TableCaption", "Code"}
                )
                after_text = "\n".join(
                    block[1].text for block in self.body_blocks[idx + 1:]
                    if block[0] == "p" and block[1].style.name not in {"FigureCaption", "TableCaption", "Code"}
                )
                if not re.search(ref_re.replace(r"(\d+)", rf"\s*{number}\b"), before_text):
                    if re.search(ref_re.replace(r"(\d+)", rf"\s*{number}\b"), after_text):
                        self.error(check_id, f"ссылка на {kind} {number} стоит после подписи", p.text)
                    else:
                        self.error(check_id, f"нет ссылки на {kind} {number} до подписи", p.text)

    # ---------- F-20: код ----------

    def check_code(self) -> None:
        self.begin()
        code_lines = 0
        for p in self.body_paragraphs:
            if p.style.name != "Code" or not p.text.strip():
                continue
            code_lines += 1
            where = p.text[:60]
            if len(p.text) > 80:
                self.error("F-20", f"строка кода длиннее 80 символов ({len(p.text)})", where)
            if "\t" in p.text:
                self.error("F-20", "в строке кода есть табуляция", where)
            for run in p.runs:
                if not run.text.strip():
                    continue
                font = run_font_name(run)
                size = run_size_pt(run)
                if font != FONT_MONO:
                    self.error("F-20", f"шрифт кода {font!r}, ожидается {FONT_MONO!r}", where)
                if size is None or abs(size - 11) > SIZE_TOLERANCE:
                    self.error("F-20", f"размер кода {size}, ожидается 11 пт", where)
            line = paragraph_attr(p, "line_spacing")
            if line is None or abs(line - 1.0) > 0.01:
                self.error("F-20", f"интервал кода {line}, ожидается 1,0", where)
            first = paragraph_attr(p, "first_line_indent")
            if first is not None and abs(first.cm) > 0.01:
                self.error("F-20", "у строки кода есть абзацный отступ", where)
        self.code_lines = code_lines

    # ---------- F-21…F-23: типографика и плейсхолдеры ----------

    def check_typography(self) -> None:
        self.begin()
        texts = [p.text for p in self.doc.paragraphs if p.style.name != "Code"]
        texts += [table_text(t) for t in self.doc.tables]
        text = "\n".join(texts)
        if "\u2014" in text:
            self.error("F-21", "в тексте найдено длинное тире U+2014")
        if '"' in text or "'" in text:
            self.error("F-22", "в тексте найдены прямые кавычки")
        placeholders = ["[[", "]]", "МЕСТО ДЛЯ СКРИНШОТА", "TODO", "PLACEHOLDER", "Иванова",
                        "Ивана Ивановича", "ФИТ-241", "фамилия, имя, отчество полностью",
                        "дата, подпись студента", "дата, подпись руководителя"]
        for marker in placeholders:
            if marker in text:
                if marker == "МЕСТО ДЛЯ СКРИНШОТА" and self.draft:
                    self.warning("F-23", "в документе остались места под скриншоты")
                else:
                    self.error("F-23", f"в тексте найден плейсхолдер или шаблонное значение: {marker!r}")
        if "____" in text:
            if self.draft:
                self.warning("F-23", "в титуле не заполнено ФИО студента")
            else:
                self.error("F-23", "в титуле не заполнено ФИО студента")

    # ---------- F-24, F-25: источники ----------

    def source_list(self) -> list[str]:
        result = []
        active = False
        for p in self.body_paragraphs:
            if p.style.name == "StructHeading" and p.text.strip() == "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ":
                active = True
                continue
            if active and p.style.name == "StructHeading" and p.text.strip().startswith("ПРИЛОЖЕНИЕ"):
                break
            if active and p.style.name == "Body" and p.text.strip():
                result.append(p.text.strip())
        return result

    def check_sources(self) -> None:
        self.begin()
        keys = [s.key for s in self.sources]
        dupes = [k for k, n in Counter(keys).items() if n > 1]
        if dupes:
            self.error("F-24", f"повторяющиеся ключи источников: {dupes}")
        for s in self.sources:
            if not s.description.endswith("."):
                self.error("F-24", f"описание источника {s.key} не заканчивается точкой", s.key)
            if s.url:
                if not s.url.startswith(("http://", "https://")):
                    self.error("F-24", f"некорректный URL источника {s.key}: {s.url}", s.key)
                if not re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", s.accessed):
                    self.error("F-24", f"некорректная дата обращения источника {s.key}: {s.accessed}", s.key)
        electronic = sum(1 for s in self.sources if "URL:" in s.description)
        if electronic / len(self.sources) > 1 / 3:
            self.warning(
                "F-24",
                f"электронных источников {electronic} из {len(self.sources)} "
                f"({electronic / len(self.sources):.0%}); рекомендуется не более 1/3",
            )

        actual = self.source_list()
        expected = [f"{i} {s.description}" for i, s in enumerate(self.sources, start=1)]
        if len(actual) != len(expected):
            self.error("F-24", f"в списке источников {len(actual)} записей, ожидается {len(expected)}")
        for i, (got, want) in enumerate(zip(actual, expected), start=1):
            if got != want:
                self.error("F-24", f"запись {i} не совпадает с SOURCES.md", got[:80])
        for i, line in enumerate(actual, start=1):
            if not re.match(rf"^{i} \S", line):
                self.error("F-24", f"неверный маркер источника: {line[:60]!r}", line[:60])

        first_foreign = None
        for i, s in enumerate(self.sources):
            if re.match(r"^[A-Za-z]", s.description):
                first_foreign = i
                break
        if first_foreign is not None:
            if any(not re.match(r"^[A-Za-z]", s.description) for s in self.sources[first_foreign:]):
                self.error("F-24", "русские источники должны идти до иностранных")
            foreign = [s.description for s in self.sources[first_foreign:]]
            if foreign != sorted(foreign, key=str.casefold):
                self.error("F-24", "иностранные источники не упорядочены по алфавиту")
        russian = [s.description for s in self.sources[:first_foreign] if first_foreign is not None]
        if russian != sorted(russian, key=str.casefold):
            self.error("F-24", "русские источники не упорядочены по алфавиту")

        # Цитаты в тексте.
        source_section = self.text_between("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "ПРИЛОЖЕНИЕ А")
        citation_text = "\n".join(
            p.text for p in self.body_paragraphs
            if p.style.name not in {"Code"} and p.text.strip() not in actual
        )
        citations = re.findall(r"\[([0-9][0-9,\s]*)\]", citation_text)
        cited = set()
        for citation in citations:
            for part in citation.split(","):
                part = part.strip()
                if not part.isdigit():
                    self.error("F-25", f"некорректная ссылка на источник: [{citation}]")
                    continue
                number = int(part)
                cited.add(number)
                if not 1 <= number <= len(self.sources):
                    self.error("F-25", f"ссылка [{number}] вне диапазона 1..{len(self.sources)}")
        if citations:
            for citation in citations:
                if re.search(r",\S", citation):
                    self.warning("F-25", f"в ссылке [{citation}] нет пробела после запятой")
        for number in range(1, len(self.sources) + 1):
            if number not in cited:
                self.error("F-25", f"источник {number} не цитируется в тексте")
        if source_section and not citations:
            self.error("F-25", "в тексте нет ссылок на источники")
        self.citations_count = len(citations)

    # ---------- F-26: приложения ----------

    def check_appendices(self) -> None:
        self.begin()
        before = self.text_between("РЕФЕРАТ", "ПРИЛОЖЕНИЕ А")
        for letter in ("А", "Б"):
            if not re.search(rf"приложени[еяи]\s+{letter}\b", before, re.IGNORECASE):
                self.error("F-26", f"в тексте нет ссылки на приложение {letter}")

    # ---------- F-27: нумерация страниц ----------

    def field_text(self, paragraph: Paragraph) -> str:
        return "".join(node.text or "" for node in paragraph._p.findall(".//" + qn("w:instrText")))

    def check_page_numbers(self) -> None:
        self.begin()
        sections = self.doc.sections
        if len(sections) < 2:
            self.error("F-27", "нет второй секции для нумерации страниц")
            return
        title_footer = "\n".join(p.text for p in sections[0].footer.paragraphs)
        body_footer = "\n".join(p.text for p in sections[1].footer.paragraphs)
        title_fields = "\n".join(self.field_text(p) for p in sections[0].footer.paragraphs)
        body_fields = "\n".join(self.field_text(p) for p in sections[1].footer.paragraphs)
        if not re.search(r"\bPAGE\b", body_fields):
            self.error("F-27", "в нижнем колонтитуле основного текста нет поля PAGE")
        if re.search(r"\bPAGE\b", title_fields):
            self.error("F-27", "на титульном листе есть номер страницы")
        if "Омск 2026" not in title_footer:
            self.error("F-27", "в нижнем колонтитуле титула нет «Омск 2026»")
        if body_footer.strip() and not re.search(r"\bPAGE\b", body_fields):
            self.error("F-27", "в нижнем колонтитуле основного текста нет поля PAGE")
        pg = sections[1]._sectPr.find(qn("w:pgNumType"))
        if pg is None or pg.get(qn("w:start")) != "2":
            self.error("F-27", "во второй секции не задан старт нумерации 2")
        for p in sections[1].footer.paragraphs:
            if p.text.strip() or self.field_text(p):
                if paragraph_attr(p, "alignment") != WD_ALIGN_PARAGRAPH.CENTER:
                    self.error("F-27", "нижний колонтитул не по центру")
                for run in p.runs:
                    if run.text.strip():
                        if run_font_name(run) != FONT_SERIF:
                            self.error("F-27", f"шрифт колонтитула {run_font_name(run)!r}")
                        size = run_size_pt(run)
                        if size is None or abs(size - 14) > SIZE_TOLERANCE:
                            self.error("F-27", f"размер колонтитула {size}, ожидается 14 пт")

    # ---------- F-28: содержание ----------

    def check_toc(self) -> None:
        self.begin()
        fields = []
        for p in self.body_paragraphs:
            instr = self.field_text(p)
            if "TOC" in instr:
                fields.append(p)
        if not fields:
            self.error("F-28", "в документе нет поля TOC")
            return
        text = "\n".join(p.text for p in fields).strip()
        if not text or "обновляется" in text or "F9" in text:
            if self.draft:
                self.warning("F-28", "TOC не обновлён: поле содержит текст-заглушку")
            else:
                self.error("F-28", "TOC не обновлён: поле содержит текст-заглушку")
            return
        toc_paragraphs = [p for p in self.doc.paragraphs if p.style.name in {"TOC1", "TOC2", "TOC3"} and p.text.strip()]
        toc_text = "\n".join(p.text for p in toc_paragraphs)
        if not toc_text:
            self.warning("F-28", "результат TOC пуст")
            return
        for required in ("ВВЕДЕНИЕ", "ЗАКЛЮЧЕНИЕ", "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "ПРИЛОЖЕНИЕ А", "ПРИЛОЖЕНИЕ Б"):
            if required not in toc_text:
                self.error("F-28", f"в TOC нет раздела {required}")
        for section in ("1 ", "2 ", "3 ", "4 "):
            if not re.search(rf"^{re.escape(section)}", toc_text, re.MULTILINE):
                self.error("F-28", f"в TOC нет раздела {section.strip()}")
        if "РЕФЕРАТ" in toc_text or "СОДЕРЖАНИЕ" in toc_text:
            self.error("F-28", "в TOC попали РЕФЕРАТ или СОДЕРЖАНИЕ")
        if re.search(r"\s0\s*$", toc_text, re.MULTILINE):
            self.error("F-28", "в TOC есть нулевые номера страниц")

    # ---------- F-29: counts ----------

    def check_counts(self) -> None:
        self.begin()
        abstract = self.text_between("РЕФЕРАТ", "СОДЕРЖАНИЕ")
        m = re.search(
            r"Отчет\s+(\d+)\s+с\.,\s+(\d+)\s+рис\.,\s+(\d+)\s+табл\.,\s+(\d+)\s+источн\.",
            abstract,
        )
        if not m:
            self.error("F-29", "в реферате нет строки «Отчет N с., M рис., K табл., L источн.»")
            return
        pages, figures, tables, sources = (int(x) for x in m.groups())
        actual_figures = len(self.figure_captions)
        actual_tables = len(self.table_captions)
        actual_sources = len(self.sources)
        if figures != actual_figures:
            self.error("F-29", f"в реферате {figures} рисунков, фактически {actual_figures}")
        if tables != actual_tables:
            self.error("F-29", f"в реферате {tables} таблиц, фактически {actual_tables}")
        if sources != actual_sources:
            self.error("F-29", f"в реферате {sources} источников, фактически {actual_sources}")
        meta_counts = self.meta.get("counts", {})
        if pages == 0:
            if self.draft:
                self.warning("F-29", "число страниц в реферате не заполнено (0)")
            else:
                self.error("F-29", "число страниц в реферате не заполнено (0)")
        if meta_counts.get("pages", 0) and pages != meta_counts["pages"]:
            self.error("F-29", f"страниц в реферате {pages}, в meta {meta_counts['pages']}")
        for key, value in (("figures", figures), ("tables", tables), ("sources", sources)):
            if meta_counts.get(key, 0) and meta_counts[key] != value:
                self.error("F-29", f"{key} в реферате {value}, в meta {meta_counts[key]}")

        keywords = None
        for p in self.body_paragraphs:
            if p.text.strip().startswith("Ключевые слова:"):
                keywords = p.text.split(":", 1)[1].strip()
                break
        if not keywords:
            self.error("F-29", "в реферате нет строки ключевых слов")
        else:
            words = [w.strip() for w in keywords.split(",") if w.strip()]
            if not 8 <= len(words) <= 12:
                self.error("F-29", f"ключевых слов {len(words)}, ожидается 8–12")
            if any(w != w.upper() for w in words):
                self.error("F-29", "ключевые слова должны быть прописными")
            if keywords.endswith("."):
                self.error("F-29", "строка ключевых слов заканчивается точкой")

    # ---------- F-30, F-31, F-34: PDF ----------

    def check_pdf(self) -> None:
        self.begin()
        pages_meta = self.meta.get("counts", {}).get("pages", 0)
        if self.pdf is None or not self.pdf.exists():
            if self.draft or not pages_meta:
                self.warning("F-30", "PDF не передан или не найден; проверка страниц и шрифтов не выполнена")
            else:
                self.error("F-30", "PDF не найден, хотя counts.pages заполнен")
            return
        try:
            from pypdf import PdfReader
        except ImportError:
            self.warning("F-30", "pypdf не установлен; проверка PDF не выполнена")
            return
        try:
            reader = PdfReader(str(self.pdf))
        except Exception as exc:  # noqa: BLE001
            self.error("F-30", f"не удалось открыть PDF: {exc}")
            return
        count = len(reader.pages)
        if pages_meta and count != pages_meta:
            self.error("F-30", f"в PDF {count} страниц, в meta {pages_meta}")
        if count < len(STRUCTURAL_ORDER):
            self.error("F-30", f"в PDF {count} страниц, меньше числа структурных единиц")
        fonts = set()
        empty_pages = []
        for i, page in enumerate(reader.pages, start=1):
            try:
                resources = page.get("/Resources")
                if resources:
                    font_dict = resources.get("/Font")
                    if font_dict:
                        for font in font_dict.values():
                            font_obj = font.get_object()
                            base = str(font_obj.get("/BaseFont", ""))
                            if base:
                                fonts.add(base)
                            descriptor = font_obj.get("/FontDescriptor")
                            if descriptor:
                                descriptor = descriptor.get_object()
                                if not any(k in descriptor for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                                    self.warning("F-31", f"шрифт {base} без встроенного файла", f"страница {i}")
                text = (page.extract_text() or "").strip()
                if len(text) <= 1:
                    empty_pages.append(i)
            except Exception:  # noqa: BLE001, S112
                continue
        if not any("LiberationSerif" in f for f in fonts):
            self.error("F-31", "в PDF не найден шрифт LiberationSerif")
        if not any("DejaVuSans" in f for f in fonts):
            self.error("F-31", "в PDF не найден шрифт DejaVuSans")
        if empty_pages:
            self.warning("F-34", f"пустые или почти пустые страницы PDF: {empty_pages}")
        self.pdf_pages = count

    # ---------- F-32, F-33: таблицы и рисунки ----------

    def check_widths(self) -> None:
        self.begin()
        for i, table in enumerate(self.body_tables, start=1):
            tbl_w = table._tbl.tblPr.find(qn("w:tblW"))
            width = None
            if tbl_w is not None and tbl_w.get(qn("w:type")) == "dxa":
                width = int(tbl_w.get(qn("w:w"))) / 567
            if width is None:
                grid = table._tbl.tblGrid
                if grid is not None:
                    width = sum(int(col.get(qn("w:w"))) for col in grid.findall(qn("w:gridCol"))) / 567
            if width is not None and width > BODY_WIDTH_CM + CM_TOLERANCE:
                self.error("F-32", f"таблица {i} шире полей: {width:.2f} см")
            header = table.rows[0]._tr.trPr
            if header is None or header.find(qn("w:tblHeader")) is None:
                self.error("F-32", f"таблица {i}: шапка не повторяется")
            bad_sizes = set()
            bad_fonts = set()
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        for run in p.runs:
                            if not run.text.strip():
                                continue
                            font = run_font_name(run)
                            size = run_size_pt(run)
                            if font == FONT_MONO and size is not None and abs(size - 11) <= SIZE_TOLERANCE:
                                continue  # встроенный код
                            if size is None or abs(size - 12) > SIZE_TOLERANCE:
                                bad_sizes.add(size)
                            if font != FONT_SERIF:
                                bad_fonts.add(font)
            for size in sorted(bad_sizes, key=str):
                self.error("F-32", f"таблица {i}: размер текста {size}, ожидается 12 пт")
            for font in sorted(bad_fonts, key=str):
                self.error("F-32", f"таблица {i}: шрифт {font!r}")
        for i, shape in enumerate(self.doc.inline_shapes, start=1):
            if shape.width.cm > BODY_WIDTH_CM + CM_TOLERANCE:
                self.error("F-33", f"рисунок {i} шире 16,5 см: {shape.width.cm:.2f} см")

    # ---------- F-35…F-38: предупреждения по стилю ----------

    def check_language(self) -> None:
        self.begin()
        plain = self.text_between("ВВЕДЕНИЕ", "ПРИЛОЖЕНИЕ А")
        first_person = re.compile(r"\b(я|мы|мой|моя|моё|мое|мои|наш|наша|наше|наши|мною|нами)\b", re.IGNORECASE)
        for m in first_person.finditer(plain):
            self.warning("F-37", f"первое лицо: {m.group(0)!r}", plain[max(0, m.start() - 30):m.end() + 30])
        for word in COLLOQUIAL:
            if re.search(rf"\b{re.escape(word)}\b", plain, re.IGNORECASE):
                self.warning("F-38", f"разговорная конструкция: {word!r}")

        # Аббревиатуры: проверяем только известный список, чтобы не шуметь.
        abbreviations = self.text_between("ПЕРЕЧЕНЬ СОКРАЩЕНИЙ", "ВВЕДЕНИЕ")
        for abbr in sorted(KNOWN_ABBREVIATIONS):
            if re.search(rf"\b{abbr}\b", plain) and not re.search(rf"\b{abbr}\b", abbreviations):
                self.warning("F-36", f"аббревиатура {abbr} не расшифрована в перечне")

        # Английские термины: ищем в тексте и проверяем курсив.
        term_blocks = []
        active = False
        for kind, obj in self.body_blocks:
            if kind == "p" and obj.style.name == "StructHeading":
                text = obj.text.strip()
                if text == "ВВЕДЕНИЕ":
                    active = True
                    continue
                if active and text in {"СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "ПРИЛОЖЕНИЕ А"}:
                    active = False
            if active and kind == "p" and obj.style.name in {"Body", "SubsectionHeading", "SectionHeading", "PointHeading"}:
                term_blocks.append(obj)
        for term in ITALIC_TERMS:
            pattern = re.compile(rf"(?<![\w.-]){re.escape(term)}(?![\w.-])")
            for p in term_blocks:
                if not pattern.search(p.text):
                    continue
                for run in p.runs:
                    if not pattern.search(run.text):
                        continue
                    # Встроенный код и команды не выделяются курсивом.
                    if run.font.name == FONT_MONO:
                        continue
                    if run.font.italic or (run.font.italic is None and style_value(p.style, "italic")):
                        continue
                    self.warning("F-35", f"термин {term!r} не выделен курсивом", p.text[:80])
                    break

    # ---------- F-39, F-40: структура ----------

    def check_structure(self) -> None:
        self.begin()
        headings = [
            (style, text) for style, text, _ in self.headings
            if style in {"StructHeading", "SectionHeading"}
        ]
        sections = [text for style, text in headings if style == "SectionHeading"]
        for number in ("1", "2", "3", "4"):
            if not any(text.startswith(number + " ") for text in sections):
                self.error("F-39", f"нет раздела {number}")
        titles = [text for _, text in headings]
        expected = []
        for item in STRUCTURAL_ORDER:
            if item.endswith(" "):
                expected.append(item)  # префикс раздела
            else:
                expected.append(item)
        # Сравниваем порядок: каждый следующий элемент должен встретиться после предыдущего.
        position = -1
        for item in STRUCTURAL_ORDER:
            if item.endswith(" "):
                found = next((i for i, text in enumerate(titles) if text.startswith(item)), None)
            else:
                found = next((i for i, text in enumerate(titles) if text == item), None)
            if found is None:
                self.error("F-40", f"нет структурной единицы {item.strip()!r}")
                continue
            if found < position:
                self.error("F-40", f"нарушен порядок: {item.strip()!r} стоит раньше предыдущей единицы")
            position = found
        tail = [text for text in titles if text.startswith("ПРИЛОЖЕНИЕ")]
        if tail != ["ПРИЛОЖЕНИЕ А", "ПРИЛОЖЕНИЕ Б"]:
            self.error("F-40", f"приложения должны идти в порядке А, Б: {tail}")

    # ---------- титул ----------

    def check_title(self) -> None:
        self.begin()
        text = []
        for kind, obj in self.title_blocks:
            if kind == "p":
                text.append(obj.text)
            else:
                text.append(table_text(obj))
        title_text = "\n".join(text)
        title_flat = re.sub(r"\s+", " ", title_text)
        meta = self.meta
        required = [
            meta.get("discipline", ""),
            meta.get("topic", ""),
            str(meta.get("student", {}).get("course", "")),
            str(meta.get("student", {}).get("group", "")),
            meta.get("teacher", {}).get("name", ""),
            meta.get("completed_date", ""),
        ]
        for value in required:
            if value and value not in title_text and value not in title_flat:
                self.error("F-03", f"на титуле нет значения {value!r}")
        direction = meta.get("direction", "")
        if direction:
            # Направление в шаблоне разбито на две строки, между которыми
            # повторяется метка «Направление»; убираем метки и переносы.
            direction_text = re.sub(r"Направление", " ", title_text)
            direction_text = re.sub(r"\s+", " ", direction_text)
            if direction not in direction_text:
                self.error("F-03", f"на титуле нет значения {direction!r}")
        footer_text = "\n".join(p.text for p in self.doc.sections[0].footer.paragraphs)
        if "Омск 2026" not in footer_text:
            self.error("F-03", "в нижнем колонтитуле титула нет «Омск 2026»")
        if not meta.get("student", {}).get("name_genitive", "").strip():
            if self.draft:
                self.warning("F-23", "в meta не заполнено ФИО студента")
            else:
                self.error("F-23", "в meta не заполнено ФИО студента")
        for forbidden in ("Иванова", "Ивана Ивановича", "ФИТ-241", "фамилия, имя, отчество полностью",
                          "дата, подпись студента", "дата, подпись руководителя"):
            if forbidden in title_text:
                self.error("F-23", f"на титуле осталось шаблонное значение {forbidden!r}")

    # ---------- запуск ----------

    def run(self) -> None:
        self.check_page_and_margins()
        self.check_headings()
        self.check_captions()
        self.check_code()
        self.check_typography()
        self.check_sources()
        self.check_appendices()
        self.check_page_numbers()
        self.check_toc()
        self.check_counts()
        self.check_pdf()
        self.check_widths()
        self.check_language()
        self.check_structure()
        self.check_title()

    def summary(self) -> tuple[int, int]:
        errors = sum(1 for i in self.issues if i.level == "error")
        warnings = sum(1 for i in self.issues if i.level == "warning")
        return errors, warnings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Проверить DOCX отчёта MiniWiki")
    parser.add_argument("--docx", default=str(ROOT / "build" / "Отчет_MiniWiki.docx"))
    parser.add_argument("--meta", default=str(ROOT / "report_meta.json"))
    parser.add_argument("--sources", default=str(ROOT / "SOURCES.md"))
    parser.add_argument("--pdf", default=str(ROOT / "build" / "Отчет_MiniWiki.pdf"))
    parser.add_argument("--out", default=str(ROOT / "qa_report.md"))
    parser.add_argument("--draft", action="store_true", help="разрешить незаполненные данные черновика")
    return parser.parse_args()


def git_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        return result.stdout.strip() or "нет"
    except OSError:
        return "нет"


def render_report(checker: Checker, args: argparse.Namespace, errors: int, warnings: int) -> str:
    now = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    lines = [
        "# QA-отчёт",
        "",
        f"- Дата: {now}",
        f"- DOCX: `{args.docx}`",
        f"- PDF: `{args.pdf}`" if Path(args.pdf).exists() else "- PDF: не найден",
        f"- Commit: `{git_commit()}`",
        f"- Всего проверок: {checker.checks_run}",
        f"- Ошибок: {errors}",
        f"- Предупреждений: {warnings}",
        "",
        "## Ошибки",
        "",
    ]
    errors_list = [i for i in checker.issues if i.level == "error"]
    if errors_list:
        lines += ["| ID | Сообщение | Где |", "|---|---|---|"]
        for issue in errors_list:
            where = issue.where.replace("|", "\\|")
            message = issue.message.replace("|", "\\|")
            lines.append(f"| {issue.check_id} | {message} | {where} |")
    else:
        lines.append("Нет.")
    lines += ["", "## Предупреждения", ""]
    warnings_list = [i for i in checker.issues if i.level == "warning"]
    if warnings_list:
        lines += ["| ID | Сообщение | Где |", "|---|---|---|"]
        for issue in warnings_list:
            where = issue.where.replace("|", "\\|")
            message = issue.message.replace("|", "\\|")
            lines.append(f"| {issue.check_id} | {message} | {where} |")
    else:
        lines.append("Нет.")
    pages = checker.meta.get("counts", {}).get("pages", 0)
    lines += [
        "",
        "## Статистика",
        "",
        f"- Страниц: {pages}",
        f"- Рисунков: {len(checker.figure_captions)}",
        f"- Таблиц: {len(checker.table_captions)}",
        f"- Источников: {len(checker.sources)}",
        f"- Цитат: {getattr(checker, 'citations_count', 0)}",
        f"- Строк кода: {getattr(checker, 'code_lines', 0)}",
        "",
        "## Ручные проверки",
        "",
        "- [ ] Визуальная проверка в Word",
        "- [ ] Подпись",
        "- [ ] Загрузка",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    try:
        checker = Checker(
            Path(args.docx),
            Path(args.meta),
            Path(args.sources),
            Path(args.pdf) if args.pdf else None,
            args.draft,
        )
        checker.run()
    except Exception as exc:  # noqa: BLE001
        print(f"Ошибка: не удалось проверить документ: {exc}", file=sys.stderr)
        return 2
    errors, warnings = checker.summary()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_report(checker, args, errors, warnings), encoding="utf-8")
    print(f"Проверок: {checker.checks_run}; ошибок: {errors}; предупреждений: {warnings}")
    print(f"QA-отчёт: {out}")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
