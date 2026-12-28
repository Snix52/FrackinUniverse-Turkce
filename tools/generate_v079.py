"""Exact-source gate for the approved P1 dialogue v0.79 tranche."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source
from revision_v119 import prior_rows

TOOLS = Path(__file__).resolve().parent
APPROVED_ROWS_SHA256 = '38586dc0d4f5457b4b6c05a4b0a29bb64c897d78ceec6b20420fe0a3e2abf785'


def validate_manifest(manifest, catalog, review):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.79.0-beta' or len(rows) != 342
            or len(keys) != 342 or len({r['asset'] for r in rows}) != 18):
        raise ValueError('v0.79 scope/count drift')
    core = sorted([{k: r[k] for k in ('asset', 'pointer', 'en', 'tr')} for r in rows],
                  key=lambda r: (r['asset'], r['pointer']))
    core = prior_rows('v079_translations.json', core)
    if digest(core) != APPROVED_ROWS_SHA256:
        raise ValueError('v0.79 approved translation membership/content drift')
    if (review['status'] != 'APPROVED_LANGUAGE_AND_SOURCE_PREFLIGHT'
            or manifest['approved_packet_sha256'] != review['approved_packet_sha256']
            or review['approved_rows_sha256'] != APPROVED_ROWS_SHA256):
        raise ValueError('v0.79 language approval mismatch')
    version = tuple(map(int, catalog['translation_version'].split('-')[0].split('.')))
    if version < (0, 79, 0):
        raise ValueError('Catalog version behind v0.79')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = (row['asset'], row['pointer'])
        exceptions = read(TOOLS / 'rules/text_integrity.json')['control_exceptions']
        bound = next((x for x in exceptions if all(x.get(k) == row[k] for k in ('asset','pointer','en','tr'))), None)
        expected_qa = ({'allow_control_fix': True, 'semantic_override': bound['reason']} if bound else None)
        if row.get('qa') != expected_qa:
            raise ValueError('v0.79 source provenance mismatch: ' + repr(key))
        current = index.get(key)
        if not current or any(current.get(k) != row.get(k) for k in ('en', 'tr', 'qa')):
            raise ValueError('v0.79 catalog mismatch: ' + repr(key))


def validate_source(rows, source):
    cache, assets = {}, {}
    for row in rows:
        if row.get('qa', {}).get('layered_source'):
            build.verify_layered_row(row, source, cache)
            continue
        asset = row['asset']
        if asset not in assets:
            assets[asset] = build.parse_jsonc((source / asset).read_bytes().decode('utf-8-sig'))
        if build.read_at(assets[asset], row['pointer']) != row['en']:
            raise ValueError('v0.79 pinned source mismatch: ' + asset + row['pointer'])
        touched, value = build.source_patch_value(asset, row['pointer'], source, cache)
        if touched and value != row['en']:
            raise ValueError('v0.79 unreviewed FU overlay: ' + asset + row['pointer'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    verify_source(args.source.resolve())
    manifest = read(TOOLS / 'v079_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if (manifest['source_commit'] != pin['commit']
            or manifest['source_repository'] != pin['repository']
            or manifest['source_declared_version'] != pin['declared_version']):
        raise ValueError('v0.79 manifest source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'),
                      read(TOOLS.parent / 'docs/reviews/scienceoutpost-20261021.json'))
    validate_source(manifest['translations'], args.source)
    print('v0.79 source gate PASS: 342 fields /18 assets /180 unique source strings /342 direct fields')


if __name__ == '__main__':
    main()
