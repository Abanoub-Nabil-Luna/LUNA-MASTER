import json
from pathlib import Path
from lok_feature_catalog import FeatureCatalog


def test_catalog_validates_and_lists_all_160():
    project = Path(__file__).resolve().parents[1]
    catalog = FeatureCatalog(project)
    assert catalog.summary()['approved'] == 160
    assert catalog.summary()['groups'] == 15
    assert len(catalog.rows()) == 160
    assert len(catalog.groups()) == 15


def test_catalog_search_and_group_filter():
    project = Path(__file__).resolve().parents[1]
    catalog = FeatureCatalog(project)
    rows = catalog.rows('مدير الموديلات')
    assert len(rows) == 1 and rows[0]['number'] == 1
    group = catalog.groups()[0]
    assert len(catalog.rows(group=group)) == 8


def test_catalog_rejects_incomplete_manifest(tmp_path):
    catalog_dir = tmp_path / 'data' / 'catalogs'
    catalog_dir.mkdir(parents=True)
    (catalog_dir / 'LOKY_ARCHITECTURE_MANIFEST_AR.json').write_text(
        json.dumps({'features': [], 'groups': []}), encoding='utf-8')
    try:
        FeatureCatalog(tmp_path)
        assert False, 'incomplete manifest must fail closed'
    except ValueError:
        pass
