#!/usr/bin/env python3
"""Render the Averrin homelab inventory as SVG and PNG."""

import argparse
import html
import pathlib
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parent
W = 1680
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

    def text(self, x, y, s, size=14, fill=TEXT, weight=400, anchor="start", ls=0, op=1, mono=False):
        lsa = f' letter-spacing="{ls}"' if ls else ""
        font = "DejaVu Sans Mono" if mono else SANS
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" '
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


def speed(mbps):
    return f"{mbps / 1000:g}G" if mbps >= 1000 else f"{mbps}M"


def card(svg, x, y, width, height, name, color, tab_width=210):
    svg.rect(x, y, width, height, rx=9, stroke=color, sw=1)
    # Cover the join between the tab and body to preserve the folder outline.
    svg.rect(x, y - 24, tab_width, 35, rx=8, stroke=color, sw=1)
    svg.rect(x + 1, y + 1, tab_width - 2, 12, rx=0, stroke="none")
    svg.text(x + 14, y - 7, name, 13, TEXT, 700)


def line_width(mbps):
    return {1000: 3, 2500: 5}.get(mbps, 2)


def draw_isp(svg, router, addresses):
    amber = "#f18c70"
    svg.line([(710, 157), (674, 157)], amber, 2)
    svg.line([(674, 202), (714, 202)], LINK, 2, "4 4")
    card(svg, 420, 137, 254, 76, router["name"], amber)
    svg.text(436, 164, router["model"] + " · Provider router", 15, weight=700)
    address = addresses.get(router["address_key"])
    if address:
        svg.text(436, 188, address, 11, amber, mono=True)
    svg.text(724, 209, router["wifi"] + "  →  " + " · ".join(router["clients"]), 13, LINK)


def draw_gateway(svg, gateway, addresses):
    wan = next(port for port in gateway["ports"] if port["role"] == "WAN")
    wan_color = "#f18c70"
    svg.line([(650, 213), (650, 246), (1039, 246), (1039, 257)],
             wan_color, line_width(wan["negotiated_mbps"]))
    svg.text(1039, 232, "WAN " + speed(wan["negotiated_mbps"]), 12,
             wan_color, anchor="middle", mono=True)

    card(svg, 420, 257, 723, 237, gateway["name"], LINK, 225)
    svg.line([(1039, 257), (1039, 343)], wan_color, line_width(wan["negotiated_mbps"]))
    svg.text(444, 289, gateway["model"] + "  ·  Router / firewall", 21, weight=700)
    details = ["UniFi Network  ·  Routed LAN"]
    if all(gateway[key] in addresses for key in ("management_key", "upstream_key")):
        details = ["LAN " + addresses[gateway["management_key"]],
                   "WAN " + addresses[gateway["upstream_key"]]]
    svg.text(444, 313, "   /   ".join(details), 13, MUTED, mono=True)

    svg.text(444, 334, "Negotiated speed / hardware maximum", 12, MUTED)
    for index, port in enumerate(gateway["ports"]):
        x = 444 + 134 * index
        color = wan_color if port["role"] == "WAN" else LINK
        active = port["state"] == "up"
        if not active:
            color = MUTED
        svg.rect(x, 343, 118, 102, rx=7, fill=PANEL2)
        svg.text(x + 59, 364, f'{port["role"]} {port["number"]}', 12, color, 700, "middle", mono=True)
        svg.rect(x + 38, 377, 42, 33, rx=4, fill=BG, stroke=color)
        svg.add(f'<path d="M{x + 44} 382 h30 v15 h-6 v7 h-18 v-7 h-6 Z" '
                f'fill="{PANEL2}" stroke="{color}"/>')
        svg.rect(x + 46, 383, 7, 2, rx=0, fill=color, stroke="none")
        value = speed(port["negotiated_mbps"]) if active else "DOWN"
        svg.text(x + 59, 430, value + " / " + speed(port["max_mbps"]), 11,
                 color, anchor="middle", mono=True)



def draw_edge(svg, tunnel, addresses):
    orange = "#f4a657"
    card(svg, 1192, 147, 440, 396, "Cloudflare · " + tunnel["name"], orange, 225)
    svg.text(1212, 176, "HTTPS ingress → HTTP origins", 16, weight=700)
    svg.text(1212, 198, "TCP 443 at Cloudflare  ·  Off-site backups in R2", 12, MUTED)
    for index, route in enumerate(tunnel["routes"]):
        y = 225 + index * 40
        svg.line([(1212, y - 8), (1612, y - 8)], BORDER, 1)
        label = addresses.get(route["host_key"], route["label"])
        svg.text(1212, y + 5, label, 13, TEXT, 600)
        origin = tunnel["origin_primary"] if route["origin"] == "thinkcentre" else tunnel["origin_secondary"]
        details = [f'{origin}:{route["port"]}']
        if route.get("access"):
            details.append(route["access"])
        if route.get("path"):
            details.append(route["path"] + " only")
        svg.text(1212, y + 22, "  ·  ".join(details), 11, orange, mono=True)
    svg.text(1212, 524, "Unmatched requests  →  " + tunnel["fallback"], 12, MUTED)


