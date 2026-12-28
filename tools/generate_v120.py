"""Check the long reader pages, inventory names and the underlying race effects."""
import argparse
from pathlib import Path

import build_validate as build
import qa_integrity as qa
from generate_v118 import TOOLS, check_catalog
from plan_translation import digest, read
from production_cards import _read_pinned
from write_build_evidence import verify_source


def check_reader(source, rows):
    expected = set()
    for path in (source / 'codex').rglob('*.codex'):
        if path.name == 'blank_template_codex.codex':
            continue
        raw = path.read_text(encoding='utf-8-sig')
        if 'longContentPages' not in raw:
            continue
        pages = build.parse_jsonc(raw).get('longContentPages') or []
        for i, page in enumerate(pages):
            if page.strip():
                expected.add((path.relative_to(source).as_posix(), '/longContentPages/' + str(i)))
    included = {(r['asset'], r['pointer']) for r in rows if r['pointer'].startswith('/longContentPages/')}
    if included != expected or len(included) != 41:
        raise ValueError('Missing or unexpected extended codex pages')


def check_effects(source):
    required = {
        'batpony': {'maxFood': 1.2},
        'changeling': {'maxHealth': 1.05},
        'inkling': {'electricResistance': -0.2, 'iceResistance': -0.2},
        'taurikin': {'maxEnergy': 1.15, 'maxFood': 1.2},
        'novali': {'electricResistance': 0.25, 'shadowResistance': -0.4, 'maxEnergy': 1.1},
        'octoling': {'cosmicResistance': -0.3, 'iceResistance': -0.3, 'electricResistance': None},
        'lutrin': {},
        'slimeperson': {'whipMastery': 0.15},
    }
    for name, expected in required.items():
        path = source / 'species' / (name + '.raceeffect')
        effect = build.parse_jsonc(path.read_text(encoding='utf-8-sig'))
        stats = {s['stat']: s.get('effectiveMultiplier', s.get('amount')) for s in effect['stats']}
        if any(stats.get(k) != v for k, v in expected.items()):
            raise ValueError('Race effect changed: ' + name)
        if name == 'lutrin':
            by_biome = {b: e for e in effect['envEffects'] for b in e['biomes']}
            for biome, multiplier, speed in [('ocean', 1.2, 1.05), ('aliendesert', 0.9, 0.9),
                                             ('ffvolcanic', 0.8, 0.9)]:
                area = by_biome[biome]
                values = {s['stat']: s['effectiveMultiplier'] for s in area['stats']}
                if (values.get('maxEnergy') != multiplier or values.get('powerMultiplier') != multiplier
                        or area['controlModifiers']['speedModifier'] != speed):
                    raise ValueError('Lutrin biome effect changed: ' + biome)


def check_food_pairs(pairs, catalog, cards, source):
    fields = {(r['asset'], r['pointer']): r['tr'] for r in catalog['translations']}
    for asset, spec in cards.items():
        for key, pair in spec.get('text', {}).items():
            fields[asset, key] = pair[1]
    if len(pairs) != 47 or len({p['recipe'] for p in pairs}) != len(pairs):
        raise ValueError('Missing plating recipe')
    for pair in pairs:
        path = source / pair['recipe']
        recipe = build.parse_jsonc(path.read_text(encoding='utf-8-sig'))
        if ([i['item'] for i in recipe['input']] != [pair['input']['id']]
                or recipe['output']['item'] != pair['output']['id']):
            raise ValueError('Plating recipe changed: ' + pair['recipe'])
        for slot in ('input', 'output'):
            asset = pair[slot]['asset']
            if fields[asset, '/shortdescription'] != pair['tr']:
                raise ValueError('Plated and edible food names diverge: ' + asset)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    source = parser.parse_args().source.resolve()
    verify_source(source)
    manifest = read(TOOLS / 'v120_translations.json')
    if manifest['translation_version'] != '0.120.0-beta' or digest(manifest) != build.V120_SHA256:
        raise ValueError('v0.120 manifest drift')
    catalog = read(TOOLS / 'ceviriler.json')
    check_catalog(manifest, catalog, source)
    check_reader(source, manifest['translations'])
    check_effects(source)
    cards = _read_pinned(TOOLS, 'production_text.json')
    check_food_pairs(manifest['food_pairs'], catalog, cards, source)
    rules = read(TOOLS / 'rules/text_integrity.json')
    terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
    for r in manifest['production']:
        if cards[r['asset']]['text'][r['pointer']] != [r['en'], r['tr']]:
            raise ValueError('Production override mismatch: ' + r['asset'] + r['pointer'])
    for r in manifest['production'] + manifest['translations']:
        qa.validate_format(r, rules)
        terms.validate(r)
    print('v0.120 source gate PASS')


if __name__ == '__main__':
    main()
