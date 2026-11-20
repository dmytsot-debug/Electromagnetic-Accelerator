"""ESP32 wiring diagram for the single-stage coilgun: every wire the ESP32 dev board connects to.

The wiring is defined once (pads, wires, the parts inside the perfboard) and both the drawing and the
checks read it. Running this script first verifies the wiring against the connection list in the
design (every required connection present, nothing extra joined, pin rules for the ESP32), then
writes esp32-wiring.svg next to it and prints the pin table and wire list as Markdown. Render with
  node docs/figures/src/render.js 2 docs/figures/esp32-wiring.png esp32-wiring.svg 1760 1520

Board assumed: DOIT ESP32 DEVKIT V1, 30 pins (ESP32-WROOM-32), top view, USB at the bottom.
Pins are named by their silkscreen label (D34, VIN, 3V3 ...), which is also the GPIO number.
"""
import os
import sys

# ---------------------------------------------------------------- the ESP32 board (DOIT DEVKIT V1, 30-pin)
LEFT = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
RIGHT = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
GPIO = {"VP": 36, "VN": 39, "TX0": 1, "RX0": 3, "TX2": 17, "RX2": 16}
for n in LEFT + RIGHT:
    if n.startswith("D") and n[1:].isdigit():
        GPIO[n] = int(n[1:])
STRAPPING = {0, 2, 5, 12, 15}
FLASH = {6, 7, 8, 9, 10, 11}
INPUT_ONLY = {34, 35, 36, 39}
ADC1 = {32, 33, 34, 35, 36, 39}

BX0, BX1, BY0, BY1 = 1080, 1320, 180, 800       # board outline
PXL, PXR = 1092, 1308                            # header pin x
def pin_y(i):
    return 250 + 36 * i

# ---------------------------------------------------------------- pads: name -> (x, y, label)
PADS = {}
for i, n in enumerate(LEFT):
    PADS["ESP." + ("GND_L" if n == "GND" else n)] = (PXL, pin_y(i), n)
for i, n in enumerate(RIGHT):
    PADS["ESP." + ("GND_R" if n == "GND" else n)] = (PXR, pin_y(i), n)

DV = (470, 190, 800, 440)                        # divider perfboard (built)
GD = (470, 480, 800, 930)                        # gate driver PCB, ESP32 side of the slot (built; optical-gate resistors added)
PADS.update({
    "DV.BANK+": (470, 300, "bank + (DIV-J1 pin 1)"),
    "DV.BANK-": (470, 340, "bank − (DIV-J1 pin 2)"),
    "DV.TAP": (800, 358, "TAP (DIV-J2 pin 1)"),
    "DV.GND": (760, 190, "GND (DIV-J2 pin 2)"),
    "GD.G2SIG": (800, 502, "gate 2 SIG out (new)"),
    "J1.3": (800, 538, "J1 pin 3  TRIG"),
    "GD.G1SIG_E": (800, 574, "gate 1 SIG out (new)"),
    "J1.2": (800, 718, "J1 pin 2  GND"),
    "J1.1": (800, 754, "J1 pin 1  5 V"),
    "GD.3V3": (740, 930, "3V3 in (new)"),
})
for g, y0 in (("G1", 520), ("G2", 660)):
    for k, (s_, lab) in enumerate((("LEDA", "LED + (after 150 Ω)"), ("LEDK", "LED − (GND)"), ("PTC", "SIG (10 kΩ to 3V3)"), ("PTE", "PT E (GND)"))):
        PADS[f"GD.{g}{s_}"] = (470, y0 + 30 * k, f"{g[1]}: {lab}")
        PADS[f"{g}.{s_}"] = (280, y0 + 30 * k, {"LEDA": "LED anode (long leg)", "LEDK": "LED cathode", "PTC": "PT collector", "PTE": "PT emitter"}[s_])
PADS.update({
    "BL.+": (280, 300, "bleeder + tab"),
    "BL.-": (280, 340, "bleeder − tab"),
})

# ---------------------------------------------------------------- the parts inside blocks (not wires): nets they tie, resistors they put between nets
TIES = [   # pads joined by copper inside one block
    ("ESP.GND_L", "ESP.GND_R"),                                                  # both GND pins are one net on the ESP32 board
    ("DV.GND", "DV.BANK-"),                                                      # divider: J2 GND = J1 bank −
    ("J1.2", "GD.G1LEDK"), ("J1.2", "GD.G1PTE"), ("J1.2", "GD.G2LEDK"), ("J1.2", "GD.G2PTE"),   # gate driver ESP32-side GND
    ("GD.G1SIG_E", "GD.G1PTC"), ("GD.G2SIG", "GD.G2PTC"),
]
PARTS = [  # (ref, value, pad a, pad b, where)
    ("R1", 470e3, "DV.BANK+", "DV.TAP", "divider perfboard"),
    ("R2", 8.2e3, "DV.TAP", "DV.GND", "divider perfboard"),
    ("C1", 1e-9, "DV.TAP", "DV.GND", "divider perfboard"),
    ("RL1", 150, "J1.1", "GD.G1LEDA", "gate driver PCB, gate 1 LED"),
    ("RL2", 150, "J1.1", "GD.G2LEDA", "gate driver PCB, gate 2 LED"),
    ("RP1", 10e3, "GD.3V3", "GD.G1SIG_E", "gate driver PCB, gate 1 pull-up"),
    ("RP2", 10e3, "GD.3V3", "GD.G2SIG", "gate driver PCB, gate 2 pull-up"),
]