def draw_networks(svg, networks, addresses):
    card(svg, 48, 147, 330, 205, "Networks", LINK)
    for index, network in enumerate(networks):
        y = 166 + index * 87
        color = network["color"]
        svg.rect(62, y, 302, 75, rx=6, fill=PANEL2)
        svg.rect(62, y, 3, 75, rx=1, fill=color, stroke="none")
        svg.text(73, y + 21, f'VLAN {network["vlan"]}  ·  {network["name"]}', 14, color, 700)
        ssid = addresses.get(network["ssid_key"], network["wifi"])
        subnet = addresses.get(network["subnet_key"])
        svg.text(73, y + 41, ssid + (f"  /  {subnet}" if subnet else ""), 11, TEXT, mono=True)
        svg.text(73, y + 59, network["dns"], 11, MUTED)

    card(svg, 48, 396, 330, 157, "Legend", MUTED)
    entries = [(3, None, "#f18c70", "WAN · 1G negotiated"),
               (3, None, LINK, "LAN · 1G negotiated"),
               (2, "5 5", MUTED, "Cable connected · link down"),
               (2, "3 5", "#f4a657", "Cloudflare ingress and origin routes"),
               (2, "4 4", "#57d4aa", "USB status feed")]
    for index, (width, dash, color, label) in enumerate(entries):
        y = 421 + index * 26
        svg.line([(66, y), (102, y)], color, width, dash)
        svg.text(113, y + 4, label, 11, MUTED)


def draw_devices(svg, inventory, addresses):
    y = 650
    centers = {"digitus": 192, "u7_first": 512, "u7_second": 832, "thinkcentre": 1152}
    for index, port in enumerate(inventory["gateway"]["ports"]):
        if port["role"] != "LAN":
            continue
        start = 503 + 134 * index
        end = centers[port["target"]]
        bend = (575, 601, 601, 563)[index]
        rate = port.get("negotiated_mbps")
        svg.line([(start, 445), (start, bend), (end, bend), (end, y - 24)],
                 LINK if rate else MUTED, line_width(rate), None if rate else "5 5")

    svg.line([(1320, 707), (1310, 707), (1310, 815), (1120, 815), (1120, 798)],
             "#57d4aa", 2, "4 4")

    hosts = inventory["hosts"]
    switch = hosts["digitus"]
    card(svg, 48, y, 288, 148, switch["name"], LINK)
    svg.text(64, y + 26, f'{switch["ports"]}-port switch · {switch["chassis"]}', 15, weight=700)
    for index in range(switch["ports"]):
        x = 64 + index * 31
        svg.rect(x, y + 52, 24, 18, rx=3, fill=BG, stroke=MUTED)
        svg.text(x + 12, y + 65, index + 1, 9, MUTED, anchor="middle", mono=True)
    svg.text(64, y + 97, "Cable to gateway LAN 1 · link down", 11, MUTED)
    svg.text(64, y + 118, "Switch port assignments unknown", 11, MUTED)

    dietpi = hosts["dietpi"]
    card(svg, 48, 853, 288, 92, dietpi["name"], LINK)
    detail = addresses.get(dietpi["address_key"], "LAN host")
    svg.text(64, 875, detail, 11, LINK, mono=True)
    for row, (name, description) in enumerate(dietpi["services"]):
        svg.text(64, 897 + row * 17, f"{name} · {description}", 10, MUTED)

    for device in inventory["access_points"] + [hosts["thinkcentre"]]:
        x = centers[device["address_key"]] - 144
        card(svg, x, y, 288, 148, device["name"], LINK)
        detail = addresses.get(device["address_key"])
        if "radios" in device:
            subtitle = device["model"] + "  ·  Wi-Fi 7"
            rows = [(radio["band"] + f'  ·  Ch {radio["channel"]}', f'{radio["width_mhz"]} MHz')
                    for radio in device["radios"]]
        else:
            subtitle = "LAN host"
            rows = device["services"]
        svg.text(x + 16, y + 25, subtitle, 15, weight=700)
        if detail:
            svg.text(x + 16, y + 44, detail, 11, LINK, mono=True)
        for row, (name, description) in enumerate(rows):
            row_y = y + 66 + 26 * row
            svg.text(x + 16, row_y, name, 11, TEXT, 700)
            svg.text(x + 16, row_y + 12, description, 10, MUTED)

    x = 1320
    card(svg, x, y, 312, 66, hosts["display"]["name"], "#57d4aa")
    svg.text(x + 15, y + 29, hosts["display"]["note"], 12, MUTED)
    card(svg, x, 774, 312, 62, hosts["proxy"]["name"], "#f4a657")
    svg.text(x + 15, 797, "Shodan origin  ·  TCP 80", 12, MUTED)
    detail = addresses.get(hosts["proxy"]["address_key"])
    if detail:
        svg.text(x + 15, 816, detail, 11, "#f4a657", mono=True)


