"""Tiny colour helpers (no Qt, no third-party packages)."""


def hex_to_rgb(value):
    value = str(value).strip().lstrip('#')
    if len(value) == 3:
        value = ''.join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError('expected #RGB or #RRGGBB, got %r' % value)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def rgba(value, alpha):
    """``rgba(r,g,b,a)`` string accepted by Qt style sheets."""
    r, g, b = hex_to_rgb(value)
    alpha = max(0.0, min(1.0, float(alpha)))
    text = ('%.2f' % alpha).rstrip('0').rstrip('.') or '0'
    return 'rgba(%d,%d,%d,%s)' % (r, g, b, text)


def mix(first, second, amount):
    """Blend ``first`` towards ``second`` (amount 0..1) and return a hex colour."""
    a, b = hex_to_rgb(first), hex_to_rgb(second)
    amount = max(0.0, min(1.0, float(amount)))
    return rgb_to_hex(tuple(x + (y - x) * amount for x, y in zip(a, b)))


def luminance(value):
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(foreground, background):
    """WCAG 2.x contrast ratio between two opaque colours."""
    l1, l2 = luminance(foreground), luminance(background)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)