# ---------------------------------------------------------------- wires
# id, from pad, via points, to pad, function, marking, short label, label segment index, description
RIB, SMO = "ribbed (−)", "smooth"
REAL = {   # wire id -> (colour name, drawing colour): the team's wire colours for the ESP32 pins
    "W8": ("red", "#d32f2f"), "W7": ("orange", "#f57c00"), "W3": ("yellow", "#e0b800"),
    "W5": ("blue", "#1565c0"), "W2": ("purple", "#7b3fb0"), "W4": ("black", "#111111"),
    "W1": ("not chosen yet", "#9aa0a8"), "W6": ("not chosen yet", "#9aa0a8"),
}
WIRES = [
    ("W1", "ESP.D34", [], "DV.TAP", "sig", SMO, "W1 · D34 (GPIO34) ← TAP · colour not chosen", 0, "bank-voltage reading, 0–2.16 V"),
    ("W2", "ESP.GND_R", [(1360, 718), (1360, 168), (760, 168)], "DV.GND", "gnd", RIB, "W2 · GND (pin by 3V3) → divider GND = bank − · PURPLE", 2, "the ground tie to bank −"),
    ("W3", "ESP.3V3", [(1340, 754), (1340, 1000), (740, 1000)], "GD.3V3", "v33", SMO, "W3 · 3V3 → gate driver PCB 3V3 in (pull-ups only) · YELLOW", 2, "3.3 V for the two 10 kΩ pull-ups"),
    ("W4", "ESP.VIN", [], "J1.1", "v5", SMO, "W4 · VIN → J1 pin 1 (5 V) · BLACK", 0, "gate driver logic 5 V and both IR LEDs"),
    ("W5", "ESP.GND_L", [], "J1.2", "gnd", RIB, "W5 · GND (pin by VIN) → J1 pin 2 · BLUE", 0, "gate driver ESP32-side GND, LED and PT returns"),
    ("W6", "ESP.D26", [], "J1.3", "sig", SMO, "W6 · D26 → J1 TRIG · colour not chosen", 0, "HIGH = IGBTs on (confirm on the gate driver)"),
    ("W7", "ESP.D27", [], "GD.G1SIG_E", "sig", SMO, "W7 · D27 (GPIO27) ← gate 1 SIG · ORANGE", 0, "cut-off interrupt, rising edge"),
    ("W8", "ESP.D25", [], "GD.G2SIG", "sig", SMO, "W8 · D25 (GPIO25) ← gate 2 SIG · RED", 0, "chronograph input"),
]
wn = 9
for g in ("G1", "G2"):
    for s_, fn, mk, txt, d in (("LEDA", "v5", SMO, "LED +", "IR LED anode, ≈ 24 mA"), ("LEDK", "gnd", RIB, "LED −", "IR LED cathode to GND"),
                               ("PTC", "sig", SMO, "SIG", "phototransistor collector"), ("PTE", "gnd", RIB, "PT E", "phototransistor emitter to GND")):
        WIRES.append((f"W{wn}", f"GD.{g}{s_}", [], f"{g}.{s_}", fn, mk, f"W{wn} · {txt} · {mk.split(' ')[0]}", 0, f"gate {g[1]}: {d}"))
        wn += 1
WIRES += [
    ("W17", "BL.+", [], "DV.BANK+", "hv", SMO + " + red tape", "W17 · 126 V · smooth + red tape", 0, "bank + from the bleeder tab (HV)"),
    ("W18", "BL.-", [], "DV.BANK-", "gnd", RIB, "W18 · bank − · ribbed", 0, "bank − from the bleeder tab"),
]
WIRES = [(w[0], w[1], w[2], w[3], w[4], REAL[w[0]][0] if w[0] in REAL else w[5]) + tuple(w[6:]) for w in WIRES]
USB = ((1200, 822), (1200, 880))                 # battery bank's own USB cable into the board's micro-USB

# what the design says must be connected, as pad pairs on the same net,
# plus pairs joined through a part: (a, b, part ref)
REQUIRED_NET = [
    ("ESP.D34", "DV.TAP"), ("ESP.GND_R", "DV.GND"), ("DV.GND", "DV.BANK-"), ("DV.BANK-", "BL.-"),
    ("ESP.D26", "J1.3"), ("ESP.VIN", "J1.1"), ("ESP.GND_L", "J1.2"),
    ("ESP.D27", "G1.PTC"), ("ESP.D25", "G2.PTC"), ("ESP.3V3", "GD.3V3"),
    ("G1.LEDK", "BL.-"), ("G1.PTE", "BL.-"), ("G2.LEDK", "BL.-"), ("G2.PTE", "BL.-"),
    ("BL.+", "DV.BANK+"),
]
REQUIRED_PART = [
    ("BL.+", "ESP.D34", "R1"), ("ESP.D34", "ESP.GND_L", "R2"), ("ESP.D34", "ESP.GND_L", "C1"),
    ("ESP.VIN", "G1.LEDA", "RL1"), ("ESP.VIN", "G2.LEDA", "RL2"),
    ("ESP.3V3", "ESP.D27", "RP1"), ("ESP.3V3", "ESP.D25", "RP2"),
]
PIN_ROLE = {"D34": "in", "D26": "out", "D27": "in", "D25": "in"}   # GPIO directions in the design


