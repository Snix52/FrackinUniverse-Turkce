"""Check the v0.113 furniture inventory, translations and pinned FU fields."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source
from reviewed_text import restore_review_copy

TOOLS = Path(__file__).resolve().parent
REVIEW = 'docs/reviews/furniture-20261213.json'
ROWS_SHA256 = '76ba9f8dd71714f9f7494e530a6d7bbfd3183165bda4e17101b582f0bcd1836a'
PACKETS_SHA256 = '6b466ef4cf0b8581bde716f86619431aeac2453db3ae8addc9a5d46a5035afe8'


def validate_manifest(manifest, catalog, review):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.113.0-beta' or len(rows) != 2394
            or len(keys) != 2394 or len({r['asset'] for r in rows}) != 266):
        raise ValueError('v0.113 scope/count drift')
    core = sorted(({k: r[k] for k in ('asset', 'pointer', 'en', 'tr')} for r in rows),
                  key=lambda r: (r['asset'], r['pointer']))
    restore_review_copy('113', core)
    # Verify the exact Floran revision, then recover the previously
    # reviewed packet and check its original digest without changing it.
    revision = read(TOOLS.parent / 'docs/reviews/v115-floran-113.json')
    if digest(core) == revision['rows_sha256'] == 'a3cf566ad00f276b0539910f12b50b82a5bda238202a43ee4ec2368f17b2210d':
        lookup = {(r['asset'], r['pointer']): r for r in core}
        for asset, pointer, before, after in revision['changes']:
            current = lookup[(asset, pointer)]
            if current['tr'] != after:
                raise ValueError('Unexpected Floran revision')
            current['tr'] = before
    if digest(core) != ROWS_SHA256 or any('qa' in row for row in rows):
        raise ValueError('v0.113 field or translation drift')
    if (manifest['language_review'] != REVIEW or review['rows_sha256'] != ROWS_SHA256
            or manifest['packets_sha256'] != PACKETS_SHA256
            or digest(review['families']) != PACKETS_SHA256
            or review['packets_sha256'] != PACKETS_SHA256):
        raise ValueError('v0.113 review mismatch')
    if tuple(map(int, catalog['translation_version'].split('-')[0].split('.'))) < (0, 113, 0):
        raise ValueError('Catalog version behind v0.113')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = (row['asset'], row['pointer'])
        if index.get(key) != row:
            raise ValueError('v0.113 catalog mismatch: ' + repr(key))


def validate_source(rows, source):
    cache, assets = {}, {}
    for row in rows:
        asset, pointer = row['asset'], row['pointer']
        if asset not in assets:
            assets[asset] = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
        actual = build.read_at(assets[asset], pointer)
        touched, value = build.source_patch_value(asset, pointer, source, cache)
        if actual != row['en'] or (touched and value != row['en']):
            raise ValueError('v0.113 pinned source mismatch: ' + asset + pointer)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v113_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if any(manifest['source_' + key] != pin[key] for key in ('commit', 'repository', 'declared_version')):
        raise ValueError('v0.113 manifest source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'), read(TOOLS.parent / REVIEW))
    validate_source(manifest['translations'], source)
    print('v0.113 source gate PASS: 2394 fields, 266 objects')


if __name__ == '__main__':
    main()
