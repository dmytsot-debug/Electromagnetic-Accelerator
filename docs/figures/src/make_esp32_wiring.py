"""ESP32 wiring for the single-stage coilgun: every wire on every ESP32 pin, and where it goes.

The wiring is held as data. Running this script checks it first (every connection the design needs is
there, nothing extra is joined, each ESP32 pin carries one wire, the pins match the firmware, no pin
is used against the ESP32's pin rules, no wires cross), then writes esp32-wiring.svg next to it and,
with --md, prints the pin table as Markdown. Render with
  node docs/figures/src/render.js 2 docs/figures/esp32-wiring.png esp32-wiring.svg 1480 1110

Board: Elegoo ESP32 dev board, common 30-pin layout (ESP32-WROOM-32), top view, USB at the bottom.
Pins are named by their printed label (D34 = GPIO34).
"""
import os
import sys

# ---------------------------------------------------------------- the ESP32 board (30-pin)
LEFT = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
RIGHT = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
GPIO = {n: int(n[1:]) for n in LEFT + RIGHT if n.startswith("D") and n[1:].isdigit()}
STRAPPING, FLASH, INPUT_ONLY, ADC1 = {0, 2, 5, 12, 15}, {6, 7, 8, 9, 10, 11}, {34, 35, 36, 39}, {32, 33, 34, 35, 36, 39}

# pins the firmware uses (coilgun_controller.ino, classic ESP32 block): GPIO -> (direction, job)
FIRMWARE = {26: ("out", "TRIG"), 27: ("in", "gate 1"), 25: ("in", "gate 2"), 34: ("in", "bank V"),
            32: ("in", "ARM"), 33: ("in", "FIRE"), 23: ("out", "FIRE light via Q1")}

BX0, BX1, BY0, BY1 = 1100, 1320, 150, 820
PXL, PXR = 1112, 1308
def pin_y(i):
    return 210 + 40 * i

PADS = {}
for i, n in enumerate(LEFT):
    PADS["ESP." + ("GND_L" if n == "GND" else n)] = (PXL, pin_y(i), n)
for i, n in enumerate(RIGHT):
    PADS["ESP." + ("GND_R" if n == "GND" else n)] = (PXR, pin_y(i), n)

# ---------------------------------------------------------------- the other boards: (x0, y0, x1, y1)
DV = (600, 290, 800, 372)      # divider perfboard (built)
FB = (600, 390, 800, 470)      # firing control box
J1B = (620, 502, 820, 558)     # gate driver PCB, J1 header
GP = (140, 470, 440, 810)      # optical-gate perfboard near the barrel
PADS.update({
    "DV.TAP": (800, 330, "TAP"),
    "DV.GND": (760, 290, "GND"),
    "FB.ARM": (800, 410, "ARM switch"),
    "FB.FIRE": (800, 450, "FIRE button"),
    "FB.GND": (600, 450, "GND"),
    "FB.LIGHT": (600, 410, "FIRE light (Q1 base)"),
    "J1.3": (820, 530, "3 TRIG"),
    "J1.1": (620, 517, "1  5V"),
    "J1.2": (620, 543, "2 GND"),
    "GP.G2": (440, 490, "gate 2 signal"),
    "GP.5V_J1": (440, 517, "5 V out"),
    "GP.GND_J1": (440, 543, "GND out"),
    "GP.G1": (440, 570, "gate 1 signal"),
    "GP.GND_IN": (440, 730, "GND in"),
    "GP.5V_IN": (440, 770, "5 V in"),
    "GP.3V3": (310, 810, "3V3 in"),
    "GP.GND_FB": (140, 600, "GND out"),
})
TIES = [("ESP.GND_L", "ESP.GND_R"),                                   # both GND pins are one net on the board
        ("GP.5V_IN", "GP.5V_J1"), ("GP.GND_IN", "GP.GND_J1"), ("GP.GND_IN", "GP.GND_FB")]   # joined on the gate perfboard

