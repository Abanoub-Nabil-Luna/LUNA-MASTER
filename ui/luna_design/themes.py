"""LUNA colour themes.

Each theme is a short list of *base* colours. ``build_palette`` derives every
other value (glass fills, hairlines, soft tints, ambient gradient stops) from
those bases so all four themes stay consistent and a new theme is ~25 lines.

The returned dict keeps every legacy key used by ``lok_ui_kit`` (bg, sidebar,
surface, surface_alt, hover, border, text, muted, accent, accent_dim, code_bg,
code_head, danger, warn, ok, glass, glass_strong, glass_soft, selection,
scroll) so saved settings and message rendering keep working unchanged.
"""
from .colors import mix, rgba

# Transparency preset: "Medium" frosted glass as requested for LUNA.
GLASS_LEVELS = {
    'low': (0.82, 0.94, 0.70),      # (glass, glass_strong, glass_soft)
    'medium': (0.66, 0.88, 0.48),
    'high': (0.48, 0.72, 0.32),
}
DEFAULT_GLASS = 'medium'

_BASES = {
    # LUNA Eclipse (signature): midnight indigo glass, pearl text, "halo" champagne-gold
    # accent that reads as moonlight on glass. Neutrals are tinted violet-blue, never grey.
    'luna': dict(
        mode='dark', label='LUNA Eclipse — هالة القمر',
        bg='#0A0C18', sidebar='#0D1020', surface='#141830', surface_alt='#0F1226',
        raised='#1C2140', hover='#232A4D', border='#2B3257', border_strong='#414A7A',
        text='#F3F0FA', muted='#A9A6C4', subtle='#7C7A9C',
        accent='#E9CB92', accent_strong='#F8E6BC', accent_dim='#8C7647', on_accent='#2A1F0A',
        glow_a='#E9CB92', glow_b='#6E63E8', ambient_core_src='glow_b', ambient_mid_src='glow_a',
        danger='#FF8FA3', warn='#FFB36B', ok='#7BE0B8', info='#9DB4FF',
        code_bg='#080A15', code_head='#161B36', scroll='#363E6C',
    ),
    # LUNA Night: ink-navy glass with moonlit cyan and a faint violet bloom.
    'frost': dict(
        mode='dark', label='LUNA Frost — زجاج جليدي',
        bg='#071521', sidebar='#091B29', surface='#10283A', surface_alt='#0B2030',
        raised='#163249', hover='#17384B', border='#28556A', border_strong='#3A6F87',
        text='#E8F8FF', muted='#91B0BF', subtle='#6F8D9D',
        accent='#53DDF5', accent_strong='#9BEFFC', accent_dim='#287F96', on_accent='#052A35',
        glow_a='#2FC6E4', glow_b='#7B7DFF',
        danger='#FF8194', warn='#FFD58A', ok='#72E5C1', info='#8DB6FF',
        code_bg='#06111B', code_head='#103044', scroll='#28566B',
    ),
    'blue': dict(
        mode='light', label='LUNA Sky — أزرق هادئ',
        bg='#EAF4FB', sidebar='#F3FAFF', surface='#FFFFFF', surface_alt='#EFF7FC',
        raised='#FFFFFF', hover='#DFEFF9', border='#C3DCEC', border_strong='#93BDD8',
        text='#14344A', muted='#4F6C82', subtle='#7C95A6',
        accent='#1673B3', accent_strong='#0E5C94', accent_dim='#8CC9ED', on_accent='#FFFFFF',
        glow_a='#4FB6F0', glow_b='#8E9BFF',
        danger='#C23B57', warn='#8F5F10', ok='#14765F', info='#2D63C8',
        code_bg='#E6F1F8', code_head='#D6E8F3', scroll='#B5D3E5',
    ),
    'light': dict(
        mode='light', label='LUNA Pearl — فاتح بسيط',
        bg='#F3F6F9', sidebar='#FFFFFF', surface='#FFFFFF', surface_alt='#F4F7FA',
        raised='#FFFFFF', hover='#E8EEF3', border='#D8E0E7', border_strong='#B3C2CE',
        text='#1D2F3E', muted='#566A7A', subtle='#7B8D9B',
        accent='#0F7B95', accent_strong='#0A6074', accent_dim='#A6D5E2', on_accent='#FFFFFF',
        glow_a='#47B8D0', glow_b='#9AA6FF',
        danger='#B8384F', warn='#8A5A0A', ok='#157A62', info='#2A5CC0',
        code_bg='#EDF1F5', code_head='#E0E7EE', scroll='#C5D1DB',
    ),
}
# 'dark' is kept as an alias for settings saved by older LUNA builds.
_BASES['dark'] = dict(_BASES['frost'])

THEME_NAMES = ('luna', 'frost', 'blue', 'light')       # shown in the appearance menu
ALL_THEME_KEYS = tuple(_BASES)                  # includes the legacy alias
DEFAULT_THEME = 'luna'


