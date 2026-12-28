"""Check fossil, material and food labels without changing gameplay data."""
import argparse
import re
from pathlib import Path

from build_validate import parse_jsonc, read_at
from plan_translation import read
from production_cards import _read_pinned, shared_display_batches
from qa_integrity import Terminology, validate_format
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent


def display_field(asset, path):
    if asset == 'items/rotting.config':
        return re.fullmatch(r'/rotTimeDescriptions/(1|3|5|9|11)/1', path)
    if asset == 'collections/fossils.collection':
        return path == '/title' or re.fullmatch(r'/collectables/\w+/(title|description)', path)
    if asset == 'interface/windowconfig/charcreation.config':
        return path == '/paneLayout/labelPortrait/value'
    if asset.startswith('items/fossils/') and asset.endswith('.item'):
        return re.fullmatch(r'/(completeSetDescriptions/)?(shortdescription|description)', path)
    if asset == 'tiles/mods/veingrowth.matmod':
        return path == '/Description'
    return (re.fullmatch(r'(items/materials/\w+\.matitem|tiles/(materials|platforms)/\w+\.material)', asset)
            and re.fullmatch(r'/(shortdescription|description|'
                             r'(apex|avian|floran|glitch|human|hylotl|novakid)[dD]escription)', path))


def validate(source):
    data = _read_pinned(TOOLS, 'v129_translations.json')
    catalog = read(TOOLS / 'ceviriler.json')
    if data['translation_version'] != '0.129.0-beta' or data['source_commit'] != catalog['source_commit']:
        raise ValueError('Unexpected v0.129 source')
    existing = {(r['asset'], r['pointer']) for r in catalog['translations']}
    for version in (125, 126, 127, 128):
        previous = _read_pinned(TOOLS, f'v{version}_translations.json')['display']
        existing.update((a, k) for a, rows in previous.items() for k in rows)
    for a, record in _read_pinned(TOOLS, 'production_text.json').items():
        existing.update((a, k) for k in record.get('text', {}))
    shared_display_batches(data)
    terms = Terminology(read(TOOLS / 'locked_terms.json'))
    rules = read(TOOLS / 'rules/text_integrity.json')
    for asset, fields in data['display'].items():
        path = source / asset
        if path.is_file():
            doc = parse_jsonc(path.read_text(encoding='utf-8-sig'))
            for pointer, pair in fields.items():
                if read_at(doc, pointer) != pair['en']:
                    raise ValueError('Unexpected FU text: ' + asset + pointer)
        patch = source / (asset + '.patch')
        if patch.is_file():
            for batch in parse_jsonc(patch.read_text(encoding='utf-8-sig')):
                for op in batch if isinstance(batch, list) else [batch]:
                    if op['op'] != 'test' and op['path'] in fields:
                        raise ValueError('Changed FU field: ' + asset + op['path'])
        for pointer, pair in fields.items():
            if (not display_field(asset, pointer) or (asset, pointer) in existing
                    or pair['en'] == pair['tr']):
                raise ValueError('Unexpected or duplicate text: ' + asset + pointer)
            row = dict(asset=asset, pointer=pointer, **pair)
            terms.validate(row)
            validate_format(row, rules)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    validate(directory)
    print('v0.129 shared display fields PASS')
