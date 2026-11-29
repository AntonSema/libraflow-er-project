#!/usr/bin/env python3
"""Parse Mermaid erDiagram (er-model.mmd) and render Crow's Foot ER diagram to SVG and PNG."""

import re
import sys
import tempfile
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service


def parse_mermaid_er(mmd_text: str):
    """Parse Mermaid erDiagram syntax into entities and relationships."""
    entities = {}
    relationships = []
    current_entity = None

    entity_start_re = re.compile(r"^\s*([A-Z][A-Z0-9_]*)\s*\{\s*$")
    attr_re = re.compile(r'^\s*(\w+)\s+(\w+)(?:\s+"([^"]*)")?\s*$')
    rel_re = re.compile(
        r'^\s*([A-Z][A-Z0-9_]*)\s+([}|o]{2})--([{|o]{2})\s+([A-Z][A-Z0-9_]*)\s*:\s*"([^"]*)"\s*$'
    )

    for raw_line in mmd_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("%%") or line == "erDiagram":
            continue
        if current_entity:
            if line == "}":
                current_entity = None
                continue
            m = attr_re.match(line)
            if m:
                entities[current_entity].append(
                    {"type": m.group(1), "name": m.group(2), "comment": m.group(3) or ""}
                )
            continue

        m_ent = entity_start_re.match(line)
        if m_ent:
            current_entity = m_ent.group(1)
            entities[current_entity] = []
            continue

        m_rel = rel_re.match(line)
        if m_rel:
            relationships.append(
                {
                    "left": m_rel.group(1),
                    "left_card": m_rel.group(2),
                    "right_card": m_rel.group(3),
                    "right": m_rel.group(4),
                    "label": m_rel.group(5),
                }
            )

    return entities, relationships


def card_to_human(card: str, side: str) -> str:
    """Convert Mermaid cardinality symbol to short notation."""
    mapping = {
        "||": "1",
        "|o": "0..1",
        "o|": "0..1",
        "}|": "1..*",
        "|{": "1..*",
        "}o": "0..*",
        "o{": "0..*",
    }
    return mapping.get(card, card)


