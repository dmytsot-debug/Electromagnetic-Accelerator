#!/usr/bin/env python3
"""Breadboard layouts for the two bench simulations.

  gate     optical gate sim: two IR gates, trigger LED, arm button, OLED
  divider  bank-voltage divider sim: 470k / 10k / 1 nF into D34, OLED

One data model (parts + wires, addressed by breadboard hole) feeds both the
netlist check (no shorts, every net as designed, no hole used twice) and the
SVG drawings. Both sims use different holes, so they can sit on the board
at the same time.

Board: full-size 830-point breadboard, 63 rows, columns a-e | channel | f-j.
The ESP32 is OFF the board; every ESP32 pin reaches the board on a
female-to-male jumper.

Usage: python3 make_layouts.py <outdir>
"""
import sys
import os

G, D = "gate", "divider"
BOTH = (G, D)

# name -> (kind, [(terminal, row, col), ...], sims)
PARTS = {
    # gate 1 (cut-off gate), sensor on the left half, emitter on the right
    "PT1":   ("PT",   [("PT1.C", 5, "a"), ("PT1.E", 6, "a")], (G,)),
    "RP1":   ("R10k", [("RP1.1", 2, "b"), ("RP1.2", 5, "b")], (G,)),
    "LED1":  ("IR",   [("LED1.A", 5, "j"), ("LED1.K", 6, "j")], (G,)),
    "RL1":   ("R220", [("RL1.1", 2, "i"), ("RL1.2", 5, "i")], (G,)),
    # gate 2 (chronograph gate) = gate 1 shifted 39 rows (99.06 mm)
    "PT2":   ("PT",   [("PT2.C", 44, "a"), ("PT2.E", 45, "a")], (G,)),
    "RP2":   ("R10k", [("RP2.1", 41, "b"), ("RP2.2", 44, "b")], (G,)),
    "LED2":  ("IR",   [("LED2.A", 44, "j"), ("LED2.K", 45, "j")], (G,)),
    "RL2":   ("R220", [("RL2.1", 41, "i"), ("RL2.2", 44, "i")], (G,)),
    # trigger LED: stands in for the IGBT gate
    "RT":    ("R220", [("RT.1", 26, "b"), ("RT.2", 29, "b")], (G,)),
    "LEDT":  ("LED",  [("LEDT.A", 29, "c"), ("LEDT.K", 30, "c")], (G,)),
    # arm / fire button, straddles the channel
    "BTN":   ("BTN",  [("BTN.1a", 59, "e"), ("BTN.1b", 59, "f"),
                       ("BTN.2a", 61, "e"), ("BTN.2b", 61, "f")], (G,)),
    # OLED plugged straight into column a (pin order GND VCC SCL SDA)
    "OLED":  ("OLED", [("OLED.GND", 51, "a"), ("OLED.VCC", 52, "a"),
                       ("OLED.SCL", 53, "a"), ("OLED.SDA", 54, "a")], BOTH),
    # bank-voltage divider
    "R470":  ("R470k", [("R470.1", 12, "d"), ("R470.2", 16, "d")], (D,)),
    "R10":   ("R10k",  [("R10.1", 16, "c"), ("R10.2", 19, "c")], (D,)),
    "C1":    ("CAP",   [("C1.1", 16, "b"), ("C1.2", 19, "b")], (D,)),
}

H = lambda r, c: ("h", r, c)
RL = lambda rail, r: ("r", rail, r)
XP = lambda n: ("x", n)

# off-board pins (ESP32 and bench-supply clips): name -> row they are drawn at
OFF = {"D27": 5, "3V3": 8, "GND": 9, "SUP+": 12, "D34": 16, "SUP-": 22,
       "D18": 26, "D26": 44, "D22": 53, "D21": 54, "D25": 59}

