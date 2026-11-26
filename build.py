#!/usr/bin/env python3
"""Render the Averrin homelab inventory as SVG and PNG."""

import argparse
import html
import pathlib
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parent
W = 1472
BG = "#0b0f15"
PANEL = "#111821"
PANEL2 = "#161f2b"
BORDER = "#253042"
TEXT = "#e6edf3"
MUTED = "#a5b1c1"
LINK = "#79c0ff"
SANS = "DejaVu Sans"
class SVG:
    def __init__(self):
        self.p = []

    def add(self, s):
        self.p.append(s)

    def rect(self, x, y, w, h, rx=10, fill=PANEL, stroke=BORDER, sw=1.2, op=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"{d}/>')

    def text(self, x, y, s, size=14, fill=TEXT, weight=400, anchor="start", ls=0, op=1):
        lsa = f' letter-spacing="{ls}"' if ls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{SANS}" font-size="{size}" fill="{fill}" '
                 f'font-weight="{weight}" text-anchor="{anchor}" opacity="{op}"{lsa}>{html.escape(str(s))}</text>')

    def line(self, pts, color, sw=3, dash=None, r=10, op=1, cap="round"):
        self.add(f'<path d="{rounded(pts, r)}" fill="none" stroke="{color}" stroke-width="{sw}" '
                 f'stroke-linecap="{cap}" stroke-linejoin="round" opacity="{op}"'
                 + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def arrow(self, pts, color=MUTED, sw=1.8, dash=None, r=8):
        """Line with an arrowhead at the last point."""
        self.line(pts, color, sw, dash=dash, r=r)
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        dx, dy = x1 - x0, y1 - y0
        ln = max(abs(dx), abs(dy)) or 1
        ux, uy = dx / ln, dy / ln
        a, b = 8, 4.5
        p1 = (x1 - ux * a - uy * b, y1 - uy * a + ux * b)
        p2 = (x1 - ux * a + uy * b, y1 - uy * a - ux * b)
        self.add(f'<path d="M{x1},{y1} L{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} Z" fill="{color}"/>')

    def render(self, height):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}">'
                + "".join(self.p) + "</svg>")


def rounded(pts, r):
    """Orthogonal polyline with rounded corners."""
    if len(pts) == 2:
        return f"M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]}"
    d = f"M{pts[0][0]},{pts[0][1]}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        l1 = max(abs(x1 - x0), abs(y1 - y0))
        l2 = max(abs(x2 - x1), abs(y2 - y1))
        rr = min(r, l1 / 2, l2 / 2)
        ax = x1 - (x1 - x0) / l1 * rr if l1 else x1
        ay = y1 - (y1 - y0) / l1 * rr if l1 else y1
        bx = x1 + (x2 - x1) / l2 * rr if l2 else x1
        by = y1 + (y2 - y1) / l2 * rr if l2 else y1
        d += f" L{ax:.1f},{ay:.1f} Q{x1},{y1} {bx:.1f},{by:.1f}"
    d += f" L{pts[-1][0]},{pts[-1][1]}"
    return d


def render(inventory, addresses):
    svg = SVG()
    groups = inventory["groups"]
    row_heights = [
        80 + 44 * max(len(group["services"]) for group in groups[index:index + 2])
        for index in range(0, len(groups), 2)
    ]
    main_y = 301
    group_y = main_y + 78
    main_bottom = max(group_y + sum(row_heights) + 18 * len(row_heights), 755) + 8
    height = main_bottom + 76
    svg.add('<defs><pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse">'
            '<circle cx="2" cy="2" r="1" fill="#1d2734"/></pattern></defs>')
    svg.rect(0, 0, W, height, rx=0, fill=BG, stroke="none")
    svg.rect(0, 0, W, height, rx=0, fill="url(#dots)", stroke="none")

    meta = inventory["meta"]
    svg.text(48, 74, meta["title"], 47, weight=700)
    svg.text(50, 110, "Infrastructure map  /  " + meta["date"], 16, MUTED)

    def node(x, y, width, item, color):
        svg.rect(x, y, width, 96, fill=PANEL)
        svg.rect(x + 12, y + 15, 3, 65, rx=1, fill=color, stroke="none")
        svg.text(x + 25, y + 32, item["name"], 20, weight=700)
        svg.text(x + 25, y + 55, item["note"], 12, MUTED)
        detail = addresses.get(item.get("address_key"), item.get("detail"))
        if detail:
            svg.text(x + 25, y + 75, detail, 12, color)

    card_width = 260
    for index, item in enumerate(inventory["perimeter"]):
        x = 48 + 372 * index
        node(x, 152, card_width, item, LINK)
        if index < len(inventory["perimeter_links"]):
            start, end = x + card_width + 8, x + 364
            svg.arrow([(start, 205), (end, 205)], LINK)
            svg.text((start + end) / 2, 190, inventory["perimeter_links"][index],
                     12, LINK, anchor="middle")

    svg.arrow([(922, 248), (922, main_y)], LINK)
    for index, item in enumerate(inventory["lan"]):
        y = 382 + index * 120
        color = "#56d5aa"
        node(48, y, card_width, item, color)
        start, end = (316, 411) if item.get("outgoing") else (411, 316)
        svg.arrow([(start, y + 51), (end, y + 51)], color)
        svg.text(364, y + 38, item["link"], 12, color, anchor="middle")

    svg.rect(420, main_y, 1004, main_bottom - main_y, fill=PANEL)
    svg.text(446, main_y + 34, "Coolify on ThinkCentre", 24, weight=700)
    svg.text(446, main_y + 58, "Production resources by role", 13, MUTED)

    y = group_y
    for index, group in enumerate(groups):
        column = index % 2
        x = 446 + column * 486
        color = group["color"]
        services = group["services"]
        panel_height = row_heights[index // 2]
        svg.rect(x, y, 466, panel_height, fill=PANEL2)
        svg.text(x + 17, y + 29, group["name"], 19, color, 700)
        svg.text(x + 17, y + 50, "Coolify project · " + group["project"], 12, MUTED)
        for row, (name, detail) in enumerate(services):
            row_y = y + 66 + row * 44
            svg.line([(x + 17, row_y), (x + 449, row_y)], BORDER, sw=1)
            svg.text(x + 17, row_y + 17, name, 14, weight=600)
            svg.text(x + 17, row_y + 34, detail, 12, MUTED)
        if column == 1:
            y += panel_height + 18

    svg.text(48, height - 31, "Logical connections  ·  Coolify inventory and homelab notes", 13, MUTED)
    return svg.render(height)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=pathlib.Path, default=ROOT / "inventory.yaml")
    parser.add_argument("--unredacted", action="store_true")
    parser.add_argument("--svg-only", action="store_true")
    args = parser.parse_args()

    inventory = yaml.safe_load(args.inventory.read_text(encoding="utf-8"))
    addresses = {}
    if args.unredacted:
        local_inventory = args.inventory.with_name("inventory.local.yaml")
        if not local_inventory.is_file():
            parser.error(f"missing local address file: {local_inventory}")
        addresses = yaml.safe_load(local_inventory.read_text(encoding="utf-8")) or {}

    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    name = "homelab-unredacted" if args.unredacted else "homelab"
    svg_path = out / f"{name}.svg"
    svg_path.write_text(render(inventory, addresses), encoding="utf-8")
    print(svg_path)
    if not args.svg_only:
        png_path = out / f"{name}.png"
        subprocess.run(["rsvg-convert", "-z", "1.6", "-o", str(png_path), str(svg_path)], check=True)
        print(png_path)


if __name__ == "__main__":
    main()