def draw_crows_foot(x: float, y: float, direction: str, card: str, color: str) -> str:
    """
    Draw Crow's Foot notation anchored at entity edge (x, y).
    `direction` is the unit vector pointing AWAY from the entity into the connector:
    'N', 'S', 'E', 'W'.
    """
    dx, dy = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}[direction]
    px, py = -dy, dx  # perpendicular unit vector

    parts = []
    is_many = "{" in card or "}" in card
    is_zero = "o" in card
    is_one_only = card == "||"

    # Outer symbol (closest to entity edge: 0..14px)
    if is_many:
        # Three prongs fanning to entity border
        tip_x, tip_y = x + dx * 15, y + dy * 15
        parts.append(
            f'<line x1="{tip_x}" y1="{tip_y}" x2="{x + px * 8}" y2="{y + py * 8}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        )
        parts.append(
            f'<line x1="{tip_x}" y1="{tip_y}" x2="{x - px * 8}" y2="{y - py * 8}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        )
        parts.append(
            f'<line x1="{tip_x}" y1="{tip_y}" x2="{x}" y2="{y}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        )
    else:
        # Single bar at 9px
        bx, by = x + dx * 9, y + dy * 9
        parts.append(
            f'<line x1="{bx + px * 7}" y1="{by + py * 7}" x2="{bx - px * 7}" y2="{by - py * 7}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        )

    # Inner symbol (minimum cardinality: 18..22px from edge)
    if is_zero:
        cx, cy = x + dx * 21, y + dy * 21
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="5" fill="#F8FAFC" stroke="{color}" stroke-width="2"/>'
        )
    elif is_one_only:
        bx, by = x + dx * 16, y + dy * 16
        parts.append(
            f'<line x1="{bx + px * 7}" y1="{by + py * 7}" x2="{bx - px * 7}" y2="{by - py * 7}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        )
    else:
        # Mandatory many (1..*) -> perpendicular bar at 18px
        bx, by = x + dx * 18, y + dy * 18
        parts.append(
            f'<line x1="{bx + px * 7}" y1="{by + py * 7}" x2="{bx - px * 7}" y2="{by - py * 7}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
        )

    return "\n".join(parts)


def build_svg(entities: dict, relationships: list) -> tuple[str, int, int]:
    """Generate clean, non-overlapping Crow's Foot ER SVG from parsed Mermaid data."""
    W, H = 1660, 1140
    ASSOCIATIVE = {"LOAN", "RESERVATION"}

    # Fixed planar layout coordinates (x, y, width)
    layout = {
        "MEMBERSHIP_PLAN": (60, 125, 310),
        "PUBLISHER": (470, 125, 290),
        "AUTHOR": (860, 125, 290),
        "GENRE": (1260, 125, 310),
        "READER": (60, 445, 310),
        "BOOK": (625, 445, 320),
        "BOOK_COPY": (1250, 445, 320),
        "RESERVATION": (315, 790, 320),
        "LOAN": (770, 790, 320),
        "BRANCH": (1250, 790, 320),
    }

    ROW_H = 26
    HEADER_H = 40
    PAD_B = 12

    boxes = {}
    for name, attrs in entities.items():
        x, y, w = layout[name]
        h = HEADER_H + max(len(attrs), 1) * ROW_H + PAD_B
        boxes[name] = {"x": x, "y": y, "w": w, "h": h}

    # Explicit orthogonal connector definitions matching every parsed relationship
    def route_for(rel):
        a, b = rel["left"], rel["right"]
        ba, bb = boxes[a], boxes[b]

        if (a, b) == ("MEMBERSHIP_PLAN", "READER"):
            x = ba["x"] + ba["w"] / 2
            pts = [(x, ba["y"] + ba["h"]), (x, bb["y"])]
            return pts, "S", "N", (x, (ba["y"] + ba["h"] + bb["y"]) / 2)

        if (a, b) == ("PUBLISHER", "BOOK"):
            x1, y1 = ba["x"] + ba["w"] / 2, ba["y"] + ba["h"]
            x2, y2 = bb["x"] + 55, bb["y"]
            ym = 365
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "S", "N", ((x1 + x2) / 2, ym)

        if (a, b) == ("AUTHOR", "BOOK") or (a, b) == ("BOOK", "AUTHOR"):
            # BOOK }|--|{ AUTHOR
            x1, y1 = ba["x"] + ba["w"] / 2, ba["y"]
            x2, y2 = bb["x"] + bb["w"] / 2, bb["y"] + bb["h"]
            ym = 335
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "N", "S", ((x1 + x2) / 2, ym)

        if (a, b) == ("BOOK", "GENRE"):
            x1, y1 = ba["x"] + ba["w"] - 55, ba["y"]
            x2, y2 = bb["x"] + bb["w"] / 2, bb["y"] + bb["h"]
            ym = 365
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "N", "S", ((x1 + x2) / 2, ym)

        if (a, b) == ("BOOK", "BOOK_COPY"):
            y = ba["y"] + ba["h"] / 2
            pts = [(ba["x"] + ba["w"], y), (bb["x"], y)]
            return pts, "E", "W", ((ba["x"] + ba["w"] + bb["x"]) / 2, y)

        if (a, b) == ("BRANCH", "BOOK_COPY"):
            x = ba["x"] + ba["w"] / 2
            pts = [(x, ba["y"]), (x, bb["y"] + bb["h"])]
            return pts, "N", "S", (x, (ba["y"] + bb["y"] + bb["h"]) / 2)

        if (a, b) == ("READER", "RESERVATION"):
            x1, y1 = ba["x"] + ba["w"] - 65, ba["y"] + ba["h"]
            x2, y2 = bb["x"] + 75, bb["y"]
            ym = 715
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "S", "N", ((x1 + x2) / 2, ym)

        if (a, b) == ("BOOK", "RESERVATION"):
            x1, y1 = ba["x"] + 70, ba["y"] + ba["h"]
            x2, y2 = bb["x"] + bb["w"] - 70, bb["y"]
            ym = 715
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "S", "N", ((x1 + x2) / 2, ym)

        if (a, b) == ("READER", "LOAN"):
            x1, y1 = ba["x"] + 85, ba["y"] + ba["h"]
            x2, y2 = bb["x"] + bb["w"] / 2, bb["y"] + bb["h"]
            ym = 1045
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "S", "S", (500, ym)

        if (a, b) == ("BOOK_COPY", "LOAN"):
            x1, y1 = ba["x"] + 55, ba["y"] + ba["h"]
            x2, y2 = bb["x"] + bb["w"] - 65, bb["y"]
            ym = 715
            pts = [(x1, y1), (x1, ym), (x2, ym), (x2, y2)]
            return pts, "S", "N", ((x1 + x2) / 2, ym)

        raise ValueError(f"No route defined for {a} -> {b}")

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        """<defs>
  <style>
    .title { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 24px; font-weight: 700; fill: #0F172A; }
    .subtitle { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 13px; fill: #475569; }
    .ent-title { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 13.5px; font-weight: 700; fill: #FFFFFF; letter-spacing: 0.4px; }
    .ent-badge { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 10px; font-weight: 600; fill: #FEF3C7; }
    .attr-type { font-family: 'DejaVu Sans Mono', monospace; font-size: 11.5px; fill: #64748B; }
    .attr-name { font-family: 'DejaVu Sans Mono', monospace; font-size: 12px; font-weight: 600; fill: #1E293B; }
    .rel-label { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 11.5px; font-weight: 600; fill: #1E293B; }
    .rel-card { font-family: 'DejaVu Sans Mono', monospace; font-size: 10.5px; font-weight: 700; fill: #0F766E; }
    .legend-text { font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 12px; fill: #334155; }
  </style>
  <filter id="shadow" x="-5%" y="-5%" width="110%" height="112%">
    <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0F172A" flood-opacity="0.08"/>
  </filter>
</defs>""",
        f'<rect width="{W}" height="{H}" fill="#F8FAFC"/>',
        # Header banner
        '<text x="60" y="50" class="title">LibraFlow — Концептуальна ER-діаграма (Crow\'s Foot)</text>',
        '<text x="60" y="74" class="subtitle">Згенеровано з er-model.mmd • 3NF • Чисті зв\'язки M:N без сполучних таблиць • Асоціативні сутності лише з атрибутами зв\'язку</text>',
        # Legend (top-right)
        '<rect x="1080" y="24" width="520" height="58" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/>',
        '<rect x="1100" y="42" width="16" height="16" rx="4" fill="#1E3A5F"/>',
        '<text x="1124" y="55" class="legend-text">Основна сутність</text>',
        '<rect x="1255" y="42" width="16" height="16" rx="4" fill="#B45309"/>',
        '<text x="1279" y="55" class="legend-text">Асоціативна (з атрибутами)</text>',
        '<line x1="1465" y1="50" x2="1498" y2="50" stroke="#0F766E" stroke-width="2.5"/>',
        '<text x="1506" y="55" class="legend-text">Чистий M:N</text>',
    ]

    # Draw connectors first (underneath entity boxes)
    for rel in relationships:
        pts, d_start, d_end, (lx, ly) = route_for(rel)
        is_mn = ("{" in rel["left_card"] or "}" in rel["left_card"]) and (
            "{" in rel["right_card"] or "}" in rel["right_card"]
        )
        stroke = "#0F766E" if is_mn else "#475569"
        stroke_w = "2.4" if is_mn else "1.9"

        path_d = "M " + " L ".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        svg_parts.append(
            f'<path d="{path_d}" fill="none" stroke="{stroke}" stroke-width="{stroke_w}" stroke-linejoin="round"/>'
        )
        svg_parts.append(draw_crows_foot(pts[0][0], pts[0][1], d_start, rel["left_card"], stroke))
        svg_parts.append(draw_crows_foot(pts[-1][0], pts[-1][1], d_end, rel["right_card"], stroke))

        # Pill label
        card_l = card_to_human(rel["left_card"], "left")
        card_r = card_to_human(rel["right_card"], "right")
        text = f'{rel["label"]} ({card_l} : {card_r})'
        pill_w = max(len(text) * 6.8 + 20, 125)
        pill_bg = "#ECFDF5" if is_mn else "#FFFFFF"
        pill_border = "#0F766E" if is_mn else "#CBD5E1"
        svg_parts.append(
            f'<rect x="{lx - pill_w / 2:.1f}" y="{ly - 13:.1f}" width="{pill_w:.1f}" height="26" rx="13" fill="{pill_bg}" stroke="{pill_border}" stroke-width="1.2"/>'
        )
        svg_parts.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" class="rel-label">{text}</text>'
        )

    # Draw entity cards
    for name, attrs in entities.items():
        b = boxes[name]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        is_assoc = name in ASSOCIATIVE
        hdr_color = "#B45309" if is_assoc else "#1E3A5F"
        border_color = "#D97706" if is_assoc else "#334155"
        body_bg = "#FFFBEB" if is_assoc else "#FFFFFF"

        svg_parts.append(
            f'<g filter="url(#shadow)">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{body_bg}" stroke="{border_color}" stroke-width="1.6"/>'
            f'<path d="M {x} {y + 10} Q {x} {y} {x + 10} {y} L {x + w - 10} {y} Q {x + w} {y} {x + w} {y + 10} L {x + w} {y + HEADER_H} L {x} {y + HEADER_H} Z" fill="{hdr_color}"/>'
            f'<text x="{x + 14}" y="{y + 25}" class="ent-title">{name}</text>'
        )
        if is_assoc:
            svg_parts.append(
                f'<text x="{x + w - 12}" y="{y + 24}" text-anchor="end" class="ent-badge">ASSOCIATIVE</text>'
            )

        for idx, attr in enumerate(attrs):
            ay = y + HEADER_H + 20 + idx * ROW_H
            if idx > 0:
                svg_parts.append(
                    f'<line x1="{x + 12}" y1="{ay - 16}" x2="{x + w - 12}" y2="{ay - 16}" stroke="#E2E8F0" stroke-width="0.8"/>'
                )
            svg_parts.append(
                f'<text x="{x + 14}" y="{ay}" class="attr-type">{attr["type"]}</text>'
            )
            svg_parts.append(
                f'<text x="{x + 92}" y="{ay}" class="attr-name">{attr["name"]}</text>'
            )
        svg_parts.append("</g>")

    # Footer note
    svg_parts.append(
        '<text x="60" y="1112" class="subtitle">Нотація: || = рівно 1  |  |{ = 1 або більше  |  o{ = 0 або більше  |  Без фізичних ключів (PK/FK) та SQL DDL</text>'
    )
    svg_parts.append("</svg>")
    return "\n".join(svg_parts), W, H


def svg_to_png(svg_path: Path, png_path: Path, width: int, height: int):
    """Render SVG to high-DPI PNG via headless Chromium using a data URI."""
    import base64

    html_content = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html, body {{ margin: 0; padding: 0; background: #F8FAFC; }}
svg {{ display: block; width: {width}px; height: {height}px; }}
</style></head><body>{svg_path.read_text(encoding='utf-8')}</body></html>"""
    b64 = base64.b64encode(html_content.encode("utf-8")).decode("ascii")

    options = Options()
    options.binary_location = "/usr/bin/chromium"
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--force-device-scale-factor=2")
    options.add_argument(f"--window-size={width},{height + 160}")

    driver = webdriver.Chrome(options=options)
    try:
        driver.get(f"data:text/html;base64,{b64}")
        svg_el = driver.find_element("tag name", "svg")
        svg_el.screenshot(str(png_path))
    finally:
        driver.quit()

def main():
    repo_root = Path(__file__).resolve().parent.parent
    mmd_path = repo_root / "er-model.mmd"
    svg_path = repo_root / "er-diagram.svg"
    png_path = repo_root / "er-diagram.png"

    mmd_text = mmd_path.read_text(encoding="utf-8")
    entities, relationships = parse_mermaid_er(mmd_text)
    print(f"Parsed {len(entities)} entities and {len(relationships)} relationships from {mmd_path.name}")

    svg_str, width, height = build_svg(entities, relationships)
    svg_path.write_text(svg_str, encoding="utf-8")
    svg_to_png(svg_path, png_path, width, height)
    print(f"Rendered: {svg_path}")
    print(f"Rendered: {png_path}")


if __name__ == "__main__":
    main()