# (label, colour, end A, end B, sims, jumper type)
WIRES = [
    ("ESP32 3V3 → + rail",        "3v3", XP("3V3"), RL("L+", 8), BOTH, "FM"),
    ("ESP32 GND → − rail",        "gnd", XP("GND"), RL("L-", 9), BOTH, "FM"),
    ("ESP32 D27 → gate 1 signal", "d27", XP("D27"), H(5, "c"), (G,), "FM"),
    ("ESP32 D26 → gate 2 signal", "d26", XP("D26"), H(44, "c"), (G,), "FM"),
    ("ESP32 D18 → trigger LED",   "d18", XP("D18"), H(26, "a"), (G,), "FM"),
    ("ESP32 D25 → button",        "d25", XP("D25"), H(59, "c"), (G,), "FM"),
    ("ESP32 D22 → OLED SCL",      "i2c", XP("D22"), H(53, "b"), BOTH, "FM"),
    ("ESP32 D21 → OLED SDA",      "i2c", XP("D21"), H(54, "b"), BOTH, "FM"),
    ("OLED GND",                  "gnd", H(51, "b"), RL("L-", 51), BOTH, "MM"),
    ("OLED VCC",                  "3v3", H(52, "b"), RL("L+", 52), BOTH, "MM"),
    ("bridge + rails",            "3v3", RL("L+", 62), RL("R+", 62), (G,), "MM"),
    ("bridge − rails",            "gnd", RL("L-", 63), RL("R-", 63), (G,), "MM"),
    ("gate 1 pull-up 10 kΩ",      "3v3", H(2, "a"), RL("L+", 2), (G,), "MM"),
    ("gate 1 sensor emitter",     "gnd", H(6, "b"), RL("L-", 6), (G,), "MM"),
    ("gate 1 IR LED 220 Ω",       "3v3", H(2, "j"), RL("R+", 2), (G,), "MM"),
    ("gate 1 IR LED −",           "gnd", H(6, "i"), RL("R-", 6), (G,), "MM"),
    ("gate 2 pull-up 10 kΩ",      "3v3", H(41, "a"), RL("L+", 41), (G,), "MM"),
    ("gate 2 sensor emitter",     "gnd", H(45, "b"), RL("L-", 45), (G,), "MM"),
    ("gate 2 IR LED 220 Ω",       "3v3", H(41, "j"), RL("R+", 41), (G,), "MM"),
    ("gate 2 IR LED −",           "gnd", H(45, "i"), RL("R-", 45), (G,), "MM"),
    ("trigger LED −",             "gnd", H(30, "a"), RL("L-", 30), (G,), "MM"),
    ("button → − rail",           "gnd", H(61, "j"), RL("R-", 61), (G,), "MM"),
    ("ESP32 D34 → divider node",  "d34", XP("D34"), H(16, "a"), (D,), "FM"),
    ("divider bottom → − rail",   "gnd", H(19, "a"), RL("L-", 19), (D,), "MM"),
    ("supply + clip → 470 kΩ",    "hv",  XP("SUP+"), H(12, "a"), (D,), "MM"),
    ("supply − clip → − rail",    "gnd", XP("SUP-"), RL("L-", 22), (D,), "MM"),
]

EXPECTED = {
    "3V3": ({"X.3V3", "RAIL.L+", "OLED.VCC"}, BOTH),
    "3V3g": ({"X.3V3", "RAIL.R+", "RP1.1", "RL1.1", "RP2.1", "RL2.1"}, (G,)),
    "GND": ({"X.GND", "RAIL.L-", "OLED.GND"}, BOTH),
    "GNDg": ({"X.GND", "RAIL.R-", "PT1.E", "LED1.K", "PT2.E", "LED2.K",
              "LEDT.K", "BTN.2b"}, (G,)),
    "GNDd": ({"X.GND", "R10.2", "C1.2", "X.SUP-"}, (D,)),
    "D27": ({"X.D27", "RP1.2", "PT1.C"}, (G,)),
    "D26": ({"X.D26", "RP2.2", "PT2.C"}, (G,)),
    "IR1_mid": ({"RL1.2", "LED1.A"}, (G,)),
    "IR2_mid": ({"RL2.2", "LED2.A"}, (G,)),
    "D18": ({"X.D18", "RT.1"}, (G,)),
    "trig_mid": ({"RT.2", "LEDT.A"}, (G,)),
    "D25": ({"X.D25", "BTN.1a"}, (G,)),
    "D22": ({"X.D22", "OLED.SCL"}, BOTH),
    "D21": ({"X.D21", "OLED.SDA"}, BOTH),
    "HV": ({"X.SUP+", "R470.1"}, (D,)),
    "D34": ({"X.D34", "R470.2", "R10.1", "C1.1"}, (D,)),
}
# nets that are the same net under two names
ALIAS = {"3V3g": "3V3", "GNDg": "GND", "GNDd": "GND"}


def half(col):
    return "L" if col in "abcde" else "R"


