"""Generate the small PNG glyphs used by the LUNA style sheet (needs Pillow).

Qt style sheets cannot draw check marks, combo-box chevrons or switch knobs, so
LUNA ships them as tiny anti-aliased PNGs (1x and @2x). Re-run this script after
changing the glyph colours:  python tools/design/generate_ui_assets.py
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / 'assets' / 'ui'
SS = 8  # supersampling factor for smooth edges


def _canvas(w, h, scale):
    return Image.new('RGBA', (w * scale * SS, h * scale * SS), (0, 0, 0, 0))


def _finish(img, w, h, scale, name):
    img = img.resize((w * scale, h * scale), Image.LANCZOS)
    suffix = '' if scale == 1 else '@%dx' % scale
    img.save(OUT / (name + suffix + '.png'))


def chevron(color, name):
    for scale in (1, 2):
        w = h = 12
        img = _canvas(w, h, scale); d = ImageDraw.Draw(img); k = scale * SS
        pts = [(2.6 * k, 4.2 * k), (6 * k, 7.8 * k), (9.4 * k, 4.2 * k)]
        d.line(pts, fill=color, width=int(1.7 * k), joint='curve')
        for x, y in (pts[0], pts[-1]):
            r = 0.85 * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=color)
        _finish(img, w, h, scale, name)


def check(color, name):
    for scale in (1, 2):
        w = h = 14
        img = _canvas(w, h, scale); d = ImageDraw.Draw(img); k = scale * SS
        pts = [(3.4 * k, 7.4 * k), (6 * k, 9.9 * k), (10.8 * k, 4.4 * k)]
        d.line(pts, fill=color, width=int(2.0 * k), joint='curve')
        for x, y in (pts[0], pts[-1]):
            r = 1.0 * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=color)
        _finish(img, w, h, scale, name)


def knob(on, name):
    for scale in (1, 2):
        w, h = 40, 22
        img = _canvas(w, h, scale); d = ImageDraw.Draw(img); k = scale * SS
        cx = (w - 11) if on else 11
        r = 8.2
        # soft contact shadow, then the white knob
        d.ellipse(((cx - r) * k, (11 - r + 1.0) * k, (cx + r) * k, (11 + r + 1.0) * k), fill=(0, 0, 0, 46))
        d.ellipse(((cx - r) * k, (11 - r) * k, (cx + r) * k, (11 + r) * k), fill=(255, 255, 255, 255))
        _finish(img, w, h, scale, name)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    chevron((148, 177, 193, 255), 'chevron_down_dark')
    chevron((86, 106, 122, 255), 'chevron_down_light')
    check((5, 42, 53, 255), 'check_dark')
    check((255, 255, 255, 255), 'check_light')
    knob(False, 'knob_off')
    knob(True, 'knob_on')
    print('wrote', sorted(p.name for p in OUT.iterdir()))
