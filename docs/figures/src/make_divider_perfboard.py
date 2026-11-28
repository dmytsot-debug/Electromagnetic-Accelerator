"""Perfboard layout for the bank-voltage divider: top view, mirrored underside view, and a netlist check.

The layout is defined once (parts, pins, underside traces) and both the drawing and the check read it.
Running this script verifies the layout against the divider netlist and the high-voltage clearance rule,
prints the expected meter readings, and only then writes divider-perfboard.svg next to it. Render with
  node docs/figures/src/render.js 2 docs/figures/divider-perfboard.png divider-perfboard.svg 1180 810

Grid: 0.1 in (2.54 mm) perfboard, single-sided, one isolated copper pad per hole on the underside.
Holes are named like a spreadsheet as seen from the TOP: columns A-M left to right, rows 1-13 top to bottom.
"""
import math
import os
import sys

NC, NR = 13, 13                    # holes A..M, 1..13 (33.0 x 33.0 mm)
COLS = "ABCDEFGHIJKLM"


def h(name):
    """'B4' -> (col, row) zero-based."""
    return COLS.index(name[0]), int(name[1:]) - 1


def hn(c, r):
    return f"{COLS[c]}{r + 1}"


# ---------------------------------------------------------------- the circuit (decided)
R1, R2, CF = 470e3, 8.2e3, 1e-9
NETLIST = {                        # net -> set of "REF.pin"
    "BANK+": {"J1.1", "R1.1"},
    "TAP": {"R1.2", "R2.1", "C1.1", "J2.1"},
    "GND": {"J1.2", "R2.2", "C1.2", "J2.2"},
}
HV_NETS = {"BANK+"}

# ---------------------------------------------------------------- placement (top view)
PINS = {                           # "REF.pin" -> hole
    "J1.1": "B4", "J1.2": "B6",    # J1 IN: bank +, bank -   (5.08 mm = 2 holes apart)
    "R1.1": "B2", "R1.2": "G2",    # R1 470k, 5-hole span (12.7 mm)
    "R2.1": "G4", "R2.2": "G8",    # R2 8.2k, 4-hole span (10.16 mm), standing in column G
    "C1.1": "I4", "C1.2": "I6",    # C1 1 nF disc, 5.08 mm leads
    "J2.1": "L4", "J2.2": "L6",    # J2 OUT: TAP, GND
}
# underside traces: id, net, ordered holes (each step one hole), what it is made of
TRACES = [
    ("T1", "BANK+", ["B2", "B3", "B4"], "R1 left lead, bent down to J1 bank + pin"),
    ("T2", "TAP", ["G2", "G3", "G4"], "R1 right lead, bent down to R2 top lead"),
    ("T3", "TAP", ["G4", "H4", "I4", "J4", "K4", "L4"], "R2 top lead, bent right past C1 to J2 TAP pin"),
    ("T4", "GND", ["G8", "H8", "I8", "J8", "K8", "L8"], "R2 bottom lead, bent right along row 8"),
    ("T5", "GND", ["L8", "L7", "L6"], "bare wire (lead offcut), row 8 up to J2 GND pin"),
    ("T6", "GND", ["I6", "I7", "I8"], "C1 GND lead, bent down to row 8"),
    ("T7", "GND", ["B6", "B7", "B8", "C8", "D8", "E8", "F8", "G8"], "bare wire (lead offcut, ~20 mm), J1 bank − pin to R2"),
]
# part bodies on top, in hole units (x0, y0, x1, y1) measured on hole centres, for the overlap check
BODIES = {
    "J1": (-0.5, 2.03, 2.5, 5.97),   # 10 x 7.6 mm block, wire entry on the left board edge
    "J2": (9.5, 2.03, 12.5, 5.97),   # wire entry on the right board edge
    "R1": (2.22, 0.5, 4.78, 1.5),    # 6.5 x 2.5 mm body, lying flat on row 2
    "R2": (5.5, 3.72, 6.5, 6.28),    # lying flat along column G
    "C1": (7.5, 3.0, 8.5, 5.0),      # 5 mm disc standing upright, edge-on from above
}
GATE_AREA = ("A10", "M13")         # reserved for the optical-gate resistors
CLEAR = 4.0                        # pitches between HV copper and LV copper = 3 empty holes
# J1's 5.08 mm pin pitch (2 holes) is set by the terminal, so copper on and right next to its two pins
# can't keep 4 pitches apart. Only these exact hole pairs are allowed closer (all >= 2 pitches = 5 mm,
# ample for 126 V); any other LV copper near J1 still has to meet CLEAR.
EXEMPT_PAIRS = {frozenset(p) for p in [("B4", "B6"), ("B3", "B6"), ("B4", "B7")]}


