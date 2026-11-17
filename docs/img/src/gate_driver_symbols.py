"""Draws the two custom KiCad symbols (U1 HCPL-3120, U2 MEJ1S0515SC) to scale.

All numbers are millimetres, origin (0, 0) at the middle of the box, Y up.
One grid square is 2.54 mm (100 mil). Run:  python3 gate_driver_symbols.py
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
BG = '#f5f4ef'        # KiCad light background
BODY_FILL = '#ffffc2'
RED = '#840000'       # body outline and pins
PINNUM = '#a90000'    # pin numbers
TEAL = '#006464'      # pin names, reference, value
GREY = '#666666'
BLUE = '#1f4e9c'

PIN_LEN = 2.54
HALF_W = 7.62


def draw(spec, out):
    half_h = spec['half_h']
    fig, ax = plt.subplots(figsize=(12.5, 7.4 if half_h > 6 else 6.4))
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_aspect('equal')
    xmax = 24
    ymax = half_h + 6.3
    ax.set_xlim(-xmax, xmax)
    ax.set_ylim(-(half_h + 8.2), ymax)
    ax.axis('off')

    # grid dots every 2.54 mm
    gx = [i * 2.54 for i in range(-9, 10)]
    gy = [j * 2.54 for j in range(-int((half_h + 8.2) / 2.54), int(ymax / 2.54) + 1)]
    ax.scatter([x for x in gx for _ in gy], [y for _ in gx for y in gy], s=5, c='#b9b7ae', zorder=0)

    # body
    ax.add_patch(Rectangle((-HALF_W, -half_h), 2 * HALF_W, 2 * half_h, fc=BODY_FILL, ec=RED, lw=3, zorder=2))
    # origin cross
    ax.plot([-0.6, 0.6], [0, 0], color=GREY, lw=1, zorder=3)
    ax.plot([0, 0], [-0.6, 0.6], color=GREY, lw=1, zorder=3)
    ax.text(0.9, -1.3, '(0, 0)', color=GREY, fontsize=9, zorder=3)

    for pin in spec['pins']:
        num, name, side, y = pin
        if side == 'L':
            x_end, x_body, ha_name, off = -HALF_W - PIN_LEN, -HALF_W, 'left', 0.8
            x_name = -HALF_W + 0.8
            coord_x, coord_ha = x_end - 0.6, 'right'
        else:
            x_end, x_body, ha_name, off = HALF_W + PIN_LEN, HALF_W, 'right', 0.8
            x_name = HALF_W - 0.8
            coord_x, coord_ha = x_end + 0.6, 'left'
        ax.plot([x_end, x_body], [y, y], color=RED, lw=3, solid_capstyle='butt', zorder=3)
        ax.add_patch(Circle((x_end, y), 0.45, fc='none', ec=RED, lw=1.5, zorder=4))
        ax.text((x_end + x_body) / 2, y + 0.45, num, color=PINNUM, fontsize=17, ha='center', va='bottom', zorder=5)
        ax.text(x_name, y, name, color=TEAL, fontsize=17, ha=ha_name, va='center', zorder=5)
        xs = f'{x_end:g}'
        ys = f'{y:g}'
        ax.text(coord_x, y - 0.1, f'({xs}, {ys})', color=BLUE, fontsize=9.5, ha=coord_ha, va='top', zorder=5)

    # reference / value text
    ax.text(0, half_h + spec['ref_gap'], 'U?', color=TEAL, fontsize=17, ha='center', va='center')
    ax.text(0, -half_h - spec['ref_gap'], spec['value'], color=TEAL, fontsize=17, ha='center', va='center')
    ax.text(0.9, half_h + spec['ref_gap'] + 0.1, f"Reference at (0, {half_h + spec['ref_gap']:g})", color=GREY, fontsize=8.5, ha='left', va='center')
    ax.text(spec['value_note_x'], -half_h - spec['ref_gap'] - 1.8, f"Value at (0, {-(half_h + spec['ref_gap']):g})", color=GREY, fontsize=8.5, ha='center', va='center')

    # dimensions
    top = half_h + 1.6
    ax.annotate('', xy=(-HALF_W, -half_h - 5.4), xytext=(HALF_W, -half_h - 5.4),
                arrowprops=dict(arrowstyle='<->', color=GREY))
    ax.text(0, -half_h - 6.0, '15.24 mm wide (6 grid squares)', color=GREY, fontsize=10, ha='center', va='top')
    ax.annotate('', xy=(-xmax + 1.5, -half_h), xytext=(-xmax + 1.5, half_h), arrowprops=dict(arrowstyle='<->', color=GREY))
    ax.text(-xmax + 0.9, 0, f"{2 * half_h:.2f} mm tall ({int(round(2 * half_h / 2.54))} grid squares)", color=GREY, fontsize=10,
            ha='right', va='center', rotation=90)

    # side labels
    ax.text(-HALF_W - PIN_LEN / 2 - 3.2, half_h + 3.7, spec['left_title'], color='#333', fontsize=11.5, ha='center', va='center', fontweight='bold')
    ax.text(HALF_W + PIN_LEN / 2 + 3.2, half_h + 3.7, spec['right_title'], color='#333', fontsize=11.5, ha='center', va='center', fontweight='bold')

    fig.suptitle(spec['title'], fontsize=15, fontweight='bold', color='#222', y=0.99)
    fig.text(0.5, 0.0, spec['footer'], ha='center', fontsize=10, color='#333')
    fig.savefig(out, dpi=150, facecolor=BG, bbox_inches='tight', pad_inches=0.3)
    plt.close(fig)


U1 = dict(
    title='U1: HCPL-3120 gate-driver optocoupler, drawn in the Symbol Editor',
    half_h=7.62, ref_gap=1.27, value='HCPL-3120', value_note_x=0,
    left_title='ESP32 side', right_title='IGBT side',
    pins=[('2', 'LED+', 'L', 2.54), ('3', 'LED-', 'L', -2.54),
          ('8', 'VCC', 'R', 5.08), ('7', 'VO', 'R', 2.54), ('6', 'VO', 'R', 0), ('5', 'VEE', 'R', -5.08)],
    footer='Blue numbers: where each pin\'s outer end (the end a wire connects to) goes, in mm. Pins 1 and 4 (not connected) are left out on purpose.\n'
           'Pin 7 and pin 6 are both the output: in the schematic, join them with a short wire. Dots: 2.54 mm grid.',
)
U2 = dict(
    title='U2: Murata MEJ1S0515SC isolated 5 V to 15 V module, drawn in the Symbol Editor',
    half_h=5.08, ref_gap=1.27, value='MEJ1S0515SC', value_note_x=0,
    left_title='5 V in (ESP32 side)', right_title='15 V out (IGBT side)',
    pins=[('1', '+Vin', 'L', 2.54), ('2', '-Vin', 'L', -2.54),
          ('7', '+Vout', 'R', 2.54), ('5', '-Vout', 'R', -2.54)],
    footer='Pin order is from the Murata MEJ1 datasheet, single output: 1 = +Vin, 2 = -Vin, 5 = -Vout, 7 = +Vout. The part has no pins 3, 4 or 6.\n'
           'Blue numbers: where each pin\'s outer end goes, in mm. Dots: 2.54 mm grid.',
)

if __name__ == '__main__':
    draw(U1, os.path.join(HERE, '..', 'symbol-U1-HCPL-3120.png'))
    draw(U2, os.path.join(HERE, '..', 'symbol-U2-MEJ1S0515SC.png'))
    print('ok')
