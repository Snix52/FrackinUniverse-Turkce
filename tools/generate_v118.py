"""Check the v0.118 world inventory against the catalog and pinned FU assets."""
import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent


def check_catalog(manifest, catalog, source):
    if manifest['source_commit'] != catalog['source_commit']:
        raise ValueError('Source pin mismatch')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    cache, direct = {}, {}
    for row in manifest['translations']:
        a, p = row['asset'], row['pointer']
        if index.get((a, p)) != row:
            raise ValueError('Catalog mismatch: ' + a + p)
        if row.get('qa', {}).get('layered_source'):
            build.verify_layered_row(row, source, cache)
        else:
            if a not in direct:
                direct[a] = build.parse_jsonc((source / a).read_text(encoding='utf-8-sig'))
            touched, value = build.source_patch_value(a, p, source, cache)
            if build.read_at(direct[a], p) != row['en'] or (touched and value != row['en']):
                raise ValueError('FU source mismatch: ' + a + p)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v118_translations.json')
    if manifest['translation_version'] != '0.118.0-beta' or digest(manifest['translations']) != build.V118_SHA256:
        raise ValueError('v0.118 inventory drift')
    check_catalog(manifest, read(TOOLS / 'ceviriler.json'), source)
    print('v0.118 source gate PASS')


if __name__ == '__main__':
    main()
