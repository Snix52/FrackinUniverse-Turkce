"""Verify the weapon, armor and materials inventory against the pinned FU tree."""
import argparse
from pathlib import Path

import build_validate as build
import qa_integrity as qa
from item_references import check_gather_items, check_references, check_targets
from plan_translation import digest, read
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
CATEGORIES = 'items/categories.config'
BASE_LABELS = {
    '/labels/chestarmour': 'Chest Armour',
    '/labels/headarmour': 'Head Armour',
    '/labels/legarmour': 'Leg Armour',
    '/labels/enviroProtectionPack': 'Enviro Protection Pack',
    '/labels/mechPart': 'Mech Component',
}
INACTIVE_SHA256 = 'f5544b507ad614c6f03673094477c10d4bb98a0637132f75c8054aa0a1638972'


def validate_manifest(manifest, catalog, inactive):
    rows = manifest['translations']
    parked = inactive['rows']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.116.0-beta' or len(rows) != 4111
            or len(keys) != 4111 or len({r['asset'] for r in rows}) != 2096
            or digest(rows) != build.V116_SHA256):
        raise ValueError('v0.116 field or translation drift')
    if (digest(parked) != INACTIVE_SHA256 or len(parked) != 53
            or inactive['source_commit'] != manifest['source_commit']
            or {r['asset'] for r in parked} != set(build.V019_DEAD_CRAFTING_ITEM_ASSETS)):
        raise ValueError('Inactive inventory drift')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in parked:
        current = index.get((row['asset'], row['pointer']))
        if current is not None and not build.reviewed_legacy_text(current):
            raise ValueError('Unreviewed inactive field in live catalog')
    if sum(r['asset'] == CATEGORIES for r in rows) != 56:
        raise ValueError('Missing category labels')
    policy = read(TOOLS / 'rules/text_integrity.json')
    terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
    for row in rows + parked:
        qa.validate_format(row, policy)
        terms.validate(row)
    for row in rows:
        key = row['asset'], row['pointer']
        if index.get(key) != row:
            raise ValueError('v0.116 catalog mismatch: ' + repr(key))
        if build.protected_category(row['pointer'], row['en']):
            label = index[CATEGORIES, '/labels/' + row['en']]
            # FU groups six distinct tool types under a shared display label.
            expected = 'Yükseltilebilir Alet' if row['en'] in {
                'detector', 'hookshot', 'mechrepairtool', 'parasol', 'relocator', 'translocator'
            } else row['tr']
            if build.COLOR.sub('', label['tr']) != expected:
                raise ValueError('Category mismatch: ' + repr(key))


def validate_source(rows, source):
    cache, assets = {}, {}
    for row in rows:
        asset, pointer = row['asset'], row['pointer']
        info = row.get('qa', {})
        if info.get('external_base_verified'):
            if asset != CATEGORIES or BASE_LABELS.get(pointer) != row['en']:
                raise ValueError('Unknown base label: ' + asset + pointer)
            continue
        if info.get('layered_source'):
            build.verify_layered_row(row, source, cache)
            continue
        if asset not in assets:
            assets[asset] = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
        actual = build.read_at(assets[asset], pointer)
        touched, value = build.source_patch_value(asset, pointer, source, cache)
        if actual != row['en'] or (touched and value != row['en']):
            raise ValueError('v0.116 pinned source mismatch: ' + asset + pointer)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v116_translations.json')
    inactive = read(TOOLS / 'v116_inactive.json')
    catalog = read(TOOLS / 'ceviriler.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if any(manifest['source_' + k] != pin[k] for k in ('commit', 'repository', 'declared_version')):
        raise ValueError('v0.116 manifest source pin drift')
    validate_manifest(manifest, catalog, inactive)
    validate_source(manifest['translations'] + inactive['rows'], source)
    rows = catalog['translations']
    from item_tooltips import V116_RARITIES
    for asset, (rarity, both) in V116_RARITIES.items():
        data = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
        if (data.get('rarity') != rarity or data.get('builder') or 'tooltipFields' in data
                or (both is not None and data.get('twoHanded') is not both)):
            raise ValueError('Item tooltip source drift: ' + asset)
        result = build.simulate(data, [build.tooltip_batch(asset)])
        if not result.pop('tooltipFields', {}).get('rarityLabel') or result != data:
            raise ValueError('Item tooltip changed gameplay data: ' + asset)
    check_targets(source, build.parse_jsonc, rows)
    targets = check_gather_items(source, build.parse_jsonc, rows)
    refs = check_references(rows)
    if targets < 144 or refs < 468:
        raise ValueError('Lost quest target or item reference coverage')
    print(f'v0.116 PASS: 4111 fields, 53 inactive, {refs} references, {targets} quest targets')


if __name__ == '__main__':
    main()
