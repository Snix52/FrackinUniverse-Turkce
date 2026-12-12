"""Verify the starting items and guarded furniture tooltip inventory."""
import argparse
from pathlib import Path

import build_validate as build
from generate_v113 import validate_source
from plan_translation import digest, read
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
ROWS = '1adcd92b3302fa08ff0309c29d4b1c3b7ef24f8c2716a44f333252d900b46b24'
TOOLTIPS = 'c66f763121faf933c92145f04f23c4b5cea16d893c9deabea5bf56d32de4e03b'


def validate_manifest(manifest, catalog):
    rows = manifest['translations']
    if manifest['translation_version'] != '0.114.0-beta' or digest(rows) != ROWS:
        raise ValueError('v0.114 item drift')
    if digest(manifest['tooltips']) != TOOLTIPS:
        raise ValueError('v0.114 tooltip drift')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    if any(index.get((r['asset'], r['pointer'])) != r for r in rows):
        raise ValueError('v0.114 catalog drift')
    assets = {a for a, _ in build.V113_FURNITURE_FIELDS} | {r['asset'] for r in rows}
    if assets != set(manifest['tooltips']):
        raise ValueError('v0.114 tooltip scope drift')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v114_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if any(manifest['source_' + k] != pin[k] for k in ('commit', 'repository', 'declared_version')):
        raise ValueError('v0.114 source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'))
    validate_source(manifest['translations'], source)
    for asset, (rarity, slots) in manifest['tooltips'].items():
        data = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
        if (data.get('rarity'), data.get('slotCount')) != (rarity, slots) or 'tooltipFields' in data:
            raise ValueError('Tooltip source mismatch: ' + asset)
        result = build.simulate(data, [build.tooltip_batch(asset)])
        fields = result.pop('tooltipFields')
        if result != data or (slots is not None and fields.get('slotCountLabel') != f'{slots} yuva'):
            raise ValueError('Tooltip simulation failed: ' + asset)
    print('v0.114 source gate PASS: 10 fields, 270 tooltips')


if __name__ == '__main__':
    main()
