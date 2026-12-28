"""Validate the shared labels rendered by Starbound on FU screens."""
import argparse
from pathlib import Path

from build_validate import parse_jsonc
from plan_translation import read
from production_cards import CATEGORIES, _read_pinned, shared_display_batches
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
CATEGORIES_FILE = 'items/categories.config'


def validate(source):
    manifest = _read_pinned(TOOLS, 'v125_translations.json')
    catalog = read(TOOLS / 'ceviriler.json')
    display = manifest['display']
    if (manifest['translation_version'] != '0.125.0-beta'
            or manifest['source_commit'] != catalog['source_commit']
            or sum(len(d) for d in display.values()) != 151):
        raise ValueError('Unexpected v0.125 inventory')
    # Guarded display extensions are separate from FU's own translation count.
    shared_display_batches(manifest)
    seen = {(row['asset'], row['pointer']) for row in catalog['translations']}
    for asset, fields in display.items():
        if (source / asset).exists() or any((asset, path) in seen for path in fields):
            raise ValueError('Overlapping shared asset: ' + asset)
        if asset == CATEGORIES_FILE:
            continue
        patch = source / (asset + '.patch')
        if patch.exists():
            for op in parse_jsonc(patch.read_text(encoding='utf-8-sig')):
                for edit in op if isinstance(op, list) else [op]:
                    path = edit['path']
                    if edit['op'] != 'test' and any(k == path or k.startswith(path + '/') for k in fields):
                        raise ValueError('FU overrides ' + asset + path)
    patches = parse_jsonc((source / (CATEGORIES_FILE + '.patch')).read_text(encoding='utf-8-sig'))
    values = [op for group in patches for op in group if op['op'] == 'add']
    if {x['path'][8:] for x in values} & set(CATEGORIES):
        raise ValueError('FU has introduced a fallback label')
    overlaps = [(o['path'], o['value']) for o in values if o['path'] in display[CATEGORIES_FILE]]
    if overlaps != [('/labels/mininglaser', '^#e43774;Upgradeable Tool^reset;'),
                    ('/labels/mininglaser', 'Mining Laser')]:
        raise ValueError('FU mining laser variants changed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    validate(directory)
    print('v0.125 shared UI source gate PASS')
