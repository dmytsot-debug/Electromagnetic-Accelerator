import schemdraw, schemdraw.elements as elm
schemdraw.config(fontsize=12, lw=1.5)
import os
OUT = os.path.join(os.path.dirname(__file__), '..', 'gate-driver-schematic.png')
RED = '#c0392b'; GRN = '#1e7d3a'

with schemdraw.Drawing(show=False) as d:
    # isolation gap band
    d += elm.Rect(corner1=(-0.7, -4.6), corner2=(0.7, 9.6), fill='#fde7e4', color='#f5b7ae', lw=0.8, zorder=0)
    d += elm.Label().at((0, 10.3)).label('ISOLATION GAP\n2 mm cut, no copper crosses\n(ends at the 8 mm bridge)', color=RED, fontsize=11)
    d += elm.Label().at((-8, 10.3)).label('ESP32 HALF', fontsize=14)
    d += elm.Label().at((-8, 9.6)).label('5 V battery bank, ESP32 ground', fontsize=10, color='#555')
    d += elm.Label().at((7, 10.3)).label('IGBT HALF', fontsize=14)
    d += elm.Label().at((7, 9.6)).label('floats with the IGBT emitter (up to 154 V)', fontsize=10, color='#555')

    # U1 gate driver
    U1 = elm.Ic(pins=[elm.IcPin(name='LED+', pin='2', side='left', slot='2/2'),
                      elm.IcPin(name='LED-', pin='3', side='left', slot='1/2'),
                      elm.IcPin(name='VCC', pin='8', side='right', slot='4/4'),
                      elm.IcPin(name='VO', pin='7', side='right', slot='3/4'),
                      elm.IcPin(name='VO', pin='6', side='right', slot='2/4'),
                      elm.IcPin(name='VEE', pin='5', side='right', slot='1/4')],
                size=(3.2, 3.8), leadlen=1.0, fill='#fff9e6').anchor('center').at((0, 5))
    d += U1.label('U1\nHCPL-3120', loc='top', fontsize=12)

    # U2 isolated DC-DC
    U2 = elm.Ic(pins=[elm.IcPin(name='+Vin', pin='1', side='left', slot='2/2'),
                      elm.IcPin(name='-Vin', pin='2', side='left', slot='1/2'),
                      elm.IcPin(name='+Vout', pin='7', side='right', slot='2/2'),
                      elm.IcPin(name='-Vout', pin='5', side='right', slot='1/2')],
                size=(3.2, 2), leadlen=1.0, fill='#fff9e6').anchor('center').at((0, -3))
    d += U2.label('U2\nMEJ1S0515SC\n5 V in, 15 V out', loc='bottom', fontsize=11, ofst=0.3)

    # J1 header
    J1 = elm.Ic(pins=[elm.IcPin(name='5V', pin='1', side='right', slot='3/3'),
                      elm.IcPin(name='GND', pin='2', side='right', slot='2/3'),
                      elm.IcPin(name='TRIG', pin='3', side='right', slot='1/3')],
                size=(1.6, 3), leadlen=0.8).anchor('center').at((-12, 4.5))
    d += J1.label('J1\nfrom ESP32', loc='left', fontsize=11)
    d += elm.Line().at(J1.pin1).right(0.8)
    d += elm.Vdd().label('+5V')
    d += elm.Line().at(J1.pin2).right(0.8)
    d += elm.Ground()
    d += elm.Line().at(J1.pin3).right(1.6)
    nA = d.add(elm.Dot())
    d += elm.Resistor().down(2.5).label('R3\n10 kΩ', loc='bottom')
    d += elm.Ground()
    d += elm.Line().at(nA.end).right(0.5)
    d += elm.Resistor().right(2.6).label('R1  150 Ω')
    d += elm.Wire('|-').to(U1.pin2)
    d += elm.Line().at(U1.pin3).left(0.6)
    d += elm.Ground()
    d += elm.Label().at((-9.9, 3.0)).label('from GPIO26', fontsize=10, color='#555')

    # ESP32 side power for U2
    d += elm.Line().at(U2.pin1).left(0.8)
    d += elm.Vdd().label('+5V')
    d += elm.Line().at(U2.pin2).left(0.8)
    d += elm.Ground()
    d += elm.Capacitor(polar=True).at((-6, -1.8)).down(2.4).label('C1\n10 µF\n25 V', loc='bottom')
    d += elm.Ground()
    d += elm.Vdd().at((-6, -1.8)).label('+5V')

    # IGBT side, U1 supply pins
    d += elm.Line().at(U1.pin8).right(0.8)
    d += elm.Vdd().label('+15V', color=GRN)
    d += elm.Line().at(U1.pin5).right(0.8)
    d += elm.GroundSignal().label('EMIT', loc='right', color=GRN)

    # gate path
    d += elm.Line().at(U1.pin6).right(0.6)
    d += elm.Dot()
    d += elm.Line().up().toy(U1.pin7)
    d += elm.Dot()
    d += elm.Line().at(U1.pin7).right(0.6)
    d += elm.Label().at((U1.pin7[0] + 0.75, U1.pin7[1] - 0.45)).label('join 7 and 6', fontsize=8, color='#555', halign='left')
    d += elm.Resistor().right(2.6).label('R2  4.7 Ω')
    d += elm.Line().right(0.8)
    g1 = d.add(elm.Dot())
    d += elm.Resistor().down(2.6).label('R4\n10 kΩ', loc='bottom')
    d += elm.GroundSignal().label('EMIT', loc='right', color=GRN)
    d += elm.Line().at(g1.end).right(2.0)
    g2 = d.add(elm.Dot())
    d += elm.Zener().down(2.6).reverse().label('D1\n18 V\nzener', loc='bottom')
    d += elm.GroundSignal().label('EMIT', loc='right', color=GRN)
    d += elm.Label().at((g1.end[0] + 1.0, g1.end[1] + 0.5)).label('GATE', fontsize=11, color=GRN)

    J2 = elm.Ic(pins=[elm.IcPin(name='GATE', pin='1', side='left', slot='2/2'),
                      elm.IcPin(name='EMIT', pin='2', side='left', slot='1/2')],
                size=(1.8, 2), leadlen=0.8).theta(0).anchor('pin1').at((g2.end[0] + 3.8, g2.end[1]))
    d += J2.label('J2\nscrew\nterminal', loc='right', fontsize=11)
    d += elm.Line().at(g2.end).to(J2.pin1)
    d += elm.Line().at(J2.pin2).left(0.6)
    d += elm.GroundSignal().label('EMIT', loc='right', color=GRN)

    # U2 output and the 15 V parts
    d += elm.Line().at(U2.pin7).right(0.8)
    d += elm.Vdd().label('+15V', color=GRN)
    d += elm.Line().at(U2.pin5).right(0.8)
    d += elm.GroundSignal().label('EMIT', loc='right', color=GRN)
    for x, part in [(5.5, 'C2'), (8.0, 'C3'), (10.5, 'R5')]:
        d += elm.Vdd().at((x, -1.0)).label('+15V', color=GRN)
        if part == 'C2':
            d += elm.Capacitor(polar=True).at((x, -1.0)).down(2.6).label('C2\n47 µF\n35 V', loc='bottom')
        elif part == 'C3':
            d += elm.Capacitor().at((x, -1.0)).down(2.6).label('C3\n100 nF\nat U1', loc='bottom')
        else:
            d += elm.Resistor().at((x, -1.0)).down(2.0).label('R5\n1.5 kΩ', loc='bottom')
            d += elm.LED().down(2.0).label('D2\ngreen\n"15 V on"', loc='bottom')
        d += elm.GroundSignal().label('EMIT', loc='right', color=GRN)

    # off-board note
    d += elm.Label().at((12.0, 1.9)).label('to the IGBTs (twisted pair, < 10 cm):\nGATE → a 10 Ω resistor on each\n    IGBT gate leg\nEMIT → IGBT 2\'s emitter leg', fontsize=10, color='#555', halign='left')

    d += elm.Label().at((1.5, -8.2)).label(
        'Symbols with the same name are wired together: every +5V is one wire, every GND is one wire, every +15V is one wire, every EMIT is one wire.\n'
        'GND (ESP32 half) and EMIT (IGBT half) must NEVER connect. In KiCad, use GND only on the ESP32 half and a label called EMIT on the IGBT half.',
        fontsize=10.5, color='#333')
    d.save(OUT, dpi=170, transparent=False)
print('ok')
