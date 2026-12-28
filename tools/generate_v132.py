"""Apply reviewed wording changes without rewriting earlier signed releases."""
import argparse
import json
import re
from pathlib import Path

from item_references import check_references, check_targets
from production_cards import _read_pinned, reviewed_production_patches
from qa_integrity import COLOR, CONTROL, Terminology, validate_format, validate_translation_memory
from rule_data import TOOLS, protected_category
from write_build_evidence import verify_source

VERSION = '0.132.0-beta'
MANIFEST = 'v132_translations.json'
SPECIAL = re.compile(r'https?://\S+|\[\(pause\)\d+\]|\n|\t|%|\$\w+|\{\w+\}')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validate_changes(changes, tools=TOOLS):
    policy = read(tools / 'rules/text_integrity.json')
    terms = Terminology(read(tools / 'locked_terms.json'))
    seen = set()
    for r in changes:
        key = r['asset'], r['pointer']
        old, new = r['previous'], r['tr']
        if (key in seen or old == new or r['en'] == new or protected_category(key[1], r['en'])
                or any(rx.findall(old) != rx.findall(new) for rx in (CONTROL, COLOR, SPECIAL))):
            raise ValueError('Invalid editorial change: ' + repr(key))
        validate_format(r, policy)
        terms.validate(r)
        seen.add(key)


def apply_edits(rows, changes):
    """A review is valid for one specific source AND one specific translation."""
    pending = {(r['asset'], r['pointer']): r for r in changes}
    result = []
    for row in rows:
        key = row['asset'], row['pointer']
        change = pending.pop(key, None)
        if change is not None:
            if (row['en'], row['tr']) != (change['en'], change['previous']):
                raise ValueError('Stale editorial change: ' + repr(key))
            row = dict(row, tr=change['tr'])
        result.append(row)
    if pending:
        raise ValueError('Missing editorial target: ' + repr(next(iter(pending))))
    return result


def reviewed_catalog(ledger, tools=TOOLS):
    data = _read_pinned(tools, MANIFEST)
    if (data['translation_version'] != VERSION or data['translations']
            or any(data[k] != ledger[k] for k in ('source_commit', 'source_declared_version', 'source_repository'))):
        raise ValueError('Unexpected editorial source or version')
    validate_changes(data['edits'] + data['shared'], tools)
    effective = apply_edits(ledger['translations'], data['edits'])
    validate_translation_memory(effective, read(tools / 'translation_memory_exceptions.json'))
    check_references(effective)
    return effective, data


def validate(source):
    from build_validate import parse_jsonc
    ledger = read(TOOLS / 'ceviriler.json')
    rows, data = reviewed_catalog(ledger)
    check_targets(source, parse_jsonc, rows)
    reviewed_production_patches(TOOLS)
    return len(data['edits']) + len(data['shared'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    print('v0.132 editorial checks PASS', validate(directory))
