"""Exact-source gate for the approved P1 dialogue v0.80 tranche."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source
from reviewed_text import restore_review_copy

TOOLS = Path(__file__).resolve().parent
APPROVED_ROWS_SHA256 = 'fd0037a0baf0a4b50b66480e3fc1d192a368f2fa1f18ea95f2b74591f18771c5'


def validate_manifest(manifest, catalog, review):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.80.0-beta' or len(rows) != 350
            or len(keys) != 350 or len({r['asset'] for r in rows}) != 11):
        raise ValueError('v0.80 scope/count drift')
    core = sorted([{k: r[k] for k in ('asset', 'pointer', 'en', 'tr')} for r in rows],
                  key=lambda r: (r['asset'], r['pointer']))
    # Restore the exact X'ian item-name correction before older review layers.
    gear = read(TOOLS.parent / 'docs/reviews/v116-radio-080.json')
    if digest(gear) != '21f7062f5b2ac5d722b0ac92ed9d9114f151a438593071f7aa4e2e8cd938b662' or digest(core) != gear['rows_sha256']:
        raise ValueError('v0.80 approved translation membership/content drift')
    for asset, pointer, before, after in gear['changes']:
        current = next(r for r in core if (r['asset'], r['pointer']) == (asset, pointer))
        if current['tr'] != after:
            raise ValueError('Unexpected Xian radio revision')
        current['tr'] = before
    restore_review_copy('080', core)
    # Verify the exact terminology revision, then recover the previously
    # reviewed packet and check its original digest without changing it.
    revision = read(TOOLS.parent / 'docs/reviews/v115-radio-080.json')
    if digest(core) == revision['rows_sha256'] == '5ebedb68592cfa21a0450c2a5340d1415e550b1a142fb839b524da3989a1fd46':
        lookup = {(r['asset'], r['pointer']): r for r in core}
        for asset, pointer, before, after in revision['changes']:
            current = lookup[(asset, pointer)]
            if current['tr'] != after:
                raise ValueError('Unexpected radio term revision')
            current['tr'] = before
    if digest(core) != APPROVED_ROWS_SHA256:
        raise ValueError('v0.80 approved translation membership/content drift')
    if (review['status'] != 'APPROVED_LANGUAGE_AND_SOURCE_PREFLIGHT'
            or manifest['approved_packet_sha256'] != review['approved_packet_sha256']
            or review['approved_rows_sha256'] != APPROVED_ROWS_SHA256):
        raise ValueError('v0.80 language approval mismatch')
    version = tuple(map(int, catalog['translation_version'].split('-')[0].split('.')))
    if version < (0, 80, 0):
        raise ValueError('Catalog version behind v0.80')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = (row['asset'], row['pointer'])
        exceptions = read(TOOLS / 'rules/text_integrity.json')['control_exceptions']
        bound = next((x for x in exceptions if all(x.get(k) == row[k] for k in ('asset','pointer','en','tr'))), None)
        expected_qa = {}
        if row['asset'] == 'radiomessages/exploration.radiomessages':
            expected_qa.update(layered_source=True, source_patch=row['asset'] + '.patch')
        if bound:
            expected_qa.update(allow_control_fix=True, semantic_override=bound['reason'])
        expected_qa = expected_qa or None
        if row.get('qa') != expected_qa:
            raise ValueError('v0.80 source provenance mismatch: ' + repr(key))
        current = index.get(key)
        if not current or any(current.get(k) != row.get(k) for k in ('en', 'tr', 'qa')):
            raise ValueError('v0.80 catalog mismatch: ' + repr(key))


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
            raise ValueError('v0.80 pinned source mismatch: ' + asset + row['pointer'])
        touched, value = build.source_patch_value(asset, row['pointer'], source, cache)
        if touched and value != row['en']:
            raise ValueError('v0.80 unreviewed FU overlay: ' + asset + row['pointer'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    verify_source(args.source.resolve())
    manifest = read(TOOLS / 'v080_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if (manifest['source_commit'] != pin['commit']
            or manifest['source_repository'] != pin['repository']
            or manifest['source_declared_version'] != pin['declared_version']):
        raise ValueError('v0.80 manifest source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'),
                      read(TOOLS.parent / 'docs/reviews/radio1-20261022.json'))
    validate_source(manifest['translations'], args.source)
    print('v0.80 source gate PASS: 350 fields /11 assets /247 unique source strings /305 direct /45 FU patch fields')


if __name__ == '__main__':
    main()
