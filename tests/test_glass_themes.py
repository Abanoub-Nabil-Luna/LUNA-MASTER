"""Glass themes (violet_glass, sky_glass, glass_light): complete roles and AA contrast."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from luna_design import themes as D  # noqa: E402
from luna_design.tokens import COLOR_ROLES, contrast_ratio  # noqa: E402

GLASS = ('violet_glass', 'sky_glass', 'glass_light', 'classic_glass')


def test_registered_with_labels():
    for name in GLASS:
        assert name in D.THEME_NAMES and name in D.THEME_LABELS


def test_complete_roles():
    for name in GLASS:
        t = D.build_theme(name)
        assert all(role in t for role in COLOR_ROLES), name


def test_text_contrast_aa():
    for name in GLASS:
        t = D.build_theme(name)
        for fg in ('text', 'text_secondary', 'muted'):
            for bg in ('bg', 'surface', 'surface_alt'):
                assert contrast_ratio(t[fg], t[bg]) >= 4.5, (name, fg, bg)
        assert contrast_ratio(t['on_accent'], t['accent']) >= 4.5, name


def test_light_set_matches_palette_brightness():
    for name in GLASS:
        bg = D.build_theme(name)['bg']
        light = contrast_ratio(bg, '#ffffff') < contrast_ratio(bg, '#000000')
        assert (name in D.LIGHT_THEMES) == light, name


def test_only_glass_themes_and_default():
    assert set(D.THEME_NAMES) == set(GLASS) | {'system'}
    assert D.DEFAULT_THEME == 'violet_glass'


def test_legacy_names_map_to_glass():
    for old, new in (('dark', 'classic_glass'), ('frost_dark', 'classic_glass'), ('mono_dark', 'violet_glass'),
                     ('light', 'glass_light'), ('frost', 'sky_glass'), ('nope', 'violet_glass')):
        assert D.normalize_theme(old) == new
        assert D.build_theme(old)['bg'] == D.build_theme(new)['bg']


if __name__ == '__main__':
    for fn in [v for k, v in dict(globals()).items() if k.startswith('test_')]:
        fn()
    print('ok')