# ---------------------------------------------------------------- checks
def nets():
    parent = {p: p for p in PADS}
    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in TIES:
        parent[f(a)] = f(b)
    for w in WIRES:
        parent[f(w[1])] = f(w[3])
    return f


def segments(w):
    pts = [PADS[w[1]][:2]] + list(w[2]) + [PADS[w[3]][:2]]
    return pts, list(zip(pts, pts[1:]))


def verify():
    errs = []
    f = nets()
    for a, b in REQUIRED_NET:
        if f(a) != f(b):
            errs.append(f"missing connection {a} – {b}")
    part = {p[0]: p for p in PARTS}
    for a, b, ref in REQUIRED_PART:
        _, _, pa, pb, _ = part[ref]
        if {f(pa), f(pb)} != {f(a), f(b)}:
            errs.append(f"{ref} does not sit between {a} and {b}")
    # nets that must never meet
    must_differ = [("ESP.3V3", "ESP.VIN"), ("ESP.3V3", "ESP.GND_L"), ("ESP.VIN", "ESP.GND_L"), ("DV.BANK+", "ESP.GND_L")]
    must_differ += [(a, b) for a in ("DV.BANK+", "ESP.VIN") for b in ("ESP.D34", "ESP.D25", "ESP.D26", "ESP.D27", "ESP.3V3")]
    sig = ["ESP.D34", "ESP.D25", "ESP.D26", "ESP.D27"]
    must_differ += [(a, b) for i, a in enumerate(sig) for b in sig[i + 1:]]
    for a, b in must_differ:
        if f(a) == f(b):
            errs.append(f"short: {a} and {b} are on one net")
    # the bank + net holds only the bleeder tab and the divider input
    hv = {p for p in PADS if f(p) == f("DV.BANK+")}
    if hv != {"DV.BANK+", "BL.+"}:
        errs.append(f"bank + net reaches {sorted(hv)}")
    # pull-ups go to 3V3, never 5 V; LEDs are fed from 5 V
    for ref in ("RP1", "RP2"):
        if f(part[ref][2]) != f("ESP.3V3"):
            errs.append(f"{ref} pull-up is not on 3V3")
    # each ESP32 pin takes one socket, i.e. one wire
    count = {}
    for w in WIRES:
        for p in (w[1], w[3]):
            count[p] = count.get(p, 0) + 1
    for p, n in count.items():
        if p.startswith("ESP.") and n > 1:
            errs.append(f"{p} carries {n} wires; one socket holds one 18 AWG wire")
        if p.startswith(("DV.", "GD.", "G1.", "G2.", "BL.", "J1.")) and n > 1:
            errs.append(f"{p} carries {n} wires")
    # the team's colours: one colour per wire, black and red never on GND, every ESP32 wire has an entry
    seen = {}
    for w in WIRES:
        if w[0] in REAL and REAL[w[0]][0] != "not chosen yet":
            if REAL[w[0]][0] in seen:
                errs.append(f"colour {REAL[w[0]][0]} used on {seen[REAL[w[0]][0]]} and {w[0]}")
            seen[REAL[w[0]][0]] = w[0]
    for w in WIRES:
        if (w[1].startswith("ESP.") or w[3].startswith("ESP.")) and w[0] not in REAL:
            errs.append(f"{w[0]} reaches the ESP32 but has no colour entry")
    # GPIO rules
    for name, role in PIN_ROLE.items():
        g = GPIO[name]
        if g in STRAPPING or g in FLASH:
            errs.append(f"{name} is a strapping or flash pin")
        if role == "out" and g in INPUT_ONLY:
            errs.append(f"{name} is input-only but used as an output")
    if GPIO["D34"] not in ADC1:
        errs.append("bank voltage is not on ADC1 (ADC2 stops working while Wi-Fi runs)")
    # every used ESP32 pin is wired
    for name in list(PIN_ROLE) + ["GND_L", "GND_R", "VIN", "3V3"]:
        if count.get("ESP." + name, 0) != 1:
            errs.append(f"ESP.{name} is not wired once")
    # drawing: orthogonal segments; crossings between different wires (expected: none)
    crossings = []
    segs = []
    for w in WIRES:
        pts, ss = segments(w)
        for (x0, y0), (x1, y1) in ss:
            if x0 != x1 and y0 != y1:
                errs.append(f"{w[0]} has a diagonal segment")
            segs.append((w[0], (x0, y0), (x1, y1)))
    for i, (wa, a0, a1) in enumerate(segs):
        for wb, b0, b1 in segs[i + 1:]:
            if wa == wb:
                continue
            for (h0, h1, hw), (v0, v1, vw) in (((a0, a1, wa), (b0, b1, wb)), ((b0, b1, wb), (a0, a1, wa))):
                if h0[1] == h1[1] and v0[0] == v1[0]:
                    x, y = v0[0], h0[1]
                    if min(h0[0], h1[0]) < x < max(h0[0], h1[0]) and min(v0[1], v1[1]) < y < max(v0[1], v1[1]):
                        crossings.append((hw, vw, x, y))
            # overlapping collinear runs
            if a0[1] == a1[1] == b0[1] == b1[1] and max(min(a0[0], a1[0]), min(b0[0], b1[0])) < min(max(a0[0], a1[0]), max(b0[0], b1[0])):
                errs.append(f"{wa} and {wb} overlap horizontally")
            if a0[0] == a1[0] == b0[0] == b1[0] and max(min(a0[1], a1[1]), min(b0[1], b1[1])) < min(max(a0[1], a1[1]), max(b0[1], b1[1])):
                errs.append(f"{wa} and {wb} overlap vertically")
    if crossings:
        errs.append(f"unexpected crossings {crossings}")
    # the numbers in the design
    vtap = 126 * 8.2e3 / (470e3 + 8.2e3)
    if abs(vtap - 2.16) > 0.005 or abs((470e3 + 8.2e3) / 8.2e3 - 58.3) > 0.05:
        errs.append(f"divider: 126 V reads {vtap:.3f} V")
    iled = (5.0 - 1.35) / 150
    if not 0.020 < iled < 0.028:
        errs.append(f"LED current {iled * 1e3:.1f} mA")
    return errs, crossings, vtap, iled


