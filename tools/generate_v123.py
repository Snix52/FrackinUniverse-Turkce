"""Verify species-specific inspection lines against the pinned FU objects and patches."""
import argparse
import re
from pathlib import Path

import build_validate as build
from generate_v118 import TOOLS, check_catalog
from plan_translation import digest, read
from write_build_evidence import verify_source


def check_inventory(rows):
    fields = set()
    species = set()
    for row in rows:
        asset, pointer = row['asset'], row['pointer']
        match = re.fullmatch(r'/(?:upgradeStages/\d+/itemSpawnParameters/)?(\w+)Description', pointer)
        if not (asset.startswith('objects/') and asset.endswith('.object') and match):
            raise ValueError('Not an inspection field: ' + asset + pointer)
        if (asset, pointer) in fields:
            raise ValueError('Duplicate inspection: ' + asset + pointer)
        if not row['tr'].strip() or row['en'].strip() == row['tr'].strip():
            raise ValueError('Missing inspection translation: ' + asset + pointer)
        fields.add((asset, pointer))
        species.add(match[1])
    if (len(fields), len({a for a, _ in fields}), len(species)) != (8651, 1556, 55):
        raise ValueError('Incomplete inspection inventory')


def verify_batch(source):
    manifest = read(TOOLS / 'v123_translations.json')
    if manifest['translation_version'] != '0.123.0-beta' or digest(manifest) != build.V123_SHA256:
        raise ValueError('v0.123 inventory drift')
    check_inventory(manifest['translations'])
    check_catalog(manifest, read(TOOLS / 'ceviriler.json'), source)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    verify_batch(source)
    print('v0.123 source gate PASS')
