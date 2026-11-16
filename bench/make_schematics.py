#!/usr/bin/env python3
"""Schematics for the two bench simulations. Usage: python3 make_schematics.py <outdir>"""
import os
import sys

FONT = 'font-family="Helvetica, Arial, sans-serif"'


class S:
    def __init__(self, w, h, title, sub):
        self.o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" {FONT}>',
                  f'<rect width="{w}" height="{h}" fill="#fff"/>']
        self.t(w / 2, 42, title, 25, "#111", "middle", True)
        self.t(w / 2, 68, sub, 14, "#555", "middle")

    def t(self, x, y, s, size=13, fill="#222", anchor="start", bold=False):
        b = ' font-weight="bold"' if bold else ""
        self.o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{b}>{s}</text>')

    def line(self, *pts, c="#222", w=2, dash=None):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"{ds}/>')

    def dot(self, x, y):
        self.o.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#222"/>')

    def res(self, x, y0, y1, label, side=1):
        m = (y0 + y1) / 2
        self.line((x, y0), (x, m - 26))
        self.line((x, m + 26), (x, y1))
        self.o.append(f'<rect x="{x-9}" y="{m-26}" width="18" height="52" fill="#fff" stroke="#222" stroke-width="2"/>')
        self.t(x + side * 16, m + 5, label, 13, "#111", "start" if side > 0 else "end", True)

    def cap(self, x, y0, y1, label):
        m = (y0 + y1) / 2
        self.line((x, y0), (x, m - 5))
        self.line((x, m + 5), (x, y1))
        self.line((x - 14, m - 5), (x + 14, m - 5), w=2.5)
        self.line((x - 14, m + 5), (x + 14, m + 5), w=2.5)
        self.t(x + 20, m + 5, label, 13, "#111", "start", True)

    def led(self, x, y0, y1, label, colour, sub=None, side=1):
        m = (y0 + y1) / 2
        self.line((x, y0), (x, m - 12))
        self.line((x, m + 12), (x, y1))
        self.o.append(f'<path d="M{x-12} {m-12} h24 l-12 24 z" fill="{colour}" stroke="#222" stroke-width="2"/>')
        self.line((x - 12, m + 12), (x + 12, m + 12), w=2.5)
        anc = "start" if side > 0 else "end"
        self.t(x + side * 20, m + 2, label, 13, "#111", anc, True)
        if sub:
            self.t(x + side * 20, m + 18, sub, 11.5, "#a00", anc)

    def pt(self, x, y0, y1, label, sub):
        m = (y0 + y1) / 2
        self.line((x, y0), (x, m - 18))
        self.line((x, m + 18), (x, y1))
        self.o.append(f'<circle cx="{x-6}" cy="{m}" r="22" fill="#fff" stroke="#222" stroke-width="2"/>')
        self.line((x - 14, m - 14), (x - 14, m + 14), w=3)
        self.line((x - 14, m - 6), (x, m - 18))
        self.line((x - 14, m + 6), (x, m + 18))
        self.o.append(f'<path d="M{x} {m+18} l-9 -2 l5 -7 z" fill="#222"/>')
        self.t(x + 22, m - 8, "C", 11.5, "#555")
        self.t(x + 22, m + 18, "E", 11.5, "#555")
        self.t(x + 40, m + 2, label, 13, "#111", "start", True)
        self.t(x + 40, m + 18, sub, 11.5, "#a00")

    def flag(self, x, y, name, colour, left=True):
        w = 14 + 9 * len(name)
        x0 = x - w if left else x
        self.o.append(f'<rect x="{x0}" y="{y-13}" width="{w}" height="26" rx="5" fill="{colour}"/>')
        self.t(x0 + w / 2, y + 5, name, 13.5, "#fff", "middle", True)

    def gnd(self, x, y):
        for i, hw in enumerate((14, 9, 4)):
            self.line((x - hw, y + i * 5), (x + hw, y + i * 5), w=2)

    def save(self, path):
        self.o.append("</svg>")
        open(path, "w", encoding="utf-8").write("\n".join(self.o))


