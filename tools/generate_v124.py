"""Check the final FU inventory without changing lookup keys or re-enabling old recipes."""
import argparse
from collections import Counter
from pathlib import Path

import build_validate as build
from generate_v118 import TOOLS, check_catalog
from plan_translation import digest, read
from write_build_evidence import verify_source


def validate(manifest, catalog, source):
    if manifest['translation_version'] != '0.124.0-beta' or digest(manifest) != build.V124_SHA256:
        raise ValueError('v0.124 inventory drift')
    check_catalog(manifest, catalog, source)
    preserved = manifest['retained']
    if Counter(t['reason'] for t in preserved) != {'radio_id': 455, 'category_id': 55, 'name_or_language': 81}:
        raise ValueError('Incomplete retained inventory')
    original = {(r['asset'], r['pointer']) for r in catalog['translations']}
    retained = {(r['asset'], r['pointer']) for r in preserved}
    if len(retained) != 591 or original & retained:
        raise ValueError('Duplicate or overwritten protected field')
    # Use the same source reader for layered FU patches and plain fields.
    audit = dict(manifest, translations=preserved)
    check_catalog(audit, audit, source)
    rows = manifest['translations']
    old = [t for t in rows if t['asset'] in build.V019_DEAD_CRAFTING_ITEM_ASSETS]
    if len(old) != 50 or len(rows) != 53 or len({t['asset'] for t in old}) != 26:
        raise ValueError('Legacy item coverage changed')
    rarity = manifest['rarities']
    if set(rarity) != {r['asset'] for r in rows if not r['asset'].endswith('.matmod')}:
        raise ValueError('Missing or unrelated tooltip')
    for t in rows:
        if t['en'] == t['tr'] or t['pointer'] not in ('/shortdescription', '/description', '/Description'):
            raise ValueError('Not an item name or description')
        doc = build.parse_jsonc((source / t['asset']).read_text(encoding='utf-8-sig'))
        key = t['pointer'][1:]
        patch = build.translation_patch(t['asset'], [t])
        expected = {**doc, key: t['tr']}
        if t['asset'] in rarity:
            if (doc.get('rarity') != rarity[t['asset']] or doc.get('builder')
                    or 'tooltipFields' in doc or patch[-1] != build.tooltip_batch(t['asset'])):
                raise ValueError('Legacy tooltip source drift')
            expected['tooltipFields'] = patch[-1][-1]['value']
        if build.simulate(doc, patch) != expected:
            raise ValueError('Unexpected changes outside ' + t['pointer'])
        other = {**doc, key: 'Another translation', 'tooltipFields': {'rarityLabel': 'Other'}}
        if build.simulate(other, patch) != other:
            raise ValueError('Overwriting another translation')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    validate(read(TOOLS / 'v124_translations.json'), read(TOOLS / 'ceviriler.json'), source)
    print('v0.124 source gate PASS')
