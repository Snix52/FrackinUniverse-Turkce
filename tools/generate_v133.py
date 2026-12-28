"""Validate inventory identity across quest text, research, radio and workbench tiers."""
import argparse
import re
from collections import Counter
from pathlib import Path

from generate_v132 import SPECIAL, apply_edits, read, reviewed_catalog as previous_catalog
from item_references import check_gather_items, check_references, check_targets
from production_cards import _read_pinned, reviewed_production_patches
from qa_integrity import (COLOR, CONTROL, Terminology, bound_exception, validate_format,
                          validate_translation_memory)
from rule_data import TOOLS, protected_category
from write_build_evidence import verify_source

VERSION = '0.133.0-beta'
MANIFEST = 'v133_translations.json'
# The item emitting this radio event is solarishard, distinct from Lunari Crystal.
PICKUPS = {('radiomessages/fu_ore.radiomessages', '/pickupSolari/text', 'lunari crystal'): 'Lunari Parçası'}


def visible(value):
    return COLOR.sub('', value).strip()


def active_text(rows, data, tools=TOOLS):
    text = {(r['asset'].lower(), r['pointer']): r['tr'] for r in rows + data['shared']}
    for asset, fields in data['display'].items():
        for key, pair in fields.items():
            text[asset.lower(), key] = pair['tr']
    # Unmodified messages can be supplied by an older compatibility layer.
    patches = reviewed_production_patches(tools)
    required = {(a, key) for a, key, _, _ in data['references']}
    for tag in data['stages']:
        item, level = tag.rsplit('/', 1)
        required.add((data['inventory'][item][0], '/upgradeStages/' + level + '/itemSpawnParameters/shortdescription'))
    for asset, key in required:
        if (asset.lower(), key) in text:
            continue
        values = {batch[1]['value'] for batch in patches.get(asset + '.patch', [])
                  if isinstance(batch, list) and len(batch) == 2
                  and batch[1].get('path') == key and batch[1].get('op') == 'replace'
                  and isinstance(batch[1].get('value'), str)}
        if len(values) != 1:
            raise ValueError('Missing or ambiguous reference: ' + asset + key)
        text[asset.lower(), key] = values.pop()
    return text


def check_links(text, data):
    seen = set()
    for asset, path, item, stage in data['references']:
        link = asset, path, item, stage
        if link in seen:
            raise ValueError('Duplicate inventory link: ' + repr(link))
        seen.add(link)
        source, name = data['inventory'][item]
        if stage is not None:
            if type(stage) != int or stage < 0:
                raise ValueError('Invalid workbench tier: ' + repr(link))
            name = data['stages'][item + '/' + str(stage)]
            key = '/upgradeStages/' + str(stage) + '/itemSpawnParameters/shortdescription'
            if visible(text[source.lower(), key]) != name:
                raise ValueError('Workbench name mismatch: ' + repr(link))
        else:
            catalog = text.get((source.lower(), '/shortdescription'))
            if catalog is not None and visible(catalog) != name:
                raise ValueError('Item label mismatch: ' + repr(link))
        value = visible(text[asset.lower(), path])
        if not name or name not in value:
            raise ValueError(f'Inventory mismatch: {asset}{path} must contain {name!r} for {item}')
    return len(seen)


def reviewed_catalog(ledger, tools=TOOLS):
    rows, _ = previous_catalog(ledger, tools)
    data = _read_pinned(tools, MANIFEST)
    if (data['translation_version'] != VERSION or data['translations']
            or any(data[k] != ledger[k] for k in ('source_commit', 'source_declared_version', 'source_repository'))):
        raise ValueError('Unexpected inventory revision')
    changes = data['edits'] + data['shared']
    policy = read(tools / 'rules/text_integrity.json')
    dictionary = read(tools / 'locked_terms.json')
    memory = read(tools / 'translation_memory_exceptions.json')
    # Each exemption is pinned to an exact location, source, target and rationale.
    # Historical rules still validate the previous releases independently.
    for entry in data['format_reviews'] + data['term_reviews']:
        if not any(bound_exception(r, entry) for r in changes):
            raise ValueError('Unused or unbound inventory exception: ' + entry['asset'])
    for entry in data['format_reviews']:
        if entry['kind'] != 'signed':
            policy[entry['kind'] + '_exceptions'].append(entry)
    dictionary['context_exceptions'].extend(data['term_reviews'])
    memory['exceptions'].extend(data['memory_reviews'])
    terms = Terminology(dictionary)
    seen = set()
    for row in changes:
        key = row['asset'], row['pointer']
        old, new = row['previous'], row['tr']
        if (key in seen or old == new or new == row['en'] or protected_category(key[1], row['en'])
                or any(rx.findall(old) != rx.findall(new) for rx in (CONTROL, COLOR, SPECIAL))):
            raise ValueError('Invalid name revision: ' + repr(key))
        seen.add(key)
        validate_format(row, policy)
        terms.validate(row)
    for asset, fields in data['display'].items():
        if set(fields) != {'/shortdescription'}:
            raise ValueError('Only inventory names are allowed: ' + asset)
        pair = fields['/shortdescription']
        row = dict(asset=asset, pointer='/shortdescription', **pair)
        validate_format(row, policy)
        terms.validate(row)
    effective = apply_edits(rows, data['edits'])
    validate_translation_memory(effective, memory)
    check_references(effective, PICKUPS)
    check_links(active_text(effective, data, tools), data)
    return effective, data


def validate(source):
    from build_validate import parse_jsonc
    catalog = read(TOOLS / 'ceviriler.json')
    rows, data = reviewed_catalog(catalog)
    check_targets(source, parse_jsonc, rows)
    gather = check_gather_items(source, parse_jsonc, rows)
    text = active_text(rows, data)
    files = {a for a, k in text if a.startswith('zb/researchtree/') and k.startswith('/strings/research/')}
    paths = {r['asset'].lower(): r['asset'] for r in rows}
    costs = Counter()
    for key in files:
        for tree in parse_jsonc((source / paths[key]).read_text(encoding='utf-8-sig'))['researchTree'].values():
            for node in tree.values():
                for name, qty in node.get('price', []):
                    costs[name] += 1
    if set(costs) - data['inventory'].keys() or len(costs) != 239 or sum(costs.values()) != 911:
        raise ValueError('Unmapped research requirement')
    for key in ('money', 'essence', 'fuscienceresource', 'fumadnessresource', 'fugeneticmaterial', 'fuprecursorresource'):
        if text['zb/researchtree/data.config', '/strings/currencies/' + key] != data['inventory'][key][1]:
            raise ValueError('Currency and inventory names differ: ' + key)
    reviewed_production_patches(TOOLS)
    return {'requirements': sum(costs.values()), 'gather': gather, 'links': len(data['references'])}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    print('v0.133 inventory checks PASS', validate(directory))
