"""Check revised text, including guarded production overrides and Lua literals."""
import argparse
from pathlib import Path

import qa_integrity as qa
from generate_v118 import TOOLS, check_catalog
from plan_translation import digest, read
from production_cards import _read_pinned
from qa_raw import verify_source_blob
from write_build_evidence import verify_source

MANIFEST_SHA256 = '77a52b35b074cb78cf4f68af8a4c34ec38a220b0d014d2fad1f7961e67b285e2'


def check_revisions(manifest, source):
    if digest(manifest) != MANIFEST_SHA256:
        raise ValueError('v0.119 revision drift')
    check_catalog(manifest, read(TOOLS / 'ceviriler.json'), source)
    cards = _read_pinned(TOOLS, 'production_text.json')
    rules = read(TOOLS / 'rules/text_integrity.json')
    terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
    # Card sources can be vanilla or another language pack. Bind the
    # expected pre-translation value and replacement, not only the target.
    for r in manifest['production']:
        a, p = r['asset'], r['pointer']
        if cards[a]['text'][p] != [r['en'], r['tr']]:
            raise ValueError('Production override mismatch: ' + a + p)
        qa.validate_format(r, rules)
        terms.validate(r)

    raw = read(TOOLS / 'raw_text_translations.json')
    fields = qa.validate_raw(raw, rules, qa.validate_format)
    index = {(r['asset'], r['pointer']): r for r in fields}
    for r in manifest['raw']:
        if index.get((r['asset'], r['pointer'])) != r:
            raise ValueError('Lua text mismatch: ' + r['asset'] + r['pointer'])
    for spec in raw['assets']:
        verify_source_blob(spec, source / spec['asset'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    check_revisions(read(TOOLS / 'v119_translations.json'), source)
    print('v0.119 source gate PASS')


if __name__ == '__main__':
    main()
