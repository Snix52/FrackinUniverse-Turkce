"""Check the shared Starbound objects used in biomes and farms."""
import argparse
from pathlib import Path

import qa_integrity as qa
from build_validate import parse_jsonc
from plan_translation import read
from production_cards import _read_pinned, shared_display_batches
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
SPECIES = ('apex', 'avian', 'floran', 'glitch', 'human', 'hylotl', 'novakid')


def validate(source):
    shared = _read_pinned(TOOLS, 'v126_translations.json')
    cards = _read_pinned(TOOLS, 'production_text.json')
    catalog = read(TOOLS / 'ceviriler.json')
    display = shared['display']
    if (shared['translation_version'] != '0.126.0-beta'
            or shared['source_commit'] != catalog['source_commit']
            or len(display) != 87 or sum(map(len, display.values())) != 710
            or set(shared['cards']) != set(display) - set(cards)):
        raise ValueError('Unexpected v0.126 inventory')
    shared_display_batches(shared)
    biome = (source / 'biomes/surface/moon_shadow.biome').read_text(encoding='utf-8-sig')
    if '"shadowchimes"' not in biome:
        raise ValueError('Shadow Moon chime reference changed')
    terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
    rules = read(TOOLS / 'rules/text_integrity.json')
    catalog_fields = {(r['asset'], r['pointer']) for r in catalog['translations']}
    for asset, fields in display.items():
        if (not asset.startswith('objects/') or not asset.endswith('.object')
                or '..' in Path(asset).parts or '\\' in asset or any((asset, p) in catalog_fields for p in fields)
                or (source / asset).exists()):
            raise ValueError('Unsafe or overlapping shared object: ' + asset)
        expected = {'/' + name + 'Description' for name in SPECIES}
        # Vanilla has no Novakid line for this specific vase. Keep its fallback.
        if asset.endswith('/shadowurnsmall2.object'):
            expected.remove('/novakidDescription')
        expected.update(('/shortdescription', '/description'))
        # FU patches seed properties, and adds a Slime line to both Automato variants.
        # Accept only the reviewed source edits at our own text paths.
        patch = source / (asset + '.patch')
        if '/automato/' in asset:
            expected.add('/slimepersonDescription')
        touched = {}
        if patch.is_file():
            for batch in parse_jsonc(patch.read_text(encoding='utf-8-sig')):
                for edit in batch if isinstance(batch, list) else [batch]:
                    if edit['op'] != 'test' and edit['path'] in expected:
                        touched[edit['path']] = edit.get('value')
        allowed = {p: t['en'] for p, t in fields.items() if p == '/slimepersonDescription'}
        if touched != allowed:
            raise ValueError('FU object text changed: ' + asset)
        previous = cards.get(asset, {}).get('text', {})
        if set(fields) & set(previous) or set(fields) | set(previous) != expected:
            raise ValueError('Unexpected or missing object field: ' + asset)
        for path, pair in fields.items():
            row = dict(asset=asset, pointer=path, **pair)
            if pair['en'] == pair['tr']:
                raise ValueError('Untranslated object field: ' + asset + path)
            qa.validate_format(row, rules)
            terms.validate(row)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    validate(directory)
    print('v0.126 shared object source gate PASS')