# id, from, via points, to, function, label, label segment
WIRES = [
    ("W1", "ESP.D34", [], "DV.TAP", "sig", "W1 · D34 ← divider TAP (bank voltage)", 0),
    ("W2", "ESP.GND_R", [(1370, 730), (1370, 140), (760, 140)], "DV.GND", "gnd", "W2 · GND → divider GND  (this ties the ESP32 to bank −)", 2),
    ("W3", "ESP.3V3", [(1350, 770), (1350, 950), (310, 950)], "GP.3V3", "v33", "W3 · 3V3 → gate perfboard (for the two 10 kΩ pull-ups)", 2),
    ("W4", "ESP.VIN", [], "GP.5V_IN", "v5", "W4 · VIN (5 V) → gate perfboard 5 V in", 0),
    ("W5", "ESP.GND_L", [], "GP.GND_IN", "gnd", "W5 · GND → gate perfboard GND in", 0),
    ("W6", "ESP.D26", [], "J1.3", "sig", "W6 · D26 → J1 TRIG", 0),
    ("W7", "ESP.D27", [], "GP.G1", "sig", "W7 · D27 ← gate 1 signal (cut-off)", 0),
    ("W8", "ESP.D25", [], "GP.G2", "sig", "W8 · D25 ← gate 2 signal (chronograph)", 0),
    ("W9", "ESP.D32", [], "FB.ARM", "sig", "W9 · D32 ← ARM key switch", 0),
    ("W10", "ESP.D33", [], "FB.FIRE", "sig", "W10 · D33 ← FIRE button", 0),
    ("W11", "GP.5V_J1", [], "J1.1", "v5", "W11 · 5 V", 0),
    ("W12", "GP.GND_J1", [], "J1.2", "gnd", "W12 · GND", 0),
    ("W13", "GP.GND_FB", [(110, 600), (110, 450)], "FB.GND", "gnd", "W13 · GND → firing box", 2),
    ("W14", "ESP.D23", [(1390, 210), (1390, 118), (560, 118), (560, 410)], "FB.LIGHT", "sig", "W14 · D23 → FIRE light (Q1)", 2),
]
# D23 sits inside W2's loop on the drawing, so W14 has to cross it once. Only this pair may cross.
ALLOWED_CROSSINGS = {frozenset(("W14", "W2"))}
USB = ((1210, 842), (1210, 868))

REQUIRED = [("ESP.D34", "DV.TAP"), ("ESP.GND_R", "DV.GND"), ("ESP.3V3", "GP.3V3"), ("ESP.VIN", "GP.5V_IN"),
            ("ESP.VIN", "J1.1"), ("ESP.GND_L", "GP.GND_IN"), ("ESP.GND_L", "J1.2"), ("ESP.GND_L", "FB.GND"),
            ("ESP.D26", "J1.3"), ("ESP.D27", "GP.G1"), ("ESP.D25", "GP.G2"), ("ESP.D32", "FB.ARM"), ("ESP.D33", "FB.FIRE"),
            ("ESP.D23", "FB.LIGHT")]


# ---------------------------------------------------------------- checks
def segments(w):
    pts = [PADS[w[1]][:2]] + list(w[2]) + [PADS[w[3]][:2]]
    return pts, list(zip(pts, pts[1:]))


