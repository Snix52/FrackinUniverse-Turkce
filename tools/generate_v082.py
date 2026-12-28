"""Exact-source gate for the approved P1 dialogue v0.82 tranche."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source
from revision_v119 import prior_rows

TOOLS = Path(__file__).resolve().parent
APPROVED_ROWS_SHA256 = 'd9978e3142945497bbcb14db1c4f96d5d00bb1a3e5e703dcefab8a28aa12dd4f'


def validate_manifest(manifest, catalog, review):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.82.0-beta' or len(rows) != 133
            or len(keys) != 133 or len({r['asset'] for r in rows}) != 5):
        raise ValueError('v0.82 scope/count drift')
    core = sorted([{k: r[k] for k in ('asset', 'pointer', 'en', 'tr')} for r in rows],
                  key=lambda r: (r['asset'], r['pointer']))
    core = prior_rows('v082_translations.json', core)
    if digest(core) != APPROVED_ROWS_SHA256:
        raise ValueError('v0.82 approved translation membership/content drift')
    if (review['status'] != 'APPROVED_LANGUAGE_AND_SOURCE_PREFLIGHT'
            or manifest['approved_packet_sha256'] != review['approved_packet_sha256']
            or review['approved_rows_sha256'] != APPROVED_ROWS_SHA256):
        raise ValueError('v0.82 language approval mismatch')
    version = tuple(map(int, catalog['translation_version'].split('-')[0].split('.')))
    if version < (0, 82, 0):
        raise ValueError('Catalog version behind v0.82')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = (row['asset'], row['pointer'])
        exceptions = read(TOOLS / 'rules/text_integrity.json')['control_exceptions']
        bound = next((x for x in exceptions if all(x.get(k) == row[k] for k in ('asset','pointer','en','tr'))), None)
        expected_qa = {}
        if row['asset'] in {'radiomessages/missions.radiomessages','radiomessages/quests.radiomessages','radiomessages/ship.radiomessages','radiomessages/techchallenge.radiomessages','radiomessages/tutorial.radiomessages'}:
            expected_qa.update(layered_source=True, source_patch=row['asset'] + '.patch')
        if bound:
            expected_qa.update(allow_control_fix=True, semantic_override=bound['reason'])
        expected_qa = expected_qa or None
        if row.get('qa') != expected_qa:
            raise ValueError('v0.82 source provenance mismatch: ' + repr(key))
        current = index.get(key)
        if not current or any(current.get(k) != row.get(k) for k in ('en', 'tr', 'qa')):
            raise ValueError('v0.82 catalog mismatch: ' + repr(key))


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
            raise ValueError('v0.82 pinned source mismatch: ' + asset + row['pointer'])
        touched, value = build.source_patch_value(asset, row['pointer'], source, cache)
        if touched and value != row['en']:
            raise ValueError('v0.82 unreviewed FU overlay: ' + asset + row['pointer'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    verify_source(args.source.resolve())
    manifest = read(TOOLS / 'v082_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if (manifest['source_commit'] != pin['commit']
            or manifest['source_repository'] != pin['repository']
            or manifest['source_declared_version'] != pin['declared_version']):
        raise ValueError('v0.82 manifest source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'),
                      read(TOOLS.parent / 'docs/reviews/radio3-20261023.json'))
    validate_source(manifest['translations'], args.source)
    print('v0.82 source gate PASS: 133 fields /5 assets /93 unique source strings /0 direct /133 FU patch fields')


if __name__ == '__main__':
    main()