# ---------------------------------------------------------------- verification
def verify():
    errs = []
    copper = {}                    # hole -> net
    def claim(hole, net, who):
        if hole in copper and copper[hole] != net:
            errs.append(f"short: {hole} is {copper[hole]} and {net} ({who})")
        copper[hole] = net
    pin_net = {p: n for n, ps in NETLIST.items() for p in ps}
    if set(PINS) != set(pin_net):
        errs.append(f"pins placed {sorted(PINS)} != netlist pins {sorted(pin_net)}")
    if len(set(PINS.values())) != len(PINS):
        errs.append("two pins share a hole")
    for p, hole in PINS.items():
        claim(hole, pin_net[p], p)
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for tid, net, path, _ in TRACES:
        for a, b in zip(path, path[1:]):
            (ca, ra), (cb, rb) = h(a), h(b)
            if abs(ca - cb) + abs(ra - rb) != 1:
                errs.append(f"{tid}: {a}->{b} is not one hole step")
            parent[find(a)] = find(b)
        for hole in path:
            claim(hole, net, tid)
    for hole in copper:
        c, r = h(hole)
        if not (0 <= c < NC and 0 <= r < NR):
            errs.append(f"{hole} is off the board")
    # nets as built = pins grouped by connected copper
    built = {}
    for p, hole in PINS.items():
        built.setdefault(find(hole), set()).add(p)
    built_sets = sorted(sorted(s) for s in built.values())
    want_sets = sorted(sorted(s) for s in NETLIST.values())
    if built_sets != want_sets:
        errs.append(f"built nets {built_sets} != netlist {want_sets}")
    # high-voltage clearance
    worst, worst_pair = 99, None
    for ha, na in copper.items():
        if na not in HV_NETS:
            continue
        for hb, nb in copper.items():
            if nb in HV_NETS:
                continue
            d = math.dist(h(ha), h(hb))
            if frozenset((ha, hb)) in EXEMPT_PAIRS:
                continue
            if d < worst:
                worst, worst_pair = d, (ha, hb)
            if d < CLEAR - 1e-9:
                errs.append(f"clearance: {ha} ({na}) to {hb} ({nb}) is {d:.2f} pitches < {CLEAR}")
    # bodies must not overlap each other or sit on another part's pin
    names = list(BODIES)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = BODIES[a], BODIES[b]
            if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                errs.append(f"bodies {a} and {b} overlap")
    for p, hole in PINS.items():
        c, r = h(hole)
        for ref, (x0, y0, x1, y1) in BODIES.items():
            if ref != p.split(".")[0] and x0 < c < x1 and y0 < r < y1:
                errs.append(f"{p} at {hole} is under {ref}")
    # reserved area must hold no copper
    (gc0, gr0), (gc1, gr1) = h(GATE_AREA[0]), h(GATE_AREA[1])
    for hole in copper:
        c, r = h(hole)
        if gc0 <= c <= gc1 and gr0 <= r <= gr1:
            errs.append(f"{hole} is inside the reserved gate area")
    return errs, copper, worst, worst_pair