def verify():
    errs = []
    parent = {p: p for p in PADS}
    def f(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for a, b in TIES + [(w[1], w[3]) for w in WIRES]:
        parent[f(a)] = f(b)
    for a, b in REQUIRED:
        if f(a) != f(b):
            errs.append(f"missing connection {a} – {b}")
    nets = ["ESP.VIN", "ESP.3V3", "ESP.GND_L", "ESP.D34", "ESP.D26", "ESP.D27", "ESP.D25", "ESP.D32", "ESP.D33", "ESP.D23"]
    for i, a in enumerate(nets):
        for b in nets[i + 1:]:
            if f(a) == f(b):
                errs.append(f"short: {a} and {b} are joined")
    count = {}
    for w in WIRES:
        for p in (w[1], w[3]):
            count[p] = count.get(p, 0) + 1
    for p, n in count.items():
        if p.startswith("ESP.") and n != 1:
            errs.append(f"{p} carries {n} wires; one socket holds one 18 AWG wire")
    # pins match the firmware, and the firmware's pins are legal
    wired = {GPIO[PADS[p][2]] for p in count if p.startswith("ESP.") and PADS[p][2] in GPIO}
    if wired != set(FIRMWARE):
        errs.append(f"wired GPIOs {sorted(wired)} differ from the firmware's {sorted(FIRMWARE)}")
    for g, (d, job) in FIRMWARE.items():
        if g in FLASH:
            errs.append(f"GPIO{g} ({job}) is a flash pin")
        if g in STRAPPING:
            errs.append(f"GPIO{g} ({job}) is a strapping pin")
        if d == "out" and g in INPUT_ONLY:
            errs.append(f"GPIO{g} ({job}) is input-only")
    if 34 not in ADC1:
        errs.append("bank voltage is not on ADC1")
    # drawing: straight segments only, no crossings
    segs = []
    for w in WIRES:
        _, ss = segments(w)
        for (x0, y0), (x1, y1) in ss:
            if x0 != x1 and y0 != y1:
                errs.append(f"{w[0]} has a diagonal segment")
            segs.append((w[0], (x0, y0), (x1, y1)))
    for i, (wa, a0, a1) in enumerate(segs):
        for wb, b0, b1 in segs[i + 1:]:
            if wa == wb or frozenset((wa, wb)) in ALLOWED_CROSSINGS:
                continue
            for (h0, h1, hw), (v0, v1, vw) in (((a0, a1, wa), (b0, b1, wb)), ((b0, b1, wb), (a0, a1, wa))):
                if h0[1] == h1[1] and v0[0] == v1[0]:
                    x, y = v0[0], h0[1]
                    if min(h0[0], h1[0]) < x < max(h0[0], h1[0]) and min(v0[1], v1[1]) < y < max(v0[1], v1[1]):
                        errs.append(f"{hw} crosses {vw} at ({x}, {y})")
    return errs


# ---------------------------------------------------------------- drawing
o = []
A = o.append
F = "font-family:'Liberation Sans','DejaVu Sans',Arial,sans-serif"
COL = {"sig": "#1f5fbf", "v5": "#d1312b", "v33": "#e08600", "gnd": "#222"}


def text(x, y, s, size=12, anchor="start", weight="normal", fill="#222", halo=False):
    hs = ";stroke:#fff;stroke-width:4px;paint-order:stroke;stroke-linejoin:round" if halo else ""
    A(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" style="{F}{hs}">{s}</text>')


def rect(x0, y0, x1, y1, fill="#fff", stroke="#333", sw=1.5, rx=5):
    A(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def poly(pts, color, w):
    d = " ".join(f"{x},{y}" for x, y in pts)
    A(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')


def draw():
    W, H = 1480, 1110
    A(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    A('<defs><pattern id="hz" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
      '<rect width="8" height="16" fill="#f5c400"/><rect x="8" width="8" height="16" fill="#222"/></pattern></defs>')
    rect(0, 0, W, H, "#fff", "none", 0, 0)
    text(40, 40, "ESP32 wiring · every wire on every pin", 26, weight="bold")
    text(40, 64, "Elegoo ESP32 dev board, 30-pin layout, top view, USB at the bottom. Pins as in coilgun_controller.ino. Go by the printed label on your board.", 14, fill="#444")
    rect(40, 78, 1440, 112, "url(#hz)", "#222", 1.2, 5)
    rect(48, 84, 1432, 106, "#fff8d6", "none", 0, 3)
    text(60, 100, "ESP32 GND = bank − (through W2 and the divider). Power it only from the 5 V battery bank: no laptop on USB while the divider is wired to the bank.", 13.5, weight="bold")

    # boards
    rect(*DV, fill="#fdecea", stroke="#d1312b", sw=2)
    text(610, 314, "Divider perfboard", 14, weight="bold")
    text(610, 332, "470 kΩ / 8.2 kΩ + 1 nF", 12, fill="#8e0f0f")
    text(610, 350, "bank + and bank − come in", 11.5, fill="#8e0f0f")
    text(610, 364, "from the bleeder (126 V)", 11.5, fill="#8e0f0f")
    rect(*FB, fill="#eef0f4", stroke="#555", sw=1.8)
    text(612, 434, "Firing control box", 13.5, weight="bold")
    rect(*J1B, fill="#2f6b3a", stroke="#1d4424", sw=1.5)
    text(720, 526, "Gate driver", 12, "middle", "bold", "#fff")
    text(720, 542, "PCB · J1", 12, "middle", "bold", "#fff")
    rect(*GP, fill="#e9f2e1", stroke="#4a6b2a", sw=2)
    text(152, 646, "Optical-gate perfboard", 15, weight="bold", fill="#2e4a14")
    text(152, 664, "(near the barrel)", 12, fill="#2e4a14")
    for k, s_ in enumerate(["IR LED + phototransistor × 2", "150 Ω × 2 (LEDs, from 5 V)", "10 kΩ × 2 (pull-ups to 3V3)"]):
        text(152, 690 + 17 * k, s_, 12, fill="#2e4a14")
    text(152, 760, "Also where 5 V and GND", 12, weight="bold", fill="#2e4a14")
    text(152, 776, "go on to J1 and the box", 12, weight="bold", fill="#2e4a14")
    rect(1140, 868, 1280, 930, "#4a4f57", "#222", 1.5)
    text(1210, 894, "5 V USB battery bank", 12.5, "middle", "bold", "#fff")
    text(1210, 912, "the only power source", 11, "middle", fill="#fff")
    poly(list(USB), "#777", 7)
    text(1218, 862, "USB cable", 11, fill="#444", halo=True)

    # ESP32
    rect(BX0, BY0, BX1, BY1, "#1d3c6e", "#0e1f3a", 2, 8)
    rect(1160, 160, 1260, 280, "#c9ccd1", "#888", 1.2, 3)
    text(1210, 216, "ESP32-", 13, "middle", "bold", "#333")
    text(1210, 232, "WROOM-32", 13, "middle", "bold", "#333")
    rect(1190, 820, 1230, 842, "#bbb", "#666", 1.2, 2)
    text(1210, 810, "USB", 11, "middle", fill="#cfd8e6")
    used = {}
    for w in WIRES:
        for p in (w[1], w[3]):
            if p.startswith("ESP."):
                used[p] = w[4]
    for key, (x, y, lab) in PADS.items():
        if not key.startswith("ESP."):
            continue
        u = used.get(key)
        A(f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="{"#e9c46a" if u else "#8a8f99"}" stroke="#111" stroke-width="1"/>')
        left = x < 1210
        tx, anc = (x + 13, "start") if left else (x - 13, "end")
        if u:
            text(tx, y + 5, lab, 14, anc, "bold", {"gnd": "#fff", "v5": "#ff8a80", "v33": "#ffc061", "sig": "#9fc5ff"}[u])
        else:
            text(tx, y + 4, lab, 11, anc, fill="#8fa0bd")

    # wires and labels
    for w in WIRES:
        pts, _ = segments(w)
        poly(pts, "#fff", 9)
        poly(pts, COL[w[4]], 3.2)
    for w in WIRES:
        _, ss = segments(w)
        (ax, ay), (bx, by) = ss[w[6]]
        mx = (ax + bx) / 2 if w[0] != "W7" else (J1B[2] + PXL) / 2      # W7 runs under J1: label it right of the box
        if w[0] == "W14":   # its top run sits just under the banner and W2's label: label it below, left of W2
            text(660, ay + 17, w[5], 12, "middle", fill=COL[w[4]], halo=True)
            continue
        text(mx, ay - 8, w[5], 12, "middle", fill=COL[w[4]], halo=True)
    # pads and their labels
    for key, (x, y, lab) in PADS.items():
        if key.startswith("ESP."):
            continue
        A(f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="#c9a227" stroke="#333" stroke-width="1"/>')
        blk = key.split(".")[0]
        if key == "DV.GND":
            text(x + 4, y + 18, lab, 11.5)
        elif key == "GP.3V3":
            text(x + 10, y - 8, lab, 11.5)
        elif key in ("FB.GND", "FB.LIGHT", "GP.GND_FB"):
            text(x + 10, y + 4.5, lab, 11.5)
        elif blk == "J1":
            text(x + (10 if x == J1B[0] else -10), y + 4, lab, 10.5, "start" if x == J1B[0] else "end", "bold", "#fff")
        else:
            text(x - 10, y + 4.5, lab, 11.5, "end")

    # legend
    lx, ly = 40, 990
    for k, (fn, lab) in enumerate([("sig", "signal (3.3 V logic)"), ("v5", "5 V"), ("v33", "3.3 V"), ("gnd", "GND = bank −")]):
        x = lx + 190 * k
        poly([(x, ly), (x + 30, ly)], COL[fn], 3.2)
        text(x + 38, ly + 4.5, lab, 12.5)
    text(lx, ly + 30, "Every wire is 18 AWG. On the ESP32 and J1 pins each wire is soldered to one female header socket and heat-shrunk; "
         "on the perfboards it is soldered to the pad.", 12.5, fill="#444")
    text(lx, ly + 50, "Each ESP32 pin carries exactly one wire. The extra 5 V and GND wires (W11, W12, W13) start on the optical-gate perfboard, "
         "where W4 and W5 arrive.", 12.5, fill="#444")
    text(lx, ly + 70, "Gate driver J1: pin 1 = 5 V, pin 2 = GND, pin 3 = TRIG (one 3-pin header; the drawing splits it to keep wires from crossing). "
         "R3 10 kΩ on the PCB holds TRIG low at boot.", 12.5, fill="#444")
    text(lx, ly + 90, "W14 crosses W2 on the drawing only. Not ESP32 wires, so not drawn: bleeder tabs → divider bank + / bank −, gate driver J2 → IGBTs, and the gate perfboard → each IR LED and phototransistor.", 12.5, fill="#444")
    A("</svg>")
    return W, H


def markdown():
    rows = [
        ("D34", "GPIO34", "in (ADC)", "W1 ← divider TAP", "0–2.16 V", "Bank voltage. Bank V = pin V × 58.3."),
        ("D32", "GPIO32", "in, pull-up", "W9 ← ARM key switch", "3.3 V / 0 V", "Switch closes to GND (W13)."),
        ("D33", "GPIO33", "in, pull-up", "W10 ← FIRE button", "3.3 V / 0 V", "Button closes to GND (W13)."),
        ("D23", "GPIO23", "out", "W14 → firing box, Q1 base resistor (1 kΩ)", "0 / 3.3 V", "FIRE button light: off, fast blink, slow blink, double blink, solid."),
        ("D25", "GPIO25", "in", "W8 ← gate perfboard, gate 2 signal", "0.2 V clear / 3.3 V blocked", "Chronograph."),
        ("D26", "GPIO26", "out", "W6 → gate driver J1 pin 3 (TRIG)", "0 / 3.3 V", "HIGH = IGBTs on."),
        ("D27", "GPIO27", "in, interrupt", "W7 ← gate perfboard, gate 1 signal", "0.2 V clear / 3.3 V blocked", "Rising edge = cut-off."),
        ("GND (by VIN)", "–", "ground", "W5 → gate perfboard GND in (then W12 → J1 pin 2, W13 → firing box)", "0 V = bank −", ""),
        ("VIN", "–", "5 V out", "W4 → gate perfboard 5 V in (then W11 → J1 pin 1)", "≈ 5 V", "From the battery bank via USB."),
        ("GND (by 3V3)", "–", "ground", "W2 → divider GND", "0 V = bank −", "Ties the ESP32 to bank −."),
        ("3V3", "–", "3.3 V out", "W3 → gate perfboard 3V3 in", "3.3 V", "Only for the two 10 kΩ pull-ups."),
        ("USB", "–", "power in", "5 V battery bank", "5 V", "No laptop while the divider is wired to the bank."),
    ]
    out = ["| Pin | GPIO | Direction | Wire and destination | Level | Notes |", "|---|---|---|---|---|---|"]
    return "\n".join(out + ["| " + " | ".join(r) + " |" for r in rows])


if __name__ == "__main__":
    errs = verify()
    if errs:
        print("WIRING CHECK FAILED:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print(f"wiring check passed: {len(WIRES)} wires, {len(REQUIRED)} required connections, pins match the firmware, no crossings except W14 over W2")
    W, H = draw()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esp32-wiring.svg")
    with open(path, "w") as fh:
        fh.write("\n".join(o))
    print(f"wrote {path} ({W} x {H})")
    if "--md" in sys.argv:
        print()
        print(markdown())
