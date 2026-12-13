"""Verify the v0.115 scope, pinned source and player-facing references."""
import argparse
from pathlib import Path

import build_validate as build
from item_references import check_gather_items, check_references, check_targets
from plan_translation import digest, read
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent


def validate_manifest(manifest, catalog):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.115.0-beta' or len(rows) != 7553
            or len(keys) != 7553 or len({r['asset'] for r in rows}) != 1842
            or digest(rows) != build.V115_SHA256):
        raise ValueError('v0.115 field or translation drift')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = row['asset'], row['pointer']
        if not (key[1].lower().endswith('description') or key[1] == '/augment/displayName'):
            raise ValueError('Unexpected field: ' + repr(key))
        if index.get(key) != row or row['en'] == row['tr']:
            raise ValueError('v0.115 catalog mismatch: ' + repr(key))


def validate_source(rows, source):
    cache, assets = {}, {}
    for row in rows:
        asset, pointer = row['asset'], row['pointer']
        if asset not in assets:
            assets[asset] = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
        actual = build.read_at(assets[asset], pointer)
        touched, value = build.source_patch_value(asset, pointer, source, cache)
        if actual != row['en'] or (touched and value != row['en']):
            raise ValueError('v0.115 pinned source mismatch: ' + asset + pointer)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v115_translations.json')
    catalog = read(TOOLS / 'ceviriler.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if any(manifest['source_' + key] != pin[key] for key in ('commit', 'repository', 'declared_version')):
        raise ValueError('v0.115 manifest source pin drift')
    validate_manifest(manifest, catalog)
    validate_source(manifest['translations'], source)
    check_targets(source, build.parse_jsonc, catalog['translations'])
    targets = check_gather_items(source, build.parse_jsonc, catalog['translations'])
    if targets < 144:
        raise ValueError('Unexpected loss of quest target coverage')
    refs = check_references(catalog['translations'])
    print(f'v0.115 source gate PASS: 7553 fields, 1842 assets, {refs} references, {targets} quest targets')


if __name__ == '__main__':
    main()
