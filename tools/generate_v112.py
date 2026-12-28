"""Exact-source gate for the approved v0.112 content manifest."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source
from revision_v119 import prior_rows

TOOLS = Path(__file__).resolve().parent
APPROVED_ROWS_SHA256 = '08b0b884bc55cfbe2061251a52141ea39faf11e4f0610b45f708638c45a1da88'

LAYERED_FIELDS = {
    ('items/generic/meat/cookedalienmeat.consumable', '/description'),
    ('items/generic/meat/cookedbacon.consumable', '/description'),
    ('items/generic/meat/cookedfish.consumable', '/description'),
    ('items/generic/meat/cookedham.consumable', '/description'),
    ('items/generic/meat/cookedpoultry.consumable', '/description'),
    ('items/generic/meat/cookedribmeat.consumable', '/description'),
    ('items/generic/meat/cookedtentacle.consumable', '/description'),
    ('items/generic/meat/rawbacon.consumable', '/description'),
    ('items/generic/meat/rawfish.consumable', '/description'),
    ('items/generic/meat/rawpoultry.consumable', '/description'),
    ('items/generic/shop/cheese.consumable', '/description'),
    ('items/generic/shop/chocolate.consumable', '/description'),
    ('items/generic/shop/egg.consumable', '/description'),
    ('items/generic/shop/milk.consumable', '/description'),
}


def validate_manifest(manifest, catalog, review):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.112.0-beta' or len(rows) != 620
            or len(keys) != 620 or len({r['asset'] for r in rows}) != 170):
        raise ValueError('v0.112 scope/count drift')
    core = sorted([{k: r[k] for k in ('asset', 'pointer', 'en', 'tr')} for r in rows],
                  key=lambda r: (r['asset'], r['pointer']))
    core = prior_rows('v112_translations.json', core)
    if digest(core) != APPROVED_ROWS_SHA256:
        raise ValueError('v0.112 approved translation membership/content drift')
    if (review['status'] != 'APPROVED_LANGUAGE_AND_SOURCE_PREFLIGHT'
            or manifest['approved_packet_sha256'] != review['approved_packet_sha256']
            or review['approved_rows_sha256'] != APPROVED_ROWS_SHA256):
        raise ValueError('v0.112 language approval mismatch')
    version = tuple(map(int, catalog['translation_version'].split('-')[0].split('.')))
    if version < (0, 112, 0):
        raise ValueError('Catalog version behind v0.112')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = (row['asset'], row['pointer'])
        expected_qa = (dict(layered_source=True, source_patch=row['asset'] + '.patch')
                       if key in LAYERED_FIELDS else None)
        if key == ('objects/kheAA/kheAA_containerLink/kheAA_containerLink2.object', '/description'):
            expected_qa = {'source_newline_pattern': 'CLCL'}
        if row.get('qa') != expected_qa:
            raise ValueError('v0.112 source provenance mismatch: ' + repr(key))
        current = index.get(key)
        if not current or any(current.get(k) != row.get(k) for k in ('en', 'tr', 'qa')):
            raise ValueError('v0.112 catalog mismatch: ' + repr(key))


def validate_source(rows, source):
    cache, assets = {}, {}
    for row in rows:
        if row.get('qa', {}).get('layered_source'):
            build.verify_layered_row(row, source, cache)
            continue
        asset = row['asset']
        if asset not in assets:
            assets[asset] = build.parse_jsonc((source / asset).read_bytes().decode('utf-8-sig'))
        actual = build.read_at(assets[asset], row['pointer'])
        if not isinstance(actual, str) or actual.replace('\r\n', '\n') != row['en']:
            raise ValueError('v0.112 pinned source mismatch: ' + asset + row['pointer'])
        touched, value = build.source_patch_value(asset, row['pointer'], source, cache)
        if touched and value != row['en']:
            raise ValueError('v0.112 unreviewed FU overlay: ' + asset + row['pointer'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    verify_source(args.source.resolve())
    manifest = read(TOOLS / 'v112_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if (manifest['source_commit'] != pin['commit']
            or manifest['source_repository'] != pin['repository']
            or manifest['source_declared_version'] != pin['declared_version']):
        raise ValueError('v0.112 manifest source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'),
                      read(TOOLS.parent / 'docs/reviews/automation-kitchen-trade-20261128.json'))
    validate_source(manifest['translations'], args.source)
    print('v0.112 source gate PASS: 620 fields, 170 assets, 14 FU patch fields')


if __name__ == '__main__':
    main()
