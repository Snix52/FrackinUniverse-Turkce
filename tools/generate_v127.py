"""Keep the stock human bunker texts independent from FU-specific asset edits."""
import argparse
from pathlib import Path

import qa_integrity as qa
from build_validate import parse_jsonc
from plan_translation import read
from production_cards import _read_pinned, shared_display_batches
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
SPECIES = ('apex', 'avian', 'floran', 'glitch', 'human', 'hylotl', 'novakid')
FIELDS = {'/description', '/shortdescription'} | {'/' + s + 'Description' for s in SPECIES}


def validate(source):
    shared = _read_pinned(TOOLS, 'v127_translations.json')
    catalog = read(TOOLS / 'ceviriler.json')
    display = shared['display']
    if (shared['translation_version'] != '0.127.0-beta'
            or shared['source_commit'] != catalog['source_commit']
            or len(display) != 37 or set(shared['cards']) != set(display)):
        raise ValueError('Unexpected v0.127 inventory')
    shared_display_batches(shared)
    # The recovery data must describe exactly the current FU additions.
    from location_compat import ASSET, quest_extensions
    quest_extensions(TOOLS)
    found = {}
    for op in parse_jsonc((source / (ASSET + '.patch')).read_text(encoding='utf-8-sig')):
        if op['op'] != 'add':
            raise ValueError('Changed quest location operation')
        fields = op['value']
        if 'name' in fields:
            found[op['path']] = fields
        else:
            found.update({op['path'] + '/' + k: v for k, v in fields.items()})
    expected = {p: {k: v for k, v in obj.items() if k != 'name'} for p, obj in found.items()}
    if expected != read(TOOLS / 'location_fields.json')['fu_fields']:
        raise ValueError('FU quest location properties changed')
    taken = set(_read_pinned(TOOLS, 'production_text.json'))
    taken.update(_read_pinned(TOOLS, 'v126_translations.json')['display'])
    existing = {(r['asset'], r['pointer']) for r in catalog['translations']}
    rules = read(TOOLS / 'rules/text_integrity.json')
    terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
    for asset, texts in display.items():
        name = Path(asset).stem
        if (not name.startswith('bunker') or not name.isalnum()
                or asset != f'objects/human/{name}/{name}.object'
                or set(texts) != FIELDS or asset in taken or (source / asset).exists()):
            raise ValueError('Invalid or overlapping bunker asset: ' + asset)
        # FU changes storage categories and adds its own Slime inspections.
        patch = source / (asset + '.patch')
        if patch.exists():
            for group in parse_jsonc(patch.read_text(encoding='utf-8-sig')):
                for op in group if isinstance(group, list) else [group]:
                    if op['op'] != 'test' and op['path'] in FIELDS:
                        raise ValueError('FU now supplies ' + asset + op['path'])
        for pointer, pair in texts.items():
            if pair['en'] == pair['tr'] or (asset, pointer) in existing:
                raise ValueError('Repeated or untranslated text: ' + asset + pointer)
            row = dict(asset=asset, pointer=pointer, **pair)
            qa.validate_format(row, rules)
            terms.validate(row)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    validate(directory)
    print('v0.127 shared bunker objects PASS')