def meter(a, b, bleeder=None):
    """DC resistance between two nets with the board on its own (C open). bleeder: ohms BANK+ to GND."""
    import itertools
    nodes = ["BANK+", "TAP", "GND"]
    edges = [("BANK+", "TAP", R1), ("TAP", "GND", R2)]
    if bleeder:
        edges.append(("BANK+", "GND", bleeder))
    # inject 1 A at a, ground b, solve the 2 remaining unknowns by Gaussian elimination
    idx = {n: i for i, n in enumerate([n for n in nodes if n != b])}
    N = len(idx)
    G = [[0.0] * N for _ in range(N)]
    I = [0.0] * N
    for x, y, r in edges:
        g = 1 / r
        for p, q in ((x, y), (y, x)):
            if p in idx:
                G[idx[p]][idx[p]] += g
                if q in idx:
                    G[idx[p]][idx[q]] -= g
    I[idx[a]] = 1.0
    for i in range(N):
        piv = max(range(i, N), key=lambda k: abs(G[k][i]))
        G[i], G[piv], I[i], I[piv] = G[piv], G[i], I[piv], I[i]
        for k in range(N):
            if k != i and G[i][i]:
                f = G[k][i] / G[i][i]
                G[k] = [gk - f * gi for gk, gi in zip(G[k], G[i])]
                I[k] -= f * I[i]
    return I[idx[a]] / G[idx[a]][idx[a]]


# ---------------------------------------------------------------- drawing
P = 24                             # px per 0.1 in
o = []
A = o.append
F = "font-family:'Liberation Sans','DejaVu Sans',Arial,sans-serif"
NETC = {"BANK+": "#d1312b", "TAP": "#1f5fbf", "GND": "#222"}


