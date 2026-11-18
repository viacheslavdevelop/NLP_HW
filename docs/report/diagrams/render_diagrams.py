#!/usr/bin/env python3
"""Render report diagrams as PNG without external Graphviz or Mermaid CLI."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT_DIR = Path.home() / "Library" / "Fonts"
REGULAR = FONT_DIR / "LiberationSans-Regular.ttf"
BOLD = FONT_DIR / "LiberationSans-Bold.ttf"

BG = "#ffffff"
INK = "#1f2933"
MUTED = "#52606d"
LINE = "#7b8794"
BLUE = "#e8f0fb"
BLUE_LINE = "#4a6fa5"
GREEN = "#e9f5ec"
GREEN_LINE = "#3f7d52"
AMBER = "#fdf3e2"
AMBER_LINE = "#a66a1f"
GREY = "#f3f4f6"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(BOLD if bold else REGULAR), size)


def wrap(text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if fnt.getlength(candidate) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def text_block(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: str,
    max_width: int,
    line_gap: int = 8,
    center: bool = False,
) -> int:
    x, y = xy
    lines = wrap(text, fnt, max_width)
    for line in lines:
        width = fnt.getlength(line)
        px = x + (max_width - width) // 2 if center else x
        draw.text((px, y), line, font=fnt, fill=fill)
        y += fnt.size + line_gap
    return y


def box(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    title: str,
    body: list[str] | None = None,
    fill: str = BLUE,
    outline: str = BLUE_LINE,
    title_size: int = 40,
    body_size: int = 32,
    radius: int = 18,
) -> None:
    x1, y1, x2, y2 = rect
    draw.rounded_rectangle(rect, radius=radius, fill=fill, outline=outline, width=4)
    pad = 24
    title_font = font(title_size, bold=True)
    body_font = font(body_size)
    title_lines = wrap(title, title_font, x2 - x1 - 2 * pad)
    total = len(title_lines) * (title_size + 8)
    if body:
        for line in body:
            total += len(wrap(line, body_font, x2 - x1 - 2 * pad)) * (body_size + 6)
    y = y1 + ((y2 - y1) - total) // 2
    for line in title_lines:
        w = title_font.getlength(line)
        draw.text((x1 + (x2 - x1 - w) / 2, y), line, font=title_font, fill=INK)
        y += title_size + 8
    if body:
        for line in body:
            y = text_block(
                draw,
                (x1 + pad, y),
                line,
                body_font,
                MUTED,
                x2 - x1 - 2 * pad,
                line_gap=6,
                center=True,
            )
            y += 4


def arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    label: str | None = None,
    color: str = LINE,
    width: int = 5,
    label_font_size: int = 28,
) -> None:
    draw.line([start, end], fill=color, width=width)
    # Arrow head
    import math

    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 22
    for delta in (0.5, -0.5):
        x = end[0] - length * math.cos(angle + delta)
        y = end[1] - length * math.sin(angle + delta)
        draw.line([end, (x, y)], fill=color, width=width)
    if label:
        fnt = font(label_font_size)
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2
        w = fnt.getlength(label)
        draw.rectangle(
            [mx - w / 2 - 8, my - fnt.size / 2 - 4, mx + w / 2 + 8, my + fnt.size / 2 + 4],
            fill=BG,
        )
        draw.text((mx - w / 2, my - fnt.size / 2), label, font=fnt, fill=MUTED)


def title(draw: ImageDraw.ImageDraw, text: str, width: int, y: int = 30) -> None:
    fnt = font(48, bold=True)
    w = fnt.getlength(text)
    draw.text(((width - w) / 2, y), text, font=fnt, fill=INK)


def render_harness() -> None:
    width, height = 2400, 3000
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    title(draw, "Агентская обвязка", width)

    cx = width // 2
    bw, bh = 900, 230
    left = cx - bw // 2

    positions = [210, 560, 910, 1260, 1610, 1960, 2310, 2660]
    box(draw, (left, positions[0], left + bw, positions[0] + bh), "Задача", ["формулировка и ограничения"], AMBER, AMBER_LINE)
    box(draw, (left, positions[1], left + bw, positions[1] + bh), "Правила проекта", ["stack, security, workflow,", "definition-of-done, context-memory"], BLUE, BLUE_LINE)
    box(draw, (left, positions[2], left + bw, positions[2] + bh), "Контекстная память", ["PROJECT, PROGRESS,", "DECISIONS, GOTCHAS"], GREEN, GREEN_LINE)
    box(draw, (left, positions[3], left + bw, positions[3] + bh), "План и декомпозиция", ["выбор шагов и проверок"], GREY, LINE)
    box(draw, (left, positions[4], left + bw, positions[4] + bh), "Human gate", ["решение человека при", "риске для архитектуры,", "безопасности или данных"], AMBER, AMBER_LINE)
    box(draw, (left, positions[5], left + bw, positions[5] + bh), "Изменения", ["код и документация"], BLUE, BLUE_LINE)
    box(draw, (left, positions[6], left + bw, positions[6] + bh), "Проверки", ["pytest, ruff, validate_skills,", "check_no_secrets, check_handoff"], GREEN, GREEN_LINE)
    box(draw, (left, positions[7], left + bw, positions[7] + bh), "PROGRESS и handoff", ["новая сессия читает контекст"], GREY, LINE)

    for i in range(len(positions) - 1):
        arrow(draw, (cx, positions[i] + bh), (cx, positions[i + 1] - 10))

    # Side branch: task -> rules/context
    box(draw, (110, 610, 560, 780), "Правила", ["5 файлов"], BLUE, BLUE_LINE, 34, 28)
    box(draw, (1840, 610, 2290, 780), "Контекст", ["4 файла"], GREEN, GREEN_LINE, 34, 28)
    arrow(draw, (left, 670), (560, 670), "читает")
    arrow(draw, (left + bw, 670), (1840, 670), "читает")

    # Feedback loop
    arrow(draw, (left + bw, 1725), (2290, 1725), "нет", AMBER_LINE)
    arrow(draw, (2290, 1725), (2290, 1375), None, AMBER_LINE)
    arrow(draw, (2290, 1375), (left + bw, 1375), None, AMBER_LINE)

    arrow(draw, (left + bw, 2075), (2290, 2075), "DoD не выполнен", AMBER_LINE)
    arrow(draw, (2290, 2075), (2290, 1725), None, AMBER_LINE)

    image.save(ROOT / "harness.png", "PNG", optimize=True)


def render_architecture() -> None:
    width, height = 2400, 1780
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    title(draw, "Архитектура MiniWiki", width)

    box(draw, (1000, 130, 1400, 300), "Браузер", ["HTML и JSON"], AMBER, AMBER_LINE, 38, 28)
    box(draw, (1000, 400, 1400, 570), "FastAPI", ["app/main.py", "маршруты и ошибки"], BLUE, BLUE_LINE, 38, 28)

    box(draw, (430, 680, 900, 900), "HTML-маршруты", ["app/ui.py, Jinja2"], GREY, LINE, 36, 28)
    box(draw, (1500, 680, 1970, 900), "REST API", ["pages, discovery, auth, users"], GREY, LINE, 36, 28)

    box(draw, (1000, 990, 1400, 1170), "Безопасность", ["сессия, роли, CSRF"], GREEN, GREEN_LINE, 36, 28)
    box(draw, (1000, 1270, 1400, 1450), "Доменные модули", ["pages, discovery, users, auth"], BLUE, BLUE_LINE, 36, 28)
    box(draw, (1000, 1550, 1400, 1720), "SQLite", ["users, pages, tags, page_tags"], AMBER, AMBER_LINE, 36, 28)

    box(draw, (430, 990, 900, 1170), "Шаблоны и статика", ["Jinja2, CSS, JS"], GREY, LINE, 34, 26)
    box(draw, (1500, 990, 1970, 1170), "OpenAPI", ["/api/docs"], GREY, LINE, 34, 26)
    box(draw, (1500, 1270, 1970, 1450), "Markdown и nh3", ["app/markdown_render.py"], GREEN, GREEN_LINE, 34, 26)

    arrow(draw, (1200, 300), (1200, 400))
    arrow(draw, (1080, 570), (800, 680))
    arrow(draw, (1320, 570), (1600, 680))
    arrow(draw, (760, 900), (1080, 990))
    arrow(draw, (1640, 900), (1320, 990))
    arrow(draw, (1200, 1170), (1200, 1270))
    arrow(draw, (1200, 1450), (1200, 1550))
    arrow(draw, (665, 900), (665, 990))
    arrow(draw, (1970, 780), (1970, 990), "JSON")
    arrow(draw, (1400, 1360), (1500, 1360), "рендер")

    image.save(ROOT / "miniwiki-architecture.png", "PNG", optimize=True)


def render_data_model() -> None:
    width, height = 2400, 1800
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    title(draw, "Модель данных MiniWiki", width)

    box(
        draw,
        (120, 220, 880, 620),
        "users",
        ["id INTEGER PK", "username TEXT UNIQUE", "password_hash TEXT", "role TEXT CHECK", "is_active INTEGER"],
        BLUE,
        BLUE_LINE,
        40,
        30,
    )
    box(
        draw,
        (120, 900, 880, 1420),
        "pages",
        ["id INTEGER PK", "path TEXT UNIQUE", "title TEXT", "body_md TEXT", "search_text TEXT", "updated_at TEXT"],
        GREEN,
        GREEN_LINE,
        40,
        30,
    )
    box(
        draw,
        (1520, 220, 2280, 560),
        "tags",
        ["id INTEGER PK", "slug TEXT UNIQUE", "name TEXT"],
        AMBER,
        AMBER_LINE,
        40,
        30,
    )
    box(
        draw,
        (1520, 900, 2280, 1200),
        "page_tags",
        ["page_id INTEGER FK", "tag_id INTEGER FK", "PRIMARY KEY (page_id, tag_id)"],
        GREY,
        LINE,
        40,
        30,
    )

    arrow(draw, (880, 1120), (1520, 1080), "1 : N")
    arrow(draw, (1900, 560), (1900, 900), "1 : N")

    fnt = font(30)
    draw.text((120, 1550), "Связи: pages 1 : N page_tags, tags 1 : N page_tags.", font=fnt, fill=MUTED)
    draw.text((120, 1610), "Внешние ключи включены через PRAGMA foreign_keys=ON.", font=fnt, fill=MUTED)

    image.save(ROOT / "data-model.png", "PNG", optimize=True)


if __name__ == "__main__":
    render_harness()
    render_architecture()
    render_data_model()
    print("Rendered harness.png, miniwiki-architecture.png, data-model.png")