def node_of(ep):
    if ep[0] == "h":
        return ("S", half(ep[2]), ep[1])
    if ep[0] == "r":
        return ("RAIL", ep[1])
    return ("X", ep[1])


def verify(sims, button_orientation=0):
    """Check the layout for the given set of sims built on one board."""
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    on = lambda s: any(x in sims for x in s)
    errors, terminals, used = [], {}, {}

    def claim(key, what):
        if key in used:
            errors.append(f"hole {key} used twice: {used[key]} and {what}")
        used[key] = what

    for label, _, a, b, s, _ in WIRES:
        if not on(s):
            continue
        union(node_of(a), node_of(b))
        for ep in (a, b):
            if ep[0] in ("h", "r"):
                claim(ep, label)
    for name, (kind, legs, s) in PARTS.items():
        if not on(s):
            continue
        for term, r, c in legs:
            terminals[term] = ("S", half(c), r)
            claim(("h", r, c), term)
        if kind == "BTN":   # the two possible ways round a tactile switch
            n = {t: ("S", half(c), r) for t, r, c in legs}
            pairs = [("BTN.1a", "BTN.1b"), ("BTN.2a", "BTN.2b")] if button_orientation == 0 \
                else [("BTN.1a", "BTN.2a"), ("BTN.1b", "BTN.2b")]
            for p, q in pairs:
                union(n[p], n[q])
        elif kind != "OLED":
            ns = [("S", half(c), r) for _, r, c in legs]
            if ns[0] == ns[1]:
                errors.append(f"{name}: both legs in the same strip")
            span = abs(legs[1][1] - legs[0][1])
            lo, hi = {"PT": (1, 1), "IR": (1, 1), "LED": (1, 1), "CAP": (2, 3)}.get(kind, (3, 5))
            if not lo <= span <= hi:
                errors.append(f"{name}: legs {span} rows apart, want {lo}-{hi}")
    for rail in ("L+", "L-", "R+", "R-"):
        terminals["RAIL." + rail] = ("RAIL", rail)
    for o in OFF:
        terminals["X." + o] = ("X", o)

    roots = {}
    for net, (terms, s) in EXPECTED.items():
        if not on(s):
            continue
        rs = {find(terminals[t]) for t in terms}
        if len(rs) != 1:
            errors.append(f"net {net}: not all connected {sorted(terms)}")
        roots[net] = rs.pop()
    seen = {}
    for net, r in roots.items():
        base = ALIAS.get(net, net)
        if r in seen and seen[r] != base:
            errors.append(f"SHORT: net {base} is connected to net {seen[r]}")
        seen[r] = base
    expected_terms = set().union(*[t for t, s in EXPECTED.values() if on(s)])
    for t, n in terminals.items():
        if t not in expected_terms and find(n) in seen and not t.startswith(("X.", "RAIL.", "BTN.")):
            errors.append(f"{t} is connected to net {seen[find(n)]} by accident")

    # high-voltage row: nothing in it but the 470k and the supply clip wire,
    # and the rows either side of it on that half stay empty
    if D in sims:
        hv_row = PARTS["R470"][1][0][1]
        for key, what in used.items():
            if key[0] == "h" and half(key[2]) == "L":
                if key[1] == hv_row and what not in ("R470.1", "supply + clip → 470 kΩ"):
                    errors.append(f"{what} sits in the high-voltage row {hv_row}")
                if key[1] in (hv_row - 1, hv_row + 1):
                    errors.append(f"{what} sits next to the high-voltage row (row {key[1]})")
    spacing = (PARTS["PT2"][1][0][1] - PARTS["PT1"][1][0][1]) * 2.54
    return errors, spacing


