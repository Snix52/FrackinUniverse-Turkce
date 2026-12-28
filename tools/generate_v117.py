"""Validate the non-world text inventory and its links against pinned FU."""
import argparse
from pathlib import Path

import build_validate as build
import qa_integrity as qa
from item_references import check_gather_items, check_references, check_targets
from plan_translation import digest, read
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
IDENTIFIERS = '2fd6bdefc303178d41b23745fa981ed89808b2a6d1b6ee77c24cb701c1f9c217'
RETAINED = '1c5fcb679846ba40ada38d2b693ba3f8ec5b80331e00a62ac3eb095b1d9fe7d4'


def validate_manifest(manifest, catalog):
    rows = manifest['translations']
    identifiers = manifest['identifiers']
    retained = manifest['retained']
    inventory = rows + identifiers + retained
    keys = {(r['asset'], r['pointer']) for r in inventory}
    if (manifest['translation_version'] != '0.117.0-beta'
            or len(rows) != 2794 or len({r['asset'] for r in rows}) != 1406
            or len(keys) != len(inventory) or digest(rows) != build.V117_SHA256
            or digest(identifiers) != IDENTIFIERS or digest(retained) != RETAINED):
        raise ValueError('v0.117 inventory drift')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    # The spawner's display name now follows the translated Brain Ghast.
    ghast = ('spawners/madness/gene/madnessbrainbeast/madnessbrainbeast.object', '/shortdescription')
    for row in identifiers + retained:
        key = row['asset'], row['pointer']
        if key not in index:
            continue
        if key == ghast and row['en'] == 'Ghast' and index[key] == build.V124_FIELDS.get(key):
            continue
        raise ValueError('Reserved identifier or original text overwritten')
    for row in rows:
        key = row['asset'], row['pointer']
        if row['tr'] == row['en'] or index.get(key) != row:
            raise ValueError('v0.117 catalog mismatch: ' + repr(key))
    messages = [r['en'] for r in identifiers if r['asset'].startswith(('stats/', 'vehicles/'))
                and not r['pointer'].endswith('/property') and r['en'] != 'test']
    translated = {p for a, p in index if a.startswith('radiomessages/')}
    if (len(messages) != 440 or len(set(messages)) != 85
            or any('/' + key + '/text' not in translated for key in messages)):
        raise ValueError('Missing translated radio message')
    if ('items/categories.config', '/labels/fu_byosShipUnlock') not in index:
        raise ValueError('Missing BYOS category label')
    check_recipes(index)


def check_recipes(index):
    names = {build.COLOR.sub('', r['en']): build.COLOR.sub('', r['tr'])
             for (a, p), r in index.items()
             if a.startswith('items/') and p == '/shortdescription'}
    artifact = names['Elder Artifact']
    if artifact != 'Kadim Artefakt':
        raise ValueError('Elder Artifact must match crafting inventory')
    for (a, p), row in index.items():
        if not a.startswith('codex/elder/') or not p.startswith('/contentPages/'):
            continue
        text = row['tr'].casefold().replace('\u0307', '')
        for term in ('Elder Artifact', 'Elder Core', 'Elder Fragment', 'Elder Tome',
                     'Rune Wand', 'Blade Shard', 'Unknown Reactor', 'Nocxium Bar',
                     'Valtan Casing', 'Ancient Glyph', 'Celaeno Fragment', 'Trapezohedron',
                     'Engraved Device', 'Elder Bust', 'Unknown Technology'):
            if term.lower() in row['en'].lower() and names[term].casefold().replace('\u0307', '') not in text:
                raise ValueError('Recipe name mismatch: ' + a + p + ' ' + term)


def validate_source(manifest, source):
    cache, data = {}, {}
    for row in manifest['translations'] + manifest['identifiers'] + manifest['retained']:
        a, p = row['asset'], row['pointer']
        found, value = build.source_patch_value(a, p, source, cache)
        if not found:
            if a not in data:
                data[a] = build.parse_jsonc((source / a).read_text(encoding='utf-8-sig'))
            value = build.read_at(data[a], p)
        if not isinstance(value, str) or value.replace('\r\n', '\n') != row['en']:
            raise ValueError('Pinned text or reference mismatch: ' + a + p)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v117_translations.json')
    catalog = read(TOOLS / 'ceviriler.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if any(manifest['source_' + k] != pin[k] for k in ('commit', 'repository', 'declared_version')):
        raise ValueError('v0.117 manifest source pin drift')
    validate_manifest(manifest, catalog)
    validate_source(manifest, source)
    policy = read(TOOLS / 'rules/text_integrity.json')
    terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
    for row in manifest['translations']:
        qa.validate_format(row, policy)
        terms.validate(row)
    rows = catalog['translations']
    check_targets(source, build.parse_jsonc, rows)
    targets = check_gather_items(source, build.parse_jsonc, rows)
    refs = check_references(rows)
    if targets < 144 or refs < 468:
        raise ValueError('Lost quest target or item reference coverage')
    print(f'v0.117 PASS: 2794 fields, 440 radio links, {refs} references, {targets} quest targets')


if __name__ == '__main__':
    main()