def gate(path):
    s = S(1620, 760, "Schematic: optical gate simulation",
          "ESP32 off the board. Every coloured flag is one female-to-male jumper to that ESP32 pin.")
    top, bot = 150, 560
    s.line((90, top), (1090, top), c="#d62828", w=3)
    s.line((90, bot), (1450, bot), c="#222", w=3)
    s.flag(90, top, "3V3", "#d62828")
    s.flag(90, bot, "GND", "#3a3a3a")
    for i, (name, pin, col) in enumerate((("GATE 1 · cut-off", "D27", "#e07b1a"), ("GATE 2 · chronograph", "D26", "#8e44ad"))):
        x = 190 + i * 500
        s.t(x + 150, 112, name, 16, "#7a4a00", "middle", True)
        # emitter
        s.dot(x, top); s.dot(x, bot)
        s.res(x, top, 330, "220 Ω", -1)
        s.led(x, 330, bot, "IR LED", "#bfe3f5", "long leg up", -1)
        # sensor
        xs = x + 250
        s.dot(xs, top); s.dot(xs, bot)
        s.res(xs, top, 330, "10 kΩ")
        s.dot(xs, 350)
        s.line((xs, 330), (xs, 370))
        s.pt(xs, 370, bot, "phototransistor", "short leg (C) up")
        s.line((xs, 350), (xs + 70, 350), c=col, w=3)
        s.flag(xs + 70, 350, pin, col, left=False)
        s.line((x + 22, 445), (xs - 44, 445), c="#e53935", w=3, dash="8 6")
        s.o.append(f'<path d="M{xs-34} {445} l-12 -6 v12 z" fill="#e53935"/>')
        s.t((x + xs) / 2 - 6, 432, "IR beam", 12, "#c62828", "middle", True)
        s.t((x + xs) / 2 - 6, 468, "card breaks it", 11.5, "#c62828", "middle")
    # trigger LED
    x = 1200
    s.t(x, 112, "TRIGGER", 16, "#7a4a00", "middle", True)
    s.flag(x - 22, top, "D18", "#2a9d3a", left=False)
    s.line((x, top + 13), (x, 190))
    s.res(x, 190, 330, "220 Ω")
    s.led(x, 330, bot, "green LED", "#35b04a", "= IGBT gate signal")
    s.dot(x, bot)
    # button
    x = 1410
    s.t(x, 112, "ARM / FIRE", 16, "#7a4a00", "middle", True)
    s.flag(x - 22, top, "D25", "#0f9aa8", left=False)
    s.line((x, top + 13), (x, 320))
    s.o.append(f'<circle cx="{x}" cy="320" r="5" fill="#fff" stroke="#222" stroke-width="2"/>')
    s.o.append(f'<circle cx="{x}" cy="390" r="5" fill="#fff" stroke="#222" stroke-width="2"/>')
    s.line((x + 16, 322), (x + 16, 388), w=2.5)
    s.line((x + 16, 355), (x + 34, 355), w=2.5)
    s.t(x + 42, 352, "push button", 13, "#111", "start", True)
    s.t(x + 42, 368, "internal pull-up", 11.5, "#555")
    s.line((x, 395), (x, bot))
    s.dot(x, bot)
    # OLED
    ox, oy = 420, 620
    s.o.append(f'<rect x="{ox}" y="{oy}" width="180" height="100" rx="8" fill="#1f3b63"/>')
    s.t(ox + 90, oy + 56, "OLED SSD1306", 14, "#fff", "middle", True)
    for i, (lab, name, col) in enumerate((("VCC", "3V3", "#d62828"), ("GND", "GND", "#3a3a3a"),
                                          ("SCL", "D22", "#2f6fde"), ("SDA", "D21", "#2f6fde"))):
        xx = ox + 250 + i * 150
        s.t(xx, oy + 44, lab, 13, "#111", "start", True)
        s.line((xx + 36, oy + 40), (xx + 60, oy + 40), c=col, w=3)
        s.flag(xx + 60, oy + 40, name, col, left=False)
    s.t(90, 655, "Signal logic", 15, "#111", "start", True)
    s.t(90, 677, "beam clear: sensor conducts, pin LOW", 12.5)
    s.t(90, 696, "beam blocked: 10 kΩ pulls the pin HIGH", 12.5)
    s.t(90, 715, "IR LED current: (3.3 − 1.3) V ÷ 220 Ω = 9 mA", 12.5)
    s.save(path)


def divider(path):
    s = S(1200, 640, "Schematic: bank-voltage divider simulation",
          "Bench supply stands in for the bank. No capacitors. D34 sees the supply voltage divided by 48.")
    top, bot, xn = 160, 500, 560
    # supply
    s.o.append('<rect x="80" y="250" width="190" height="130" rx="10" fill="#fff" stroke="#222" stroke-width="2.5"/>')
    s.t(175, 300, "Bench supply", 15, "#111", "middle", True)
    s.t(175, 322, "0 to 120 V", 13, "#333", "middle")
    s.t(175, 342, "current limit at minimum", 11.5, "#a00", "middle")
    s.line((175, 250), (175, top), (xn, top), c="#ff3d00", w=3.5)
    s.t(190, top - 10, "+  up to 120 V  (clip on wire 9)", 12.5, "#d32f2f", "start", True)
    s.line((175, 380), (175, bot), (1000, bot), w=3)
    s.t(190, bot + 20, "−  (clip on wire 10)", 12.5, "#333", "start", True)
    s.res(xn, top, 330, "470 kΩ")
    s.dot(xn, 330)
    s.line((xn, 330), (xn, 350))
    s.line((xn - 70, 350), (xn + 70, 350))
    s.res(xn - 70, 350, bot, "10 kΩ", -1)
    s.cap(xn + 70, 350, bot, "1 nF")
    s.dot(xn - 70, bot); s.dot(xn + 70, bot); s.dot(xn, 350)
    s.line((xn, 330), (760, 330), c="#c2185b", w=3)
    s.flag(760, 330, "D34", "#c2185b", left=False)
    s.t(770, 372, "node = supply V ÷ 48", 13, "#111", "start", True)
    for i, l in enumerate(("10 V → 0.21 V", "40 V → 0.83 V", "80 V → 1.67 V", "120 V → 2.50 V", "126 V → 2.63 V (the real bank)")):
        s.t(770, 392 + i * 19, l, 12.5)
    s.flag(1000, bot, "GND", "#3a3a3a", left=False)
    s.gnd(900, bot + 12)
    s.line((900, bot), (900, bot + 12))
    s.dot(900, bot)
    s.t(80, 575, "OLED: VCC → 3V3, GND → GND, SCL → D22, SDA → D21 (same as the gate sim).", 12.5)
    s.t(80, 596, "ESP32 runs from the power bank. If the 10 kΩ is missing, D34 sees the full supply through 470 kΩ: check it first.", 12.5, "#a00")
    s.save(path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    gate(os.path.join(out, "gate_schematic.svg"))
    divider(os.path.join(out, "divider_schematic.svg"))
    print("wrote schematics")