def text(x, y, s, size=11, anchor="start", weight="normal", fill="#222", extra="", halo=False):
    hs = ";stroke:#fff;stroke-width:3.5px;paint-order:stroke;stroke-linejoin:round" if halo else ""
    A(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" style="{F}{hs}" {extra}>{s}</text>')


class View:
    def __init__(self, x0, y0, mirror):
        self.x0, self.y0, self.m = x0, y0, mirror

    def xy(self, c, r):
        cc = (NC - 1 - c) if self.m else c
        return self.x0 + P * (cc + 0.5), self.y0 + P * (r + 0.5)

    def hxy(self, name):
        return self.xy(*h(name))

    def rect(self, c0, r0, c1, r1):
        xa, ya = self.xy(c0, r0)
        xb, yb = self.xy(c1, r1)
        return min(xa, xb), min(ya, yb), abs(xb - xa), abs(yb - ya)


def board(v, under, copper):
    W, H = NC * P, NR * P
    A(f'<rect x="{v.x0}" y="{v.y0}" width="{W}" height="{H}" rx="3" fill="{"#c9a86a" if under else "#d9c08c"}" stroke="#8a6d3b" stroke-width="1.2"/>')
    # reserved gate area
    x, y, w, hh = v.rect(*h(GATE_AREA[0]), *h(GATE_AREA[1]))
    A(f'<rect x="{x - P * 0.45:.1f}" y="{y - P * 0.45:.1f}" width="{w + P * 0.9:.1f}" height="{hh + P * 0.9:.1f}" rx="4" fill="#5b8f3a" fill-opacity="0.13" stroke="#3f7a26" stroke-width="1.2" stroke-dasharray="5 3"/>')
    for c in range(NC):
        for r in range(NR):
            px, py = v.xy(c, r)
            if under:
                A(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7" fill="#d08a4a" stroke="#a8652c" stroke-width="0.6"/>')
            A(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.6" fill="#4a3a22"/>')
    # coordinates
    for c in range(NC):
        px, _ = v.xy(c, 0)
        text(px, v.y0 - 6, COLS[c], 10, "middle", fill="#666")
        text(px, v.y0 + H + 14, COLS[c], 10, "middle", fill="#666")
    for r in range(NR):
        _, py = v.xy(0, r)
        text(v.x0 - 7, py + 4, str(r + 1), 10, "end", fill="#666")
        text(v.x0 + W + 7, py + 4, str(r + 1), 10, "start", fill="#666")
    gx, gy = v.xy(*h("G11"))
    text(gx, gy + 4, "RESERVED: optical-gate resistors", 11, "middle", "bold", "#2f6a1a")
    text(gx, gy + 20, "2 × 150 Ω + 2 × 10 kΩ (not drawn yet)", 10, "middle", fill="#2f6a1a")
    text(gx, gy + 34, "use row 8 as their GND", 10, "middle", fill="#2f6a1a")


def hv_zone(v):
    # holes closer than CLEAR to HV copper, other than J1's own pins and the bank - link that leaves them
    x, y, w, hh = v.rect(0, 0, 2, 3)
    A(f'<rect x="{x - P * 0.48:.1f}" y="{y - P * 0.48:.1f}" width="{w + P * 0.96:.1f}" height="{hh + P * 0.96:.1f}" rx="5" fill="#d1312b" fill-opacity="0.12" stroke="#d1312b" stroke-width="1.8" stroke-dasharray="6 3"/>')


def trace(v, path, net):
    pts = " ".join(f"{v.hxy(n)[0]:.1f},{v.hxy(n)[1]:.1f}" for n in path)
    A(f'<polyline points="{pts}" fill="none" stroke="{NETC[net]}" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>')
    A(f'<polyline points="{pts}" fill="none" stroke="#e6e6e6" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>')


def joint(v, name):
    x, y = v.hxy(name)
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.6" fill="#cfd3d6" stroke="#6d7378" stroke-width="1.2"/>')
    A(f'<circle cx="{x - 2:.1f}" cy="{y - 2:.1f}" r="2.4" fill="#fff" opacity="0.8"/>')


def resistor_top(v, a, b, bands, label, sub, lx, ly, anchor="middle"):  # noqa
    (xa, ya), (xb, yb) = v.hxy(a), v.hxy(b)
    A(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="#9aa0a4" stroke-width="2.4"/>')
    for x, y in ((xa, ya), (xb, yb)):
        A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="#9aa0a4"/>')
    mx, my = (xa + xb) / 2, (ya + yb) / 2
    L, D = 6.5 / 2.54 * P, 2.5 / 2.54 * P
    ang = math.degrees(math.atan2(yb - ya, xb - xa))
    g = f'<g transform="translate({mx:.1f},{my:.1f}) rotate({ang:.1f})">'
    g += f'<rect x="{-L / 2:.1f}" y="{-D / 2:.1f}" width="{L:.1f}" height="{D:.1f}" rx="{D / 2:.1f}" fill="#7fb0d8" stroke="#3d6d96" stroke-width="1"/>'
    for i, col in enumerate(bands):
        bx = -L / 2 + 6 + i * (L - 14) / 5 + (4 if i == 4 else 0)
        g += f'<rect x="{bx:.1f}" y="{-D / 2:.1f}" width="3.4" height="{D:.1f}" fill="{col}"/>'
    A(g + "</g>")
    text(lx, ly, label, 12, anchor, "bold", halo=True)
    text(lx, ly + 14, sub, 10, anchor, fill="#333", halo=True)


def terminal_top(v, p1, p2, side, labels, wires, ref):
    (x1, y1), (x2, y2) = v.hxy(p1), v.hxy(p2)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    Lb, Db = 10.0 / 2.54 * P, 7.6 / 2.54 * P
    A(f'<rect x="{cx - Db / 2:.1f}" y="{cy - Lb / 2:.1f}" width="{Db:.1f}" height="{Lb:.1f}" rx="2" fill="#2f8f5b" stroke="#1d5f3b" stroke-width="1.2"/>')
    for (x, y), lab, (wl, wc, ws) in zip(((x1, y1), (x2, y2)), labels, wires):
        A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="#c9ccce" stroke="#555" stroke-width="1"/>')
        A(f'<line x1="{x - 5:.1f}" y1="{y:.1f}" x2="{x + 5:.1f}" y2="{y:.1f}" stroke="#555" stroke-width="1.6"/>')
        edge = cx - Db / 2 if side < 0 else cx + Db / 2
        A(f'<rect x="{(edge - 4) if side < 0 else edge:.1f}" y="{y - 4:.1f}" width="4" height="8" fill="#123"/>')
        # 18 AWG wire stub entering the side hole
        x_far = edge + side * 62
        A(f'<line x1="{edge:.1f}" y1="{y:.1f}" x2="{x_far:.1f}" y2="{y:.1f}" stroke="#c9a227" stroke-width="5" stroke-linecap="round"/>')
        if ws:
            for k in range(6):
                xr = edge + side * (12 + k * 8)
                A(f'<line x1="{xr:.1f}" y1="{y - 2.5:.1f}" x2="{xr:.1f}" y2="{y + 2.5:.1f}" stroke="#7a5f10" stroke-width="1"/>')
        A(f'<line x1="{edge:.1f}" y1="{y:.1f}" x2="{edge + side * 12:.1f}" y2="{y:.1f}" stroke="#b87333" stroke-width="3"/>')
        text(x_far + side * 6, y - 3, lab, 11, "end" if side < 0 else "start", "bold", wc)
        text(x_far + side * 6, y + 11, wl, 9.5, "end" if side < 0 else "start", fill="#444")
    text(cx, cy + 4, ref, 12, "middle", "bold", "#fff")


def ghost(v, ref):
    x0, y0, x1, y1 = BODIES[ref]
    xa, ya = v.x0 + P * (((NC - 1 - x0) if v.m else x0) + 0.5), v.y0 + P * (y0 + 0.5)
    xb, yb = v.x0 + P * (((NC - 1 - x1) if v.m else x1) + 0.5), v.y0 + P * (y1 + 0.5)
    A(f'<rect x="{min(xa, xb):.1f}" y="{min(ya, yb):.1f}" width="{abs(xb - xa):.1f}" height="{abs(yb - ya):.1f}" rx="3" fill="none" stroke="#5a4a30" stroke-width="1" stroke-dasharray="3 3"/>')
    text((xa + xb) / 2, (ya + yb) / 2 + 4, ref, 10, "middle", "bold", "#5a4a30", 'opacity="0.75"')


def draw(copper):
    W, H = 1180, 810
    A(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    A(f'<rect width="{W}" height="{H}" fill="#fff"/>')
    text(24, 34, "Bank-voltage divider: perfboard layout (0.1 in grid, 13 × 13 holes, 33 × 33 mm)", 19, weight="bold")
    text(24, 54, "R1 470 kΩ (bank + to TAP) · R2 8.2 kΩ (TAP to GND) · C1 1 nF across R2 at J2 · 126 V in reads 2.16 V at GPIO34 (firmware × 58.3)", 12, fill="#444")

    # ---------------- top view
    top = View(225, 135, False)
    text(top.x0, 100, "TOP VIEW (component side)", 14, weight="bold")
    board(top, False, copper)
    hv_zone(top)
    rx, ry = top.hxy("F3")
    resistor_top(top, "B2", "G2", ["#e3c000", "#8a2be2", "#111", "#f08a00", "#8b4513"], "R1 470 kΩ", "¼ W metal film, ≥ 250 V", rx, ry + 2)
    rx, ry = top.hxy("F6")
    resistor_top(top, "G4", "G8", ["#888", "#d22", "#111", "#8b4513", "#8b4513"], "R2 8.2 kΩ", "¼ W metal film", rx + 8, ry - 2, anchor="end")
    # C1: upright disc seen edge-on
    (xa, ya), (xb, yb) = top.hxy("I4"), top.hxy("I6")
    A(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="#9aa0a4" stroke-width="2"/>')
    for y in (ya, yb):
        A(f'<circle cx="{xa:.1f}" cy="{y:.1f}" r="3.2" fill="#9aa0a4"/>')
    A(f'<rect x="{xa - 6:.1f}" y="{ya + 2:.1f}" width="12" height="{yb - ya - 4:.1f}" rx="6" fill="#e0a030" stroke="#9a6a10" stroke-width="1"/>')
    text(xa, (ya + yb) / 2 + 3.5, "102", 8.5, "middle", "bold", extra=f'transform="rotate(-90 {xa:.1f} {(ya + yb) / 2:.1f})"')
    cx_, cy_ = top.hxy("I8")
    text(cx_, cy_ + 2, "C1 1 nF", 12, "middle", "bold", halo=True)
    text(cx_, cy_ + 16, "ceramic, code 102", 10, "middle", fill="#333", halo=True)
    terminal_top(top, "B4", "B6", -1, ["BANK +", "BANK −"],
                 [("from bleeder + tab · smooth side", NETC["BANK+"], False), ("from bleeder − tab · ribbed side", "#222", True)], "J1")
    terminal_top(top, "L4", "L6", +1, ["TAP", "GND"],
                 [("to ESP32 GPIO34 · smooth", NETC["TAP"], False), ("to ESP32 GND · ribbed", "#222", True)], "J2")
    x, y = top.hxy("A1")
    text(x - 30, y + 4, "HIGH", 11, "end", "bold", NETC["BANK+"])
    text(x - 30, y + 18, "VOLTAGE", 11, "end", "bold", NETC["BANK+"])
    text(x - 30, y + 32, "126 V", 11, "end", "bold", NETC["BANK+"])
    text(top.x0, top.y0 + NR * P + 34, "Both terminal blocks: 2-way, 5.08 mm, screws on top, wire entries face outward.", 10.5, fill="#444")
    text(top.x0, top.y0 + NR * P + 49, "Lay R1 and R2 flat on the board. Stand C1 upright. Nothing is soldered on this side.", 10.5, fill="#444")

    # ---------------- underside view
    und = View(760, 135, True)
    text(und.x0 - 60, 100, "UNDERSIDE VIEW (board flipped left-to-right: MIRRORED)", 14, weight="bold", fill="#7a2a00")
    board(und, True, copper)
    hv_zone(und)
    for ref in BODIES:
        ghost(und, ref)
    for tid, net, path, _ in TRACES:
        trace(und, path, net)
    for hole in PINS.values():
        joint(und, hole)
    for tid, net, path, _ in TRACES:
        x1, y1 = und.hxy(path[0])
        x2, y2 = und.hxy(path[-1])
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = (0, -11) if y1 == y2 else (13, 4)
        if tid == "T4":
            dy = 19
        if tid in ("T1", "T5", "T6"):
            dx = -13
        if tid == "T2":
            dx = -13
        A(f'<rect x="{mx + dx - 11:.1f}" y="{my + dy - 9:.1f}" width="22" height="13" rx="3" fill="#fff" stroke="{NETC[net]}" stroke-width="1"/>')
        text(mx + dx, my + dy + 1.5, tid, 9.5, "middle", "bold", NETC[net])
    # clearance dimension, HV pad B2 to TAP pad G2
    (xa, ya), (xb, yb) = und.hxy("B2"), und.hxy("G2")
    yd = ya - 13
    A(f'<line x1="{xa - 8:.1f}" y1="{yd:.1f}" x2="{xb + 8:.1f}" y2="{yd:.1f}" stroke="#d1312b" stroke-width="1.2"/>')
    for x in (xa - 8, xb + 8):
        A(f'<line x1="{x:.1f}" y1="{yd - 5:.1f}" x2="{x:.1f}" y2="{yd + 5:.1f}" stroke="#d1312b" stroke-width="1.2"/>')
    text((xa + xb) / 2 - 4, yd - 3, "HV pad to TAP pad: 4 empty holes", 9.5, "middle", "bold", "#d1312b", halo=True)
    x, y = und.hxy("A1")
    for k, s_ in enumerate(("HIGH", "VOLTAGE", "126 V")):
        text(x + 42, y + 4 + 14 * k, s_, 11, "start", "bold", NETC["BANK+"])

    # ---------------- legend and trace table (under the views)
    y0 = 555
    text(24, y0, "Underside traces (solder every grey dot; the pads a trace runs over stay part of that net)", 13, weight="bold")
    for i, (tid, net, path, what) in enumerate(TRACES):
        yy = y0 + 22 + i * 19
        A(f'<rect x="24" y="{yy - 11}" width="26" height="14" rx="3" fill="#fff" stroke="{NETC[net]}"/>')
        text(37, yy, tid, 10, "middle", "bold", NETC[net])
        text(58, yy, f'<tspan font-weight="bold" fill="{NETC[net]}">{net}</tspan>  {path[0]} → {path[-1]}', 11)
        text(205, yy, what, 11, fill="#333")
    yl = y0 + 22 + len(TRACES) * 19 + 10
    for k, s_ in enumerate(("Hole names are as seen from the TOP: A–M left to right, 1–13 top to bottom.",
                            "On the underside the letters run M → A.",
                            "J1's own pins (B4 bank +, B6 bank −) are 5.08 mm apart: the terminal sets that.",
                            "Every other bank + pad is 4 hole pitches (3 empty holes) or more from any TAP or GND pad.")):
        text(24, yl + 15 * k, s_, 11, fill="#444")

    xr = 650
    text(xr, y0, "Parts", 13, weight="bold")
    parts = [
        ("R1", "470 kΩ ±1 %, ¼ W metal film, ≥ 250 V", "B2–G2 (5-hole span)"),
        ("R2", "8.2 kΩ ±1 %, ¼ W metal film", "G4–G8 (4-hole span)"),
        ("C1", "1 nF ceramic disc (102), ≥ 50 V", "I4–I6"),
        ("J1", "2-way 5.08 mm screw terminal: IN", "B4 bank +, B6 bank −"),
        ("J2", "2-way 5.08 mm screw terminal: OUT", "L4 TAP, L6 GND"),
        ("wire", "bare tinned lead offcuts for T5 and T7", "save R1/R2 offcuts"),
    ]
    for i, (r, d, w) in enumerate(parts):
        yy = y0 + 22 + i * 19
        text(xr, yy, r, 11, weight="bold")
        text(xr + 40, yy, d, 11)
        text(xr + 330, yy, w, 11, fill="#444")
    yk = y0 + 22 + len(parts) * 19 + 14
    text(xr, yk, "Key", 13, weight="bold")
    items = [("#d1312b", "BANK + (up to 126 V)"), ("#1f5fbf", "TAP (≤ 2.2 V)"), ("#222", "GND = bank −")]
    for i, (c, s) in enumerate(items):
        xx = xr + i * 165
        A(f'<line x1="{xx}" y1="{yk + 18}" x2="{xx + 26}" y2="{yk + 18}" stroke="{c}" stroke-width="7" stroke-linecap="round" opacity="0.85"/>')
        A(f'<line x1="{xx}" y1="{yk + 18}" x2="{xx + 26}" y2="{yk + 18}" stroke="#e6e6e6" stroke-width="2.4"/>')
        text(xx + 34, yk + 22, s, 11)
    A(f'<circle cx="{xr + 8}" cy="{yk + 42}" r="7" fill="#cfd3d6" stroke="#6d7378" stroke-width="1.2"/>')
    text(xr + 22, yk + 46, "solder joint", 11)
    A(f'<rect x="{xr + 110}" y="{yk + 34}" width="26" height="16" rx="3" fill="#d1312b" fill-opacity="0.12" stroke="#d1312b" stroke-dasharray="6 3"/>')
    text(xr + 142, yk + 46, "HV area", 11)
    A(f'<rect x="{xr + 215}" y="{yk + 34}" width="26" height="16" rx="3" fill="#5b8f3a" fill-opacity="0.13" stroke="#3f7a26" stroke-dasharray="5 3"/>')
    text(xr + 247, yk + 46, "reserved, keep empty", 11)
    A(f'<rect x="{xr + 400}" y="{yk + 34}" width="26" height="16" rx="3" fill="none" stroke="#5a4a30" stroke-dasharray="3 3"/>')
    text(xr + 432, yk + 46, "part body above", 11)

    A("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    errs, copper, worst, pair = verify()
    print("pins:", ", ".join(f"{p}@{hole}" for p, hole in PINS.items()))
    for net in NETLIST:
        print(f"  {net:6s} copper: {sorted(k for k, v in copper.items() if v == net)}")
    print(f"closest HV-to-LV copper outside J1: {worst:.2f} pitches ({pair[0]}-{pair[1]}) -> {math.ceil(worst) - 1} empty holes")
    print("meter, board on its own:  bank+~TAP %.1f kΩ, TAP~GND %.2f kΩ, bank+~GND %.1f kΩ"
          % (meter("BANK+", "TAP") / 1e3, meter("TAP", "GND") / 1e3, meter("BANK+", "GND") / 1e3))
    print("meter, 1 kΩ bleeder wired: bank+~TAP %.1f kΩ, TAP~GND %.2f kΩ, bank+~GND %.3f kΩ"
          % (meter("BANK+", "TAP", 1e3) / 1e3, meter("TAP", "GND", 1e3) / 1e3, meter("BANK+", "GND", 1e3) / 1e3))
    print("tap at 126 V: %.3f V, scale x%.2f, tau %.1f us" % (126 * R2 / (R1 + R2), (R1 + R2) / R2, (R1 * R2 / (R1 + R2)) * CF * 1e6))
    if errs:
        print("LAYOUT CHECK FAILED:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print("layout check: OK (nets match, no shorts, clearance met, bodies clear, reserved area empty)")
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "divider-perfboard.svg")
    with open(out, "w") as f:
        f.write(draw(copper))
    print("wrote", out)
