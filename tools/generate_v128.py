"""Check stock farm, quest and crafting labels against the pinned FU source."""
import argparse
import re
from pathlib import Path

from build_validate import parse_jsonc, read_at
from plan_translation import read
from production_cards import _read_pinned, shared_display_batches, upgrade_caption
from qa_integrity import Terminology, validate_format
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent


def validate(source):
    data = _read_pinned(TOOLS, 'v128_translations.json')
    catalog = read(TOOLS / 'ceviriler.json')
    if data['translation_version'] != '0.128.0-beta' or data['source_commit'] != catalog['source_commit']:
        raise ValueError('Unexpected v0.128 source')
    existing = {(r['asset'], r['pointer']) for r in catalog['translations']}
    for version in (125, 126, 127):
        display = _read_pinned(TOOLS, f'v{version}_translations.json')['display']
        existing.update((a, p) for a, fields in display.items() for p in fields)
    shared_display_batches(data)
    terms = Terminology(read(TOOLS / 'locked_terms.json'))
    rules = read(TOOLS / 'rules/text_integrity.json')
    for asset, fields in data['display'].items():
        if (source / asset).is_file():
            document = parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
            for pointer, pair in fields.items():
                if (not asset.startswith('interface/windowconfig/') or
                        pointer not in ('/paneLayout/windowtitle/title', '/paneLayout/windowtitle/subtitle')
                        or read_at(document, pointer) != pair['en']):
                    raise ValueError('Changed FU window source: ' + asset + pointer)
        patch = source / (asset + '.patch')
        if patch.is_file():
            for batch in parse_jsonc(patch.read_text(encoding='utf-8-sig')):
                for op in batch if isinstance(batch, list) else [batch]:
                    if op['op'] != 'test' and op['path'] in fields:
                        raise ValueError('Changed FU field: ' + asset + op['path'])
        for pointer, pair in fields.items():
            if pair['en'] == pair['tr'] or (asset, pointer) in existing:
                raise ValueError('Untranslated or duplicate text: ' + asset + pointer)
            row = dict(asset=asset, pointer=pointer, **pair)
            terms.validate(row)
            validate_format(row, rules)
    for asset in data['upgradeButtons']:
        if not re.fullmatch(r'interface/windowconfig/[a-z0-9_]+\.config', asset):
            raise ValueError('Unexpected upgrade window: ' + asset)
        path = source / asset
        if path.is_file():
            btn = parse_jsonc(path.read_text(encoding='utf-8-sig'))['paneLayout']['btnUpgrade']
            for op in upgrade_caption():
                key = op['path'].split('/')[-1]
                if op['op'] == 'test' and (key in btn if op.get('inverse') else btn.get(key) != op['value']):
                    raise ValueError('Changed FU button: ' + asset + op['path'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    validate(directory)
    print('v0.128 shared display fields PASS')