# ---------------------------------------------------------------- drawing
def wcol(w):
    return REAL[w[0]][1] if w[0] in REAL else COL[w[4]]


o = []
A = o.append
F = "font-family:'Liberation Sans','DejaVu Sans',Arial,sans-serif"
COL = {"sig": "#1f5fbf", "v5": "#d1312b", "v33": "#e08600", "gnd": "#222", "hv": "#8e0f0f"}
WID = {"sig": 3, "v5": 3, "v33": 3, "gnd": 3, "hv": 4.5}


def text(x, y, s, size=12, anchor="start", weight="normal", fill="#222", halo=False, extra=""):
    hs = ";stroke:#fff;stroke-width:4px;paint-order:stroke;stroke-linejoin:round" if halo else ""
    A(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" style="{F}{hs}" {extra}>{s}</text>')


def rect(x0, y0, x1, y1, fill="#fff", stroke="#333", sw=1.5, rx=4, extra=""):
    A(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')


def poly(pts, color, w, extra=""):
    d = " ".join(f"{x},{y}" for x, y in pts)
    A(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {extra}/>')


def dot(x, y, r=4.5, fill="#222"):
    A(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="#fff" stroke-width="1.2"/>')


def pad(x, y, fill="#c9a227"):
    A(f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="{fill}" stroke="#333" stroke-width="1"/>')


def tag(x, y, s, color):
    w = 8 + 7.2 * len(s)
    rect(x - w / 2, y - 9, x + w / 2, y + 9, fill="#fff", stroke=color, sw=1.8, rx=9)
    text(x, y + 4.5, s, 12, "middle", "bold", color)


def zig_v(x, y0, y1, color="#222", n=6, amp=6):
    """vertical resistor zigzag between y0 and y1 with straight leads"""
    L = y1 - y0
    a, b = y0 + L * 0.2, y1 - L * 0.2
    pts = [(x, y0), (x, a)]
    for k in range(n):
        pts.append((x + (amp if k % 2 == 0 else -amp), a + (b - a) * (k + 0.5) / n))
    pts += [(x, b), (x, y1)]
    poly(pts, color, 2)


def cap_v(x, y0, y1, color="#222"):
    m = (y0 + y1) / 2
    poly([(x, y0), (x, m - 4)], color, 2); poly([(x, m + 4), (x, y1)], color, 2)
    poly([(x - 10, m - 4), (x + 10, m - 4)], color, 2.5); poly([(x - 10, m + 4), (x + 10, m + 4)], color, 2.5)


def led_down(x, y0, y1, color="#222"):
    m = (y0 + y1) / 2
    poly([(x, y0), (x, m - 8)], color, 2); poly([(x, m + 8), (x, y1)], color, 2)
    A(f'<polygon points="{x - 9},{m - 8} {x + 9},{m - 8} {x},{m + 8}" fill="#fff" stroke="{color}" stroke-width="2"/>')
    poly([(x - 9, m + 8), (x + 9, m + 8)], color, 2)
    for dy in (-4, 4):
        poly([(x + 12, m + dy - 3), (x + 24, m + dy - 9)], "#c62828", 1.6)
        A(f'<polygon points="{x + 24},{m + dy - 9} {x + 18},{m + dy - 9} {x + 22},{m + dy - 4}" fill="#c62828"/>')


def photo_t(x, y0, y1, color="#222"):
    """phototransistor, collector at y0, emitter at y1, body centred on x"""
    m = (y0 + y1) / 2
    A(f'<circle cx="{x}" cy="{m}" r="16" fill="#fff" stroke="{color}" stroke-width="1.8"/>')
    poly([(x - 6, m - 10), (x - 6, m + 10)], color, 2.5)
    poly([(x - 6, m - 4), (x + 4, m - 12), (x + 4, y0 + 0.01), (x + 4, y0)], color, 2)
    poly([(x - 6, m + 4), (x + 4, m + 12), (x + 4, y1)], color, 2)
    A(f'<polygon points="{x + 4},{m + 12} {x - 3},{m + 10} {x + 1},{m + 6}" fill="{color}"/>')
    for dy in (-6, 2):
        poly([(x - 30, m + dy - 8), (x - 17, m + dy)], "#c62828", 1.6)
        A(f'<polygon points="{x - 17},{m + dy} {x - 23},{m + dy - 1} {x - 20},{m + dy - 5}" fill="#c62828"/>')


def ground(x, y, color="#222"):
    poly([(x, y), (x, y + 8)], color, 2)
    for k, w in enumerate((12, 8, 4)):
        poly([(x - w, y + 8 + 4 * k), (x + w, y + 8 + 4 * k)], color, 2)


def draw(crossings):
    W, H = 1760, 1520
    A(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    A('<defs><pattern id="hz" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
      '<rect width="8" height="16" fill="#f5c400"/><rect x="8" width="8" height="16" fill="#222"/></pattern>'
      '<pattern id="hv" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
      '<rect width="10" height="10" fill="#fdecea"/><rect width="3" height="10" fill="#f6c9c4"/></pattern></defs>')
    rect(0, 0, W, H, fill="#fff", stroke="none", rx=0)
    text(40, 42, "ESP32 wiring · single-stage coilgun (as designed, 2026-11-20)", 26, weight="bold")
    text(40, 68, "Board: Elegoo ESP32 dev board (pins printed D34, D27 ...), drawn as the common 30-pin layout, top view, USB at the bottom. Go by the printed label if the positions differ.", 14, fill="#444")
    # ground banner
    rect(40, 84, 1720, 140, fill="url(#hz)", stroke="#222", sw=1.5, rx=6)
    rect(52, 92, 1708, 132, fill="#fff8d6", stroke="none", rx=4)
    text(66, 110, "ESP32 GND = BANK − (the 126 V bank's negative). Every GND on this sheet (⏚: blue W5, purple W2, ribbed returns) is the bank's negative through W2 → divider → W18.", 15, weight="bold")
    text(66, 127, "Power the ESP32 only from the 5 V USB battery bank. Never plug in a laptop while the bank is connected. Inputs are 3.3 V max: nothing from 5 V or the bank may reach a GPIO.", 14)

    # ---- blocks
    # bleeder tabs
    rect(60, 250, 280, 390, fill="url(#hv)", stroke="#8e0f0f", sw=2)
    text(170, 274, "Bleeder resistor tabs", 15, "middle", "bold")
    text(170, 366, "1 kΩ 25 W across the bank", 12, "middle", fill="#555")
    text(170, 381, "126 V · charge only with bleeder fitted", 11, "middle", fill="#8e0f0f")
    # gate housings
    for g, y0, title, sub in (("G1", 490, "Optical gate 1 · cut-off", "6.5 mm past the coil exit"), ("G2", 630, "Optical gate 2 · chronograph", "≈ 220 mm past gate 1")):
        rect(60, y0, 280, y0 + 130, fill="#f2f2f2", stroke="#333", sw=1.5)
        text(68, y0 + 18, title, 13, weight="bold")
        text(68, y0 + 124, sub, 11, fill="#555")
    # divider perfboard
    x0, y0, x1, y1 = DV
    rect(x0, y0, x1, y1, fill="url(#hv)", stroke="#d1312b", sw=2)
    text((x0 + x1) / 2, y0 + 30, "Divider perfboard (built)", 16, "middle", "bold")
    text((x0 + x1) / 2, y0 + 50, "126 V · R1 470 kΩ, R2 8.2 kΩ, C1 1 nF", 12.5, "middle", fill="#8e0f0f")
    text((x0 + x1) / 2, y0 + 66, "(docs/divider-perfboard.md)", 11.5, "middle", fill="#555")
    text((x0 + x1) / 2, y1 - 14, "nothing but the divider on this board", 11.5, "middle", fill="#8e0f0f")
    # gate driver PCB, ESP32 side
    x0, y0, x1, y1 = GD
    rect(x0, y0, x1, y1, fill="#e3efe5", stroke="#2f6b3a", sw=2)
    text(x0 + 225, 606, "Gate driver PCB (built)", 14, "middle", "bold", "#1d4424")
    text(x0 + 225, 621, "ESP32 side of the slot", 12, "middle", "bold", "#1d4424")
    text(x0 + 225, 643, "added: RL1, RL2 150 Ω", 12, "middle", fill="#1d4424")
    text(x0 + 225, 658, "(5 V → LED +)", 11.5, "middle", fill="#1d4424")
    text(x0 + 225, 677, "RP1, RP2 10 kΩ", 12, "middle", fill="#1d4424")
    text(x0 + 225, 692, "(3V3 → SIG)", 11.5, "middle", fill="#1d4424")
    text(x0 + 165, y1 - 44, "J2 → IGBT gates: isolated side, not ESP32 wiring", 11, "middle", fill="#555")
    # battery bank + USB
    rect(1110, 880, 1290, 960, fill="#4a4f57", stroke="#222", sw=1.5)
    text(1200, 910, "5 V USB battery bank", 14, "middle", "bold", "#fff")
    text(1200, 928, "the only power source", 11.5, "middle", fill="#fff")
    text(1200, 944, "for the ESP32 side", 11.5, "middle", fill="#fff")
    poly(list(USB), "#777", 7)
    text(1210, 862, "USB cable (bank's own)", 11.5, fill="#444", halo=True)

    # ESP32 board
    rect(BX0, BY0, BX1, BY1, fill="#1d3c6e", stroke="#0e1f3a", sw=2, rx=8)
    rect(1150, 192, 1250, 330, fill="#c9ccd1", stroke="#888", sw=1.2, rx=3)
    text(1200, 260, "ESP32-", 13, "middle", "bold", "#333")
    text(1200, 276, "WROOM-32", 13, "middle", "bold", "#333")
    rect(1180, 800, 1220, 822, fill="#bbb", stroke="#666", sw=1.2, rx=2)
    text(1200, 790, "micro-USB", 10.5, "middle", fill="#cfd8e6")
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
        left = x < 1200
        tx = x + 13 if left else x - 13
        anc = "start" if left else "end"
        if u:
            c = {"gnd": "#fff", "v5": "#ff8a80", "v33": "#ffc061", "sig": "#9fc5ff"}[u]
            text(tx, y + 4.5, lab, 13.5, anc, "bold", c)
        else:
            text(tx, y + 4, lab, 11, anc, fill="#8fa0bd")
    # voltage notes beside the used power pins (inside the board, next to the label)
    text(PXL + 46, pin_y(14) + 4.5, "5 V out", 11, fill="#ff8a80")
    text(PXR - 46, pin_y(14) + 4.5, "3.3 V out", 11, "end", fill="#ffc061")
    text(PXL + 46, pin_y(13) + 4.5, "⏚ bank −", 11, fill="#fff")
    text(PXR - 46, pin_y(13) + 4.5, "⏚ bank −", 11, "end", fill="#fff")
    for n in ("D34", "D25", "D27"):
        text(PXL + 46, pin_y(LEFT.index(n)) + 4.5, "in · 3.3 V max", 11, fill="#9fc5ff")
    text(PXL + 46, pin_y(LEFT.index("D26")) + 4.5, "out · 3.3 V", 11, fill="#9fc5ff")

    # ---- wires: halo first then colour, in list order (W8 is drawn after W9, so W9 shows the gap)
    order = [w for w in WIRES if w[0] != "W8"] + [w for w in WIRES if w[0] == "W8"]
    for w in order:
        pts, _ = segments(w)
        poly(pts, "#fff", WID[w[4]] + 7)
        poly(pts, wcol(w), WID[w[4]])
    for w in WIRES:            # labels, after all lines
        pts, ss = segments(w)
        (ax, ay), (bx, by) = ss[w[7]]
        c = wcol(w)
        if ay == by:
            text((ax + bx) / 2, ay - 8, w[6], 12, "middle", "bold" if w[4] == "hv" else "normal", c, halo=True)
        else:
            text(ax + 8, (ay + by) / 2, w[6], 12, "start", fill=c, halo=True)
    # crossing note
    for hw, vw, x, y in crossings:
        text(x - 8, y + 22, "crossing, not joined", 10.5, "end", fill="#555", halo=True)
    # pads (drawn over wire ends) and their labels
    for key, (x, y, lab) in PADS.items():
        if key.startswith("ESP."):
            continue
        pad(x, y)
        if key.startswith(("DV.", "GD.", "J1.")):
            if key == "DV.GND":
                text(x - 10, y - 8, lab, 11.5, "end")
            elif key == "GD.3V3":
                text(x - 10, y - 8, lab, 11.5, "end", fill="#b36b00")
            elif x == 470:
                text(x + 10, y + 4.5, lab, 11.5)
            else:
                text(x - 10, y + 4.5, lab, 11.5 if not key.startswith("J1.") else 12, "end", "bold" if key.startswith("J1.") else "normal")
        elif key.startswith(("G1.", "G2.", "BL.")):
            text(x - 10, y + 4.5, lab, 11.5, "end")
    # recommended pull-down (not in the design yet)
    A('<rect x="560" y="770" width="230" height="58" rx="6" fill="#fff3f2" stroke="#d1312b" stroke-width="1.6" stroke-dasharray="5 3"/>')
    text(570, 789, "⚠ 10 kΩ TRIG → GND (J1 pin 3 → 2)", 12, weight="bold", fill="#b71c1c")
    text(570, 805, "add it if the board has none: keeps", 11.5, fill="#b71c1c")
    text(570, 820, "the IGBTs off while the ESP32 boots", 11.5, fill="#b71c1c")
    text(568, 852, "pull-ups go to 3V3 (W3), never to J1's 5 V", 11.5, weight="bold", fill="#b36b00")

    # ---- inset schematic: what sits inside the perfboard and the housings
    ix = 1410
    rect(ix, 180, 1730, 1050, fill="#fafafa", stroke="#999", sw=1.2, rx=6)
    text(ix + 14, 204, "What the resistors do (schematic)", 15, weight="bold")
    text(ix + 14, 222, "for reference: the wires on the left are what you build", 11.5, fill="#555")
    # divider
    text(ix + 14, 252, "Divider · 126 V zone", 13, weight="bold", fill="#8e0f0f")
    X = ix + 70
    text(X, 276, "bank + (W17)", 12, "middle", fill="#8e0f0f")
    zig_v(X, 284, 370, "#8e0f0f")
    text(X + 14, 332, "R1 470 kΩ, ≥ 250 V", 11.5)
    dot(X, 382, 3.5)
    poly([(X, 370), (X, 394)], "#1f5fbf", 2)
    poly([(X, 382), (ix + 230, 382)], "#1f5fbf", 2)
    text(ix + 236, 378, "TAP → W1", 11.5, fill="#1f5fbf")
    text(ix + 236, 392, "→ GPIO34", 11.5, fill="#1f5fbf")
    zig_v(X, 394, 470)
    text(X - 14, 436, "R2 8.2 kΩ", 11.5, "end")
    poly([(X, 382), (X + 90, 382)], "#1f5fbf", 2)
    cap_v(X + 90, 382, 470)
    text(X + 104, 430, "C1 1 nF", 11.5)
    poly([(X, 470), (X + 90, 470)], "#222", 2)
    ground(X + 45, 470)
    text(X + 130, 488, "GND = bank − (W18)", 11.5)
    text(X + 130, 502, "= ESP32 GND (W2)", 11.5)
    text(ix + 14, 528, "126 V → 2.16 V at GPIO34 · bank V = pin V × 58.3", 11.5, fill="#444")
    # optical gate (one of two)
    text(ix + 14, 566, "Each optical gate (×2) · resistors on gate driver PCB", 12.5, weight="bold", fill="#2e4a14")
    LX, PX = ix + 80, ix + 230
    text(LX, 592, "5 V (J1 pin 1)", 12, "middle", fill="#d1312b")
    text(PX, 592, "3V3 (W3)", 12, "middle", fill="#b36b00")
    zig_v(LX, 600, 680, "#d1312b")
    text(LX + 14, 646, "RL1 / RL2", 11.5)
    text(LX + 14, 660, "150 Ω", 11.5)
    zig_v(PX, 600, 680, "#e08600")
    text(PX + 14, 646, "RP1 / RP2", 11.5)
    text(PX + 14, 660, "10 kΩ", 11.5)
    dot(PX, 700, 3.5)
    poly([(PX, 680), (PX, 726)], "#1f5fbf", 2)
    poly([(PX, 700), (ix + 300, 700)], "#1f5fbf", 2)
    text(ix + 304, 696, "SIG", 11.5, "end", fill="#1f5fbf", halo=True)
    text(PX - 8, 718, "W7 → GPIO27 (gate 1)", 11, "end", fill="#1f5fbf")
    text(PX - 8, 732, "W8 → GPIO25 (gate 2)", 11, "end", fill="#1f5fbf")
    poly([(LX, 680), (LX, 750)], "#d1312b", 2)
    A(f'<rect x="{ix + 24}" y="750" width="{290 - 24}" height="130" rx="6" fill="none" stroke="#555" stroke-width="1.4" stroke-dasharray="6 4"/>')
    text((LX + PX) / 2 - 4, 874, "in the gate housing", 11, "middle", fill="#555")
    led_down(LX, 750, 840)
    text(LX - 14, 800, "IR LED", 11.5, "end")
    poly([(PX, 726), (PX, 760)], "#1f5fbf", 2)
    photo_t(PX - 4, 760, 840)
    A(f'<line x1="{LX + 30}" y1="{790}" x2="{PX - 40}" y2="{790}" stroke="#e53935" stroke-width="2" stroke-dasharray="6 4"/>')
    text((LX + PX) / 2 + 4, 784, "beam", 11, "middle", fill="#e53935")
    text(PX + 18, 808, "photo-", 11.5)
    text(PX + 18, 822, "transistor", 11.5)
    poly([(LX, 840), (LX, 900), (PX, 900), (PX, 840)], "#222", 2)
    ground((LX + PX) / 2, 900)
    text(ix + 14, 948, "beam clear: SIG ≈ 0.2 V · beam blocked: 3.3 V", 11.5, fill="#444")
    text(ix + 14, 964, "gate 1 rising edge = turn the IGBTs off (≈ 5.52 ms)", 11.5, fill="#444")
    text(ix + 14, 980, "LED current (5 − 1.35 V) / 150 Ω ≈ 24 mA", 11.5, fill="#444")
    text(ix + 14, 1004, "Phototransistor legs: short leg = collector", 11.5, fill="#444")
    text(ix + 14, 1020, "(as on the bench sim); check your datasheet.", 11.5, fill="#444")
    text(ix + 14, 1036, "LED: long leg = anode.", 11.5, fill="#444")

    # ---- legend
    lx, ly = 40, 960
    text(lx, ly, "W1–W8 (ESP32 pins) are drawn in their real colour. Note: BLACK = 5 V here.", 13, weight="bold", fill="#b71c1c")
    text(lx, ly + 17, "Other wires: colour shows the job (key below); gold lamp wire, ribbed = GND.", 13)
    text(lx, ly + 34, "Tag both ends of every wire with its W number.", 13, weight="bold")
    items = [("sig", "signal (3.3 V)"), ("v5", "5 V (VIN)"), ("v33", "3.3 V (3V3)"), ("gnd", "GND = bank −"), ("hv", "126 V bank +")]
    for k, (fn, lab) in enumerate(items):
        x = lx + 128 * k
        poly([(x, ly + 56), (x + 26, ly + 56)], COL[fn], WID[fn])
        text(x + 31, ly + 60, lab, 11.5)
    text(lx, ly + 84, "Sockets on the ESP32 and J1 pins, screw terminals on the divider,", 12, fill="#444")
    text(lx, ly + 100, "solder at the perfboard pads and in the housings.", 12, fill="#444")

    # ---- wire list
    ty = 1100
    text(40, ty, "Wire list", 17, weight="bold")
    cols = [(40, "Wire"), (100, "From"), (430, "To"), (800, "Conductor"), (960, "What it carries")]
    for x, h in cols:
        text(x, ty + 24, h, 12.5, weight="bold")
    poly([(40, ty + 30), (1720, ty + 30)], "#999", 1)
    for k, w in enumerate(WIRES):
        y = ty + 48 + 20 * k
        if k % 2 == 0:
            rect(36, y - 14, 1724, y + 6, fill="#f4f6f8", stroke="none", rx=0)
        A(f'<rect x="40" y="{y - 10}" width="10" height="10" fill="{wcol(w)}"/>')
        text(56, y, w[0], 12, weight="bold")
        text(100, y, end_name(w[1]), 12)
        text(430, y, end_name(w[3]), 12)
        text(800, y, w[5], 12)
        text(960, y, w[8], 12)
    y = ty + 48 + 20 * len(WIRES)
    text(56, y, "USB", 12, weight="bold")
    text(100, y, "battery bank USB port", 12)
    text(430, y, "ESP32 micro-USB", 12)
    text(800, y, "the bank's own cable", 12)
    text(960, y, "5 V power for everything on this sheet", 12)
    A("</svg>")
    return W, H


NAMES = {"J1.1": "gate driver J1 pin 1 (5 V)", "J1.2": "gate driver J1 pin 2 (GND)", "J1.3": "gate driver J1 pin 3 (TRIG)",
         "BL.+": "bleeder + tab", "BL.-": "bleeder − tab"}


def end_name(p):
    if p in NAMES:
        return NAMES[p]
    blk, k = p.split(".")
    if blk == "ESP":
        lab = PADS[p][2]
        side = {"GND_L": " (left row, by VIN)", "GND_R": " (right row, by 3V3)"}.get(k, "")
        return f"ESP32 {lab}{side}" + (f" · GPIO{GPIO[lab]}" if lab in GPIO else "")
    if blk == "DV":
        return "divider " + PADS[p][2]
    if blk == "GD":
        return "gate driver PCB " + PADS[p][2]
    if blk in ("G1", "G2"):
        return f"gate {blk[1]} housing: {PADS[p][2]}"
    return p


def markdown():
    rows = [
        ("D34", "GPIO34", "in (ADC1)", "W1 ← divider TAP (DIV-J2 pin 1)", "0–2.16 V (126 V bank)", "Input-only pin, ADC1: works with Wi-Fi on. Bank V = pin V × 58.3."),
        ("D27", "GPIO27", "in (interrupt)", "W7 ← gate 1 SIG on the gate driver PCB (10 kΩ pull-up to 3V3)", "0.2 V clear / 3.3 V blocked", "Rising edge = beam broken = turn the IGBTs off."),
        ("D25", "GPIO25", "in", "W8 ← gate 2 SIG on the gate driver PCB (10 kΩ pull-up to 3V3)", "0.2 V clear / 3.3 V blocked", "Chronograph. Clashes with the bench sim's arm button (see flags)."),
        ("D26", "GPIO26", "out", "W6 → gate driver J1 pin 3 TRIG", "0 / 3.3 V", "HIGH = IGBTs on (confirm). Floats during boot: needs a 10 kΩ pull-down."),
        ("VIN", "–", "power out", "W4 → gate driver J1 pin 1 (5 V)", "≈ 4.7–5 V from USB", "Feeds the gate driver logic and, on the PCB, both 150 Ω LED resistors."),
        ("3V3", "–", "power out", "W3 → gate driver PCB 3V3 in (new pad)", "3.3 V", "Only for the two 10 kΩ pull-ups. Never join it to J1's 5 V."),
        ("GND (by VIN)", "–", "ground", "W5 → gate driver J1 pin 2", "0 V = bank −", "Also carries the IR LED and phototransistor returns (≈ 50 mA)."),
        ("GND (by 3V3)", "–", "ground", "W2 → divider GND (DIV-J2 pin 2) → W18 → bank −", "0 V = bank −", "This wire ties the ESP32 to the bank's negative."),
        ("micro-USB", "–", "power in", "battery bank's USB cable", "5 V", "Battery bank only; no laptop while the bank is connected."),
    ]
    out = ["| Pin (silkscreen) | GPIO | Direction | Connects to | Voltage level | Notes |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    out += ["", "| Wire | From | To | Conductor | Carries |", "|---|---|---|---|---|"]
    out += [f"| {w[0]} | {end_name(w[1])} | {end_name(w[3])} | {w[5]} | {w[8]} |" for w in WIRES]
    out += ["| USB | battery bank USB port | ESP32 micro-USB | the bank's own cable | 5 V power |"]
    return "\n".join(out)


if __name__ == "__main__":
    errs, crossings, vtap, iled = verify()
    if errs:
        print("WIRING CHECK FAILED:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print(f"wiring check passed: {len(WIRES)} wires, {len(REQUIRED_NET)} required connections, {len(REQUIRED_PART)} part placements")
    print(f"  crossings in the drawing: {[(c[0], c[1]) for c in crossings]} (drawn with a gap, not joined)")
    print(f"  126 V reads {vtap:.3f} V at GPIO34; LED current {iled * 1e3:.1f} mA")
    W, H = draw(crossings)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esp32-wiring.svg")
    with open(path, "w") as fh:
        fh.write("\n".join(o))
    print(f"wrote {path} ({W} x {H})")
    if "--md" in sys.argv:
        print()
        print(markdown())
