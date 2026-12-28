"""Verify FU script inventory and Turkish player-facing labels against the pinned checkout."""
import argparse
import hashlib
from pathlib import Path

import build_validate as build
from generate_v118 import TOOLS, check_catalog
from plan_translation import digest, read
from qa_raw import verify_source_blob
from write_build_evidence import verify_source


def verify_batch(source):
    manifest = read(TOOLS / 'v122_translations.json')
    if manifest['translation_version'] != '0.122.0-beta' or digest(manifest) != build.V122_SHA256:
        raise ValueError('v0.122 inventory drift')
    check_catalog(manifest, read(TOOLS / 'ceviriler.json'), source)
    paths = sorted(p.relative_to(source).as_posix() for p in source.rglob('*.lua'))
    if manifest['lua_sources'] != paths:
        raise ValueError('FU Lua inventory changed')
    layers = [read(TOOLS / name)['assets']
              for name in ('raw_text_translations.json', 'raw_runtime_overrides.json')]
    for asset, expected in manifest['lua_outputs'].items():
        if asset in paths:
            text = (source / asset).read_text(encoding='utf-8-sig')
            for layer in layers:
                for spec in layer:
                    if spec['asset'] != asset:
                        continue
                    verify_source_blob(spec, source / asset)
                    for edit in spec['replacements']:
                        if text.count(edit['old']) != edit['expected_count']:
                            raise ValueError('Source mismatch in ' + asset)
                        text = text.replace(edit['old'], edit['new'])
            if text != (TOOLS / 'raw_overrides' / asset).read_text(encoding='utf-8'):
                raise ValueError('Script differs from manifest in ' + asset)
        elif asset == 'scripts/fu_tr_sapling.lua':
            text = (TOOLS / 'custom_assets' / asset).read_text(encoding='utf-8')
        else:
            raise ValueError('Unknown Lua source ' + asset)
        if hashlib.sha256(text.encode('utf-8')).hexdigest() != expected:
            raise ValueError('Unreviewed Lua changes in ' + asset)
    docs = {}
    for row in manifest['retained']:
        asset = row['asset']
        if asset not in docs:
            docs[asset] = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
        if build.read_at(docs[asset], row['pointer']) != row['en']:
            raise ValueError('Retained name changed: ' + asset + row['pointer'])
    for asset, pointer in build.V122_FIELDS:
        if pointer.endswith('Description') and asset.endswith('.object'):
            raise ValueError('Inspection text outside this batch: ' + asset)
        if pointer == '/deed/grumbleText/enclosedArea':
            doc = build.parse_jsonc((source / asset).read_text(encoding='utf-8-sig'))
            if doc['deed']['tagCriteria'] != {'light': 1, 'door': 1, 'bed': 1}:
                raise ValueError('Crew room requirements changed for ' + asset)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    verify_batch(source)
    print('v0.122 source gate PASS')
