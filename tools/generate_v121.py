"""Check the dialog, quest, pet and interactive reader inventory against FU."""
import argparse
from collections import Counter
from pathlib import Path

import build_validate as build
from generate_v118 import TOOLS, check_catalog
from plan_translation import read, digest
from write_build_evidence import verify_source


def verify_batch(manifest, catalog, source):
    if digest(manifest) != build.V121_SHA256:
        raise ValueError('v0.121 inventory drift')
    rows = manifest['translations']
    if len(rows) != 3003 or len({(r['asset'], r['pointer']) for r in rows}) != len(rows):
        raise ValueError('Incomplete v0.121 inventory')
    check_catalog(manifest, catalog, source)
    # Numerical indexes are final game paths. Appending may never use a
    # wildcard translation or replace a neighboring base-game field.
    paths = {(r['asset'], r['pointer']) for r in rows}
    for asset, offsets in manifest['append_offsets'].items():
        ops = build.parse_jsonc((source / (asset + '.patch')).read_text(encoding='utf-8-sig'))
        counts = Counter(op['path'][:-2] for op in build.source_patch_operations(ops, asset)
                         if op['op'] == 'add' and op['path'].endswith('/-'))
        for parent, start in offsets.items():
            if not counts[parent]:
                raise ValueError('Missing additions in ' + asset)
            for index in range(start, start + counts[parent]):
                base = f'{parent}/{index}'
                if not any(a == asset and p in (base, base + '/name', base + '/1/name') for a, p in paths):
                    raise ValueError('Missing appended text in ' + asset + base)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    verify_batch(read(TOOLS / 'v121_translations.json'), read(TOOLS / 'ceviriler.json'), source)
    print('v0.121 source gate PASS')