# ----------------------------------------------------------------------------
# Drawing
# ----------------------------------------------------------------------------
P = 20
XA = 520
Y1 = 170
NROWS = 63
CI = {"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 7, "g": 8, "h": 9, "i": 10, "j": 11}
RAILX = {"L+": -3.8, "L-": -2.8, "R-": 13.8, "R+": 14.8}
COL = {"3v3": "#d62828", "gnd": "#3a3a3a", "d27": "#e07b1a", "d26": "#8e44ad",
       "d18": "#2a9d3a", "d25": "#0f9aa8", "i2c": "#2f6fde", "d34": "#c2185b",
       "hv": "#ff3d00"}
CNAME = {"3v3": "red", "gnd": "black", "d27": "orange", "d26": "purple",
         "d18": "green", "d25": "teal", "i2c": "blue", "d34": "pink", "hv": "bright red"}
PADX = 250
BANDS = {"R220": ["#d62828", "#d62828", "#7a4a1e"], "R10k": ["#7a4a1e", "#111", "#f08c1a"],
         "R470k": ["#f2d21b", "#7b3fa0", "#f2d21b"]}
RLABEL = {"R220": "220 Ω", "R10k": "10 kΩ", "R470k": "470 kΩ"}


def X(c):
    return XA + (CI[c] if isinstance(c, str) else c) * P


def Y(r):
    return Y1 + (r - 1) * P


def ep_xy(ep):
    if ep[0] == "h":
        return X(ep[2]), Y(ep[1])
    if ep[0] == "r":
        return X(RAILX[ep[1]]), Y(ep[2])
    return PADX, Y(OFF[ep[1]])


def fmt(ep):
    if ep[0] == "h":
        return f"hole {ep[1]}{ep[2]}"
    if ep[0] == "r":
        side = "left" if ep[1][0] == "L" else "right"
        return f"{side} {'+' if '+' in ep[1] else '−'} rail"
    n = ep[1]
    return {"SUP+": "supply + clip", "SUP-": "supply − clip"}.get(n, f"ESP32 {n}")


def build_svg(sim):
    on = lambda s: sim in s
    out = []
    a = out.append
    W, Hh = 1640, Y(NROWS) + 130

    def txt(x, y, s, size=11, fill="#222", anchor="start", bold=False, halo=False):
        w = ' font-weight="bold"' if bold else ""
        h = ' stroke="#f4f0e4" stroke-width="3.5" paint-order="stroke"' if halo else ""
        a(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
          f'text-anchor="{anchor}"{w}{h}>{s}</text>')

    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" '
      f'viewBox="0 0 {W} {Hh}" font-family="Helvetica, Arial, sans-serif">')
    a(f'<rect width="{W}" height="{Hh}" fill="#fff"/>')
    title = {G: "Breadboard layout: optical gate simulation",
             D: "Breadboard layout: bank-voltage divider simulation"}[sim]
    sub = {G: "Full-size 830-point breadboard. ESP32 off the board on female-to-male jumpers. "
              "The card slides down the centre channel, gate 1 then gate 2.",
           D: "Same board, same ESP32 jumpers. The bench supply feeds the divider; no capacitors "
              "are connected. Nothing here stores energy."}[sim]
    txt(W / 2, 44, title, 27, "#111", "middle", True)
    txt(W / 2, 72, sub, 14, "#555", "middle")

    # ---- board ----
    bx0, bx1 = X(RAILX["L+"]) - 36, X(RAILX["R+"]) + 36
    by0, by1 = Y(1) - 28, Y(NROWS) + 28
    a(f'<rect x="{bx0}" y="{by0}" width="{bx1-bx0}" height="{by1-by0}" rx="10" '
      f'fill="#f4f0e4" stroke="#b9b29d" stroke-width="2"/>')
    a(f'<rect x="{X(5)+2}" y="{by0+4}" width="{2*P-4}" height="{by1-by0-8}" fill="#ddd6c4"/>')
    for rail, x in RAILX.items():
        c = "#e57373" if "+" in rail else "#6f93d6"
        a(f'<line x1="{X(x)}" y1="{by0+10}" x2="{X(x)}" y2="{by1-10}" stroke="{c}" stroke-width="2"/>')
        s = "+" if "+" in rail else "−"
        for yy in (by0 - 8,):
            txt(X(x), yy, s, 20, "#d62828" if s == "+" else "#2f6fde", "middle", True)
    for r in range(1, NROWS + 1):
        for c in CI:
            a(f'<rect x="{X(c)-3}" y="{Y(r)-3}" width="6" height="6" fill="#8d8776"/>')
        for x in RAILX.values():
            a(f'<rect x="{X(x)-3}" y="{Y(r)-3}" width="6" height="6" fill="#8d8776"/>')
        big = r == 1 or r % 5 == 0
        for xx in (X(-1.4), X(12.4)):
            txt(xx, Y(r) + 4, str(r), 11.5 if big else 10, "#222" if big else "#888", "middle", big)
    for c in CI:
        for yy in (by0 - 8, by1 + 18):
            txt(X(c), yy, c, 14, "#555", "middle", True)

    # ---- parts ----
    def resistor(kind, legs, label_side):
        (_, r1, c), (_, r2, _) = legs
        x, ya, yb = X(c), Y(r1), Y(r2)
        a(f'<line x1="{x}" y1="{ya}" x2="{x}" y2="{yb}" stroke="#777" stroke-width="2"/>')
        b0, b1 = ya + 9, yb - 9
        a(f'<rect x="{x-6.5}" y="{b0}" width="13" height="{b1-b0}" rx="5" fill="#e8cf9a" stroke="#8a6d3b"/>')
        for i, bc in enumerate(BANDS[kind]):
            a(f'<rect x="{x-6.5}" y="{b0+7+i*9}" width="13" height="4.5" fill="{bc}"/>')
        for yy in (ya, yb):
            a(f'<circle cx="{x}" cy="{yy}" r="3.2" fill="#444"/>')
        dx, anc = (13, "start") if label_side == "right" else (-13, "end")
        txt(x + dx, (ya + yb) / 2 + 4, RLABEL[kind], 12, "#111", anc, True, True)

    def two_leg(kind, legs):
        (_, r1, c), (_, r2, _) = legs
        x, ya, yb = X(c), Y(r1), Y(r2)
        inward = 1 if half(c) == "L" else -1
        cx, cy = x + inward * 5, (ya + yb) / 2
        if kind == "LED":
            cx = x + 26
        fill = {"PT": "#3b3b46", "IR": "#bfe3f5", "LED": "#35b04a"}[kind]
        for yy in (ya, yb):
            a(f'<line x1="{x}" y1="{yy}" x2="{cx}" y2="{cy}" stroke="#777" stroke-width="2"/>')
            a(f'<circle cx="{x}" cy="{yy}" r="3.2" fill="#444"/>')
        a(f'<circle cx="{cx}" cy="{cy}" r="11" fill="{fill}" stroke="#222" stroke-width="1.5"/>')
        return cx, cy

    for name, (kind, legs, s) in PARTS.items():
        if not on(s):
            continue
        if kind in BANDS:
            resistor(kind, legs, "left" if name in ("RL1", "RL2") else "right")
        elif kind == "CAP":
            (_, r1, c), (_, r2, _) = legs
            x, ya, yb = X(c), Y(r1), Y(r2)
            a(f'<line x1="{x}" y1="{ya}" x2="{x}" y2="{yb}" stroke="#777" stroke-width="2"/>')
            a(f'<ellipse cx="{x}" cy="{(ya+yb)/2}" rx="6" ry="13" fill="#d98a2b" stroke="#7a4a1e"/>')
            for yy in (ya, yb):
                a(f'<circle cx="{x}" cy="{yy}" r="3.2" fill="#444"/>')
        elif kind == "BTN":
            x0, x1_, y0, y1_ = X("e"), X("f"), Y(legs[0][1]), Y(legs[2][1])
            a(f'<rect x="{x0-6}" y="{y0-8}" width="{x1_-x0+12}" height="{y1_-y0+16}" rx="4" '
              f'fill="#2b2b2b" stroke="#000"/>')
            a(f'<circle cx="{(x0+x1_)/2}" cy="{(y0+y1_)/2}" r="11" fill="#c0392b" stroke="#000"/>')
            for _, r, c in legs:
                a(f'<circle cx="{X(c)}" cy="{Y(r)}" r="3.2" fill="#bbb" stroke="#444"/>')
            txt(X("g") - 4, y1_ + 30, "ARM / FIRE button", 12, "#111", "start", True, True)
        elif kind == "OLED":
            r0, r1 = legs[0][1], legs[-1][1]
            ymid = (Y(r0) + Y(r1)) / 2
            a(f'<rect x="{X("a")-9}" y="{ymid-106}" width="18" height="212" rx="3" '
              f'fill="#1f3b63" stroke="#0c1c33" opacity="0.92"/>')
            for t, r, c in legs:
                a(f'<circle cx="{X(c)}" cy="{Y(r)}" r="3.4" fill="#c9a227"/>')
                txt(X("c") + 4 if t.endswith(("GND", "VCC")) else X("c") + 4, Y(r) + 4,
                    t.split(".")[1], 10.5, "#1f3b63", "start", True, True)
            txt(X("a"), ymid - 112, "OLED", 11, "#1f3b63", "middle", True, True)
            txt(X("c") + 4, Y(r1) + 24, "OLED stands upright in column a,", 10.5, "#555", "start", False, True)
            txt(X("c") + 4, Y(r1) + 38, "rows 51 to 54. Your pin order may", 10.5, "#555", "start", False, True)
            txt(X("c") + 4, Y(r1) + 52, "differ: match wires by the LABELS.", 10.5, "#a00", "start", True, True)

    if sim == G:
        for n, (pt, led, lab, pin) in enumerate(
                [("PT1", "LED1", "GATE 1 · cut-off", "D27"), ("PT2", "LED2", "GATE 2 · chronograph", "D26")]):
            px, py = two_leg("PT", PARTS[pt][1])
            lx, ly = two_leg("IR", PARTS[led][1])
            a(f'<line x1="{lx-13}" y1="{ly}" x2="{px+21}" y2="{py}" stroke="#e53935" '
              f'stroke-width="3" stroke-dasharray="7 5"/>')
            a(f'<path d="M{px+13} {py} l9 -5 v10 z" fill="#e53935"/>')
            txt(X(5.5), ly - 7, "IR beam", 10, "#c62828", "middle", True, True)
            r = PARTS[pt][1][0][1]
            txt(X(5.5), Y(r) - 88, lab, 13.5, "#7a4a00", "middle", True, True)
            txt(X(5.5), Y(r) - 73, f"signal on {pin}", 11, "#7a4a00", "middle", False, True)
            txt(X("a") - 8, Y(r + 2) + 4, "phototransistor", 11, "#111", "start", True, True)
            txt(X("a") - 8, Y(r + 2) + 18, "SHORT leg: row " + str(r), 10.5, "#a00", "start", True, True)
            txt(X("j") + 8, Y(r + 2) + 4, "IR LED", 11, "#111", "end", True, True)
            txt(X("j") + 8, Y(r + 2) + 18, "LONG leg: row " + str(r), 10.5, "#a00", "end", True, True)
        tx, ty = two_leg("LED", PARTS["LEDT"][1])
        txt(tx + 16, ty + 1, "trigger LED", 12, "#111", "start", True, True)
        txt(tx + 16, ty + 15, "= IGBT gate signal", 10.5, "#555", "start", False, True)
        txt(tx + 16, ty + 29, "long leg in row 29", 10.5, "#a00", "start", True, True)
        # the card
        cx = X(5.5)
        a(f'<path d="M{cx-4} {Y(11)} h8 v{12*P-10} l-4 10 l-4 -10 z" fill="#f0d58c" stroke="#8a6d3b" stroke-width="1.5"/>')
        for i, s_ in enumerate(["card = the slug", "30 mm, on edge,", "slides down", "the channel"]):
            txt(cx + 14, Y(15) + i * 15, s_, 11, "#333", "start", i == 0, True)
        bxr = X(RAILX["R+"]) + 58
        a(f'<path d="M{bxr-8} {Y(5.5)} h8 V{Y(44.5)} h-8" fill="none" stroke="#555" stroke-width="1.5"/>')
        a(f'<text x="{bxr+16}" y="{(Y(5.5)+Y(44.5))/2}" font-size="12.5" fill="#333" text-anchor="middle" '
          f'transform="rotate(90 {bxr+16} {(Y(5.5)+Y(44.5))/2})">gate spacing 39 rows = 99.1 mm</text>')
    else:
        r = PARTS["R470"][1][0][1]
        a(f'<rect x="{X("a")-12}" y="{Y(r)-10}" width="{4*P+24}" height="20" rx="6" fill="none" '
          f'stroke="#ff3d00" stroke-width="2" stroke-dasharray="5 4"/>')
        txt(X("f") - 6, Y(r) - 12, "HIGH-VOLTAGE ROW: up to 120 V", 12, "#d32f2f", "start", True, True)
        txt(X("f") - 6, Y(r) + 3, "left rows 11 and 13 stay empty;", 10.5, "#d32f2f", "start", False, True)
        txt(X("f") - 6, Y(r) + 17, "hands off while the output is on", 10.5, "#d32f2f", "start", False, True)
        txt(X("f") - 6, Y(16) + 4, "divider node, row 16: bank V ÷ 48", 11.5, "#111", "start", True, True)
        txt(X("f") - 6, Y(16) + 19, "120 V in gives 2.50 V here", 10.5, "#555", "start", False, True)
        txt(X("f") - 6, Y(18) + 12, "1 nF (code 102) in column b,", 10.5, "#555", "start", False, True)
        txt(X("f") - 6, Y(18) + 26, "10 kΩ in column c, both row 16 to 19", 10.5, "#555", "start", False, True)

    # ---- off-board pads ----
    used_pads = set()
    for _, _, A, B, s, _ in WIRES:
        if on(s):
            for ep in (A, B):
                if ep[0] == "x":
                    used_pads.add(ep[1])
    esp = [p for p in used_pads if not p.startswith("SUP")]
    ys = [Y(OFF[p]) for p in esp]
    a(f'<rect x="{PADX-150}" y="{min(ys)-46}" width="140" height="{max(ys)-min(ys)+92}" rx="10" fill="#222"/>')
    txt(PADX - 80, min(ys) - 58, "ESP32 (off the board)", 14, "#111", "middle", True)
    txt(PADX - 80, max(ys) + 66, "pins drawn in wiring order,", 11, "#555", "middle")
    txt(PADX - 80, max(ys) + 81, "not their order on the board", 11, "#555", "middle")
    txt(PADX - 80, max(ys) + 100, "female end on the ESP32 pin", 11, "#a00", "middle", True)
    pin_col = {}
    for _, key, A, B, s, _ in WIRES:
        if on(s) and A[0] == "x":
            pin_col[A[1]] = COL[key]
    for p in sorted(used_pads, key=lambda n: OFF[n]):
        y = Y(OFF[p])
        if p.startswith("SUP"):
            c = "#d32f2f" if p == "SUP+" else "#222"
            a(f'<rect x="{PADX-150}" y="{y-13}" width="140" height="26" rx="6" fill="#fff" stroke="{c}" stroke-width="2.5"/>')
            txt(PADX - 80, y + 5, "bench supply " + ("+" if p == "SUP+" else "−"), 12.5, c, "middle", True)
        else:
            txt(PADX - 26, y + 5, p, 13.5, "#fff", "end", True)
        a(f'<circle cx="{PADX-14}" cy="{y}" r="7" fill="{pin_col[p]}" stroke="#fff" stroke-width="2"/>')

    # ---- wires ----
    def path(A, B):
        (x1, y1), (x2, y2) = ep_xy(A), ep_xy(B)
        if A[0] == "x":
            x1 -= 8
            return f'M{x1} {y1} C{x1+110} {y1} {x2-90} {y2} {x2} {y2}'
        if A[0] == "r" and B[0] == "r":
            yb = by1 + (34 if "+" in A[1] else 62)
            return f'M{x1} {y1} C{x1} {yb+30} {x2} {yb+30} {x2} {y2}'
        return f'M{x1} {y1} Q{(x1+x2)/2} {y1-11} {x2} {y2}'

    for label, key, A, B, s, _ in WIRES:
        if not on(s):
            continue
        d, c = path(A, B), COL[key]
        a(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="7.5" stroke-linecap="round"/>')
        a(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="4.2" stroke-linecap="round"/>')
        for ep in (A, B):
            if ep[0] != "x":
                x, y = ep_xy(ep)
                a(f'<circle cx="{x}" cy="{y}" r="4.2" fill="{c}" stroke="#fff" stroke-width="1.5"/>')
    if sim == G:
        txt(X(5.5), by1 + 74, "rail bridges loop round the end of the board, clear of the channel",
            11, "#555", "middle")

    # ---- right panel ----
    px = X(RAILX["R+"]) + 120
    y = Y(1) - 6
    txt(px, y, "Parts", 18, "#111", "start", True)
    nfm = sum(1 for w in WIRES if on(w[4]) and w[5] == "FM")
    nmm = sum(1 for w in WIRES if on(w[4]) and w[5] == "MM")
    if sim == G:
        parts = [("ESP32 dev board", "x1", "off the board"),
                 ("OLED SSD1306, 4 pin", "x1", "upright in column a"),
                 ("IR LED, 940 nm, 5 mm", "x2", "clear or blue-tinted"),
                 ("Phototransistor, 5 mm", "x2", "usually the dark one"),
                 ("Resistor 220 Ω (red-red-brown)", "x3", "2 IR LEDs + trigger LED"),
                 ("Resistor 10 kΩ (brown-black-orange)", "x2", "sensor pull-ups"),
                 ("LED, green", "x1", "trigger indicator"),
                 ("Push button, 4 leg", "x1", "arm / fire"),
                 ("Jumpers, female-to-male", f"x{nfm}", "ESP32 to board"),
                 ("Jumpers, male-to-male", f"x{nmm}", ""),
                 ("Card strip, 30 x 15 mm", "x1", "tape to a pencil")]
    else:
        parts = [("ESP32 dev board", "x1", "off the board, on a power bank"),
                 ("OLED SSD1306, 4 pin", "x1", "upright in column a"),
                 ("Resistor 470 kΩ (yellow-violet-yellow)", "x1", "top of the divider"),
                 ("Resistor 10 kΩ (brown-black-orange)", "x1", "bottom of the divider"),
                 ("Capacitor 1 nF ceramic (102)", "x1", "across the 10 kΩ"),
                 ("Jumpers, female-to-male", f"x{nfm}", "ESP32 to board"),
                 ("Jumpers, male-to-male", f"x{nmm}", "2 are for the supply clips"),
                 ("Bench supply, multimeter", "", "meter on the supply terminals")]
    y += 24
    for nm, q, note in parts:
        txt(px, y, nm, 12.5, "#222", "start", True)
        txt(px + 262, y, q, 12.5, "#222", "start", True)
        txt(px + 300, y, note, 11.5, "#666")
        y += 21
    y += 16
    txt(px, y, "Wires (hole = row number + column letter)", 18, "#111", "start", True)
    y += 10
    n = 0
    for label, key, A, B, s, kind in WIRES:
        if not on(s):
            continue
        n += 1
        y += 24
        a(f'<rect x="{px}" y="{y-11}" width="32" height="9" rx="4" fill="{COL[key]}"/>')
        txt(px + 44, y, str(n), 12, "#777", "start", True)
        txt(px + 68, y, label, 12.5, "#222", "start", True)
        txt(px + 262, y, f"{fmt(A)} → {fmt(B)}", 12, "#444")
        txt(px + 470, y, "F-M" if kind == "FM" else "M-M", 11, "#888")
    y += 44
    if sim == G:
        head = "Before you power the ESP32"
        notes = ["1. Meter on beep: + rail to − rail must stay silent, left and right.",
                 "2. Left + rail to right + rail must beep (bridge). Same for the − rails.",
                 "3. Phototransistor: SHORT leg (collector) in the signal row. Opposite of an LED.",
                 "4. Bend each IR LED and its phototransistor to face each other across the channel.",
                 "5. Button: either way round works; the two wires sit on opposite corners.",
                 "6. Only one 150 Ω on hand, so both IR LEDs use 220 Ω: 9 mA each, plenty at 3 cm.",
                 "7. Keep rows 7 to 40 of columns d to g clear so the card can pass."]
    else:
        head = "Before you switch the supply output on"
        notes = ["1. Supply OFF. Meter on ohms: row 16 (hole 16e) to the − rail reads about 9.8 kΩ.",
                 "   Open circuit there means the 10 kΩ is not seated: fix it before any voltage.",
                 "2. Hole 12e to hole 16e reads about 470 kΩ. Hole 12e to the − rail: about 480 kΩ.",
                 "3. Supply current limit at its lowest setting. Voltage knob at zero.",
                 "4. Clip supply + to the free end of wire 9, supply − to the free end of wire 10.",
                 "5. ESP32 on the power bank, not the laptop. Read the OLED.",
                 "6. Above 50 V: glasses on, one hand, nobody touches the board with the output on.",
                 "7. Output off and knob at zero before moving any wire."]
    txt(px, y, head, 18, "#a00", "start", True)
    for s_ in notes:
        y += 21
        txt(px, y, s_, 12.5, "#222")
    a("</svg>")
    return "\n".join(out)


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    ok = True
    for sims in ((G,), (D,), (G, D)):
        for orient in (0, 1):
            errors, spacing = verify(sims, orient)
            if errors:
                ok = False
                print(f"FAIL {sims} button orientation {orient}:")
                for e in errors:
                    print("   ", e)
    if not ok:
        sys.exit(1)
    print(f"netlist check passed (gate, divider, and both together); gate spacing {spacing:.2f} mm")
    for sim in (G, D):
        p = os.path.join(outdir, f"{sim}_breadboard.svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(build_svg(sim))
        n = sum(1 for w in WIRES if sim in w[4])
        print(f"wrote {p} ({n} wires)")


if __name__ == "__main__":
    main()