def theme_label(name):
    return _BASES.get(name, _BASES[DEFAULT_THEME])['label']


def theme_mode(name):
    return _BASES.get(name, _BASES[DEFAULT_THEME])['mode']


def build_palette(name=DEFAULT_THEME, glass=DEFAULT_GLASS):
    """Return the full derived palette for ``name`` (unknown names -> default)."""
    key = str(name or DEFAULT_THEME).strip().lower()
    base = _BASES.get(key) or _BASES[DEFAULT_THEME]
    dark = base['mode'] == 'dark'
    g_soft_fill, g_strong_fill, g_base_fill = None, None, None
    base_alpha, strong_alpha, soft_alpha = GLASS_LEVELS.get(glass, GLASS_LEVELS[DEFAULT_GLASS])
    if not dark:  # light glass needs to be a little denser to keep text crisp
        base_alpha, strong_alpha, soft_alpha = (min(0.96, base_alpha + 0.08),
                                                min(0.98, strong_alpha + 0.06),
                                                min(0.90, soft_alpha + 0.14))
    p = {k: v for k, v in base.items() if k not in ('mode', 'label', 'ambient_core_src', 'ambient_mid_src')}
    p['mode'] = base['mode']
    p['label'] = base['label']
    surface, surface_alt, raised = base['surface'], base['surface_alt'], base['raised']
    accent, border, bg = base['accent'], base['border'], base['bg']

    # --- glass materials (legacy keys + new ones) -----------------------
    p['glass'] = rgba(surface, base_alpha)
    p['glass_strong'] = rgba(surface, strong_alpha)
    p['glass_soft'] = rgba(surface_alt, soft_alpha)
    p['glass_raised'] = rgba(raised, min(0.96, base_alpha + 0.10))
    p['sidebar_glass'] = rgba(base['sidebar'], 0.94 if dark else 0.92)
    p['topbar_glass'] = rgba(bg, 0.80 if dark else 0.78)

    # --- lines, highlights, tints ----------------------------------------
    p['hairline'] = rgba(border, 0.70 if dark else 0.85)
    p['edge'] = rgba('#FFFFFF', 0.09 if dark else 0.90)          # light catching the glass top edge
    p['edge_accent'] = rgba(accent, 0.34 if dark else 0.30)      # cyan lower edge
    p['selection'] = rgba(accent, 0.15 if dark else 0.12)
    p['accent_soft'] = rgba(accent, 0.12 if dark else 0.10)
    p['accent_soft_strong'] = rgba(accent, 0.22 if dark else 0.18)
    p['accent_line'] = rgba(accent, 0.38 if dark else 0.34)
    p['danger_soft'] = rgba(base['danger'], 0.14)
    p['danger_line'] = rgba(base['danger'], 0.42)
    p['ok_soft'] = rgba(base['ok'], 0.16 if dark else 0.13)
    p['ok_line'] = rgba(base['ok'], 0.40)
    p['warn_soft'] = rgba(base['warn'], 0.16 if dark else 0.14)
    p['warn_line'] = rgba(base['warn'], 0.42)
    p['focus'] = accent

    # --- surfaces built from gradients ----------------------------------
    p['panel_top'] = rgba(raised, 0.80 if dark else 0.92)
    p['panel_bottom'] = rgba(surface_alt, 0.72 if dark else 0.84)
    p['card_top'] = rgba(raised, 0.74 if dark else 0.94)
    p['card_bottom'] = rgba(surface, 0.70 if dark else 0.86)
    p['card_hover_top'] = rgba(base['hover'], 0.92 if dark else 0.98)
    p['card_hover_bottom'] = rgba(raised, 0.88 if dark else 0.94)

    # --- ambient page background (aurora of two soft blooms over the base)
    core_src = base.get('ambient_core_src', 'glow_a')
    mid_src = base.get('ambient_mid_src', 'glow_b')
    p['ambient_core'] = mix(bg, base[core_src], 0.20 if dark else 0.10)
    p['ambient_mid'] = mix(bg, base[mid_src], 0.07 if dark else 0.05)
    p['ambient_edge'] = bg

    # --- shadows (QColor-friendly: r,g,b,alpha 0-255) ---------------------
    p['shadow_rgb'] = (0, 0, 0) if dark else (31, 84, 104)
    p['shadow_boost'] = 2.0 if dark else 0.9   # black shadows need more alpha on dark glass
    return p


def legacy_preset(name):
    """The subset of keys the pre-redesign ``THEME_PRESETS`` exposed."""
    full = build_palette(name)
    keys = ('bg', 'sidebar', 'surface', 'surface_alt', 'hover', 'border', 'text', 'muted',
            'accent', 'accent_dim', 'code_bg', 'code_head', 'danger', 'warn', 'ok',
            'glass', 'glass_strong', 'glass_soft', 'selection', 'scroll')
    return {k: full[k] for k in keys}