def draw_automation(svg, automation):
    purple = "#bc8cff"
    svg.line([(1087, 798), (1087, 854)], purple, 2)
    card(svg, 368, 854, 928, 124, "Home Assistant · ThinkCentre", purple, 253)

    svg.rect(384, 867, 342, 96, rx=6, fill=PANEL2)
    svg.text(398, 890, automation["zigbee"], 14, purple, 700)
    svg.text(398, 913, automation["zigbee_note"], 11, MUTED)

    svg.rect(742, 867, 538, 96, rx=6, fill=PANEL2)
    svg.text(756, 890, automation["wifi_note"], 14, LINK, 700)
    for index, (access_point, devices) in enumerate(automation["wifi_devices"]):
        svg.text(756, 913 + index * 19, f"{access_point}  /  {devices}", 12, MUTED)


def draw_coolify(svg, groups, top, height):
    card(svg, 48, top, 1584, height, "ThinkCentre · Coolify", LINK)
    svg.text(67, top + 27, "Production resources", 16, weight=700)
    for index, group in enumerate(groups):
        x = 67 + index * 392
        y = top + 47
        color = group["color"]
        svg.rect(x, y, 372, height - 65, rx=7, fill=PANEL2)
        svg.text(x + 12, y + 25, group["name"], 15, color, 700)
        svg.text(x + 12, y + 43, "Coolify project · " + group["project"], 11, MUTED)
        for row, (name, detail) in enumerate(group["services"]):
            row_y = y + 54 + row * 40
            svg.line([(x + 12, row_y), (x + 360, row_y)], BORDER, 1)
            svg.text(x + 12, row_y + 16, name, 12, weight=700)
            svg.text(x + 12, row_y + 32, detail, 11, MUTED)


def render(inventory, addresses):
    svg = SVG()
    top = 1025
    groups = inventory["groups"]
    coolify_height = 122 + 40 * max(len(group["services"]) for group in groups)
    height = top + coolify_height + 58
    svg.add('<defs><pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse">'
            '<circle cx="2" cy="2" r="1" fill="#1d2734"/></pattern></defs>')
    svg.rect(0, 0, W, height, rx=0, fill=BG, stroke="none")
    svg.rect(0, 0, W, height, rx=0, fill="url(#dots)", stroke="none")
    meta = inventory["meta"]
    svg.text(48, 76, meta["title"], 47, weight=700)
    svg.text(1632, 65, meta["date"], 15, MUTED, anchor="end", mono=True)

    svg.add('<path d="M732 184 H1029 Q1065 184 1065 157 Q1065 136 1041 129 '
            'Q1033 101 1000 101 Q977 68 935 79 Q899 54 854 81 Q812 77 788 111 '
            'Q744 109 733 140 Q710 145 710 164 Q710 184 732 184 Z" '
            f'fill="{PANEL2}" stroke="{BORDER}" stroke-width="2"/>')
    svg.text(889, 139, "Internet", 24, weight=700, anchor="middle")
    svg.text(889, 164, "WAN uplink   /   Remote HTTPS", 12, MUTED, anchor="middle", mono=True)
    svg.arrow([(1065, 157), (1190, 157)], "#f4a657", 2, "3 5")
    svg.arrow([(1224, 543), (1224, 599), (1180, 599), (1180, 625)], "#f4a657", 2, "3 5")
    svg.arrow([(1632, 515), (1650, 515), (1650, 801), (1632, 801)], "#f4a657", 2, "3 5")
    draw_isp(svg, inventory["isp_router"], addresses)
    draw_gateway(svg, inventory["gateway"], addresses)
    draw_edge(svg, inventory["tunnel"], addresses)
    draw_networks(svg, inventory["networks"], addresses)
    svg.line([(1194, 798), (1194, 820), (1310, 820), (1310, top)], LINK, 2)
    draw_devices(svg, inventory, addresses)
    draw_automation(svg, inventory["home_automation"])
    draw_coolify(svg, groups, top, coolify_height)
    svg.text(48, height - 23, "Sources  ·  UniFi Network  /  Cloudflare  /  Coolify  /  Sagemcom UI  /  Homelab notes",
             13, MUTED, mono=True)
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
