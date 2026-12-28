"""Check Vork and Frögg translations against both shop inventories."""
import argparse
from pathlib import Path

from build_validate import parse_jsonc
from plan_translation import read
from production_cards import _read_pinned, shared_display_batches
from qa_integrity import Terminology, validate_format
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
VENDOR = 'objects/outpost/shipyardwelding/shipyardwelding.object'
LIGHT = 'objects/mission/redlight/redlight.object'
CRATE = 'objects/biome/scorchedcity/scorchedcitycrate/scorchedcitycrate.object'
CHIP = 'items/generic/other/autochip.item'
MANIFOLD = 'items/generic/crafting/warpmanifold.item'
STOCK = ('slopedrustypanel', 'slopedscrappanel', 'rustymetal', 'wreckplatform',
         'wreckbed', 'wreckdoor', 'wrecklocker', 'wreckchair', 'wrecktable',
         'wrecksmalltable', 'redlight', 'scorchedcitycrate', 'autochip', 'warpmanifold')
BASIC = {'/shortdescription', '/description'}
RACES = ('floran', 'glitch', 'novakid', 'avian', 'apex', 'hylotl', 'human')
FROGG = 'objects/outpost/frogfurnishing/frogfurnishing.object'
CLOSED = 'objects/outpost/frogfurnishing/frogfurnishingclosed.object'
STORE = 'interface/windowconfig/craftingfurniturestore.config'
DEED = 'objects/spawner/colonydeed/colonydeed.object'
MANUAL = 'codex/other/colonymanual.codex'
TITLE = '/interactData/paneLayoutOverride/windowtitle/'
THEMES = {'astronaut', 'cabin', 'egyptian', 'farm', 'gothic', 'island',
          'outdoor', 'pastel', 'retroscifi', 'sea', 'spooky', 'steampunk'}
PRIOR_CARDS = {'cabinstove', 'kitchenstovetop', 'spookybed'}


def allowed_fields(asset):
    if asset == CHIP:
        return BASIC
    if asset == STORE:
        labels = ('Schematics', 'Producttitle', 'Filters', 'Deeds', 'Furniture', 'Community', 'Product')
        return {'/paneLayout/lbl' + s + '/value' for s in labels} | {'/paneLayout/btnCraft/caption'}
    if asset == MANUAL:
        return {'/title', '/description'} | {f'/contentPages/{i}' for i in range(3)}
    if asset.endswith('.object') and (asset in {VENDOR, LIGHT, CRATE, FROGG, CLOSED, DEED}
                                     or asset.startswith('objects/wreck/')
                                     or (asset.startswith('objects/themed/') and asset.split('/')[2] in THEMES)):
        fields = BASIC | {'/' + s + 'Description' for s in RACES}
        if asset == FROGG:
            fields.update({TITLE + 'title', TITLE + 'subtitle', '/slimepersonDescription'})
        if Path(asset).stem in PRIOR_CARDS:
            fields.remove('/shortdescription')
        if Path(asset).stem == 'spookybed':
            fields.remove('/description')
        if Path(asset).stem == 'hulagirl':
            fields.remove('/humanDescription')  # Aloha!
        return fields
    if Path(asset).stem in STOCK[:4]:
        if asset.endswith('.matitem'):
            fields = BASIC | {'/' + s + 'description' for s in RACES[:3]}
            if Path(asset).stem == 'rustymetal':
                fields.remove('/description')  # The FU asset already has a translated extraction hint.
            return fields
        if asset.endswith('.material'):
            return BASIC | {'/' + s + 'Description' for s in RACES[:3]}
    return set()


def validate_cards(source, display, cards):
    expected = {a for a in display if a.endswith('.object') and Path(a).stem not in PRIOR_CARDS}
    if set(cards) & set(display) != expected | {CHIP, MANUAL} or len(cards) != 196:
        raise ValueError('Incomplete shop cards')
    # FU already supplies the names of these items. Only add missing tooltip labels.
    groups = parse_jsonc((source / (FROGG + '.patch')).read_text(encoding='utf-8-sig'))
    stock = {op['value'] for group in groups for op in group
             if op['op'] == 'add' and op['path'] in ('/storeInventory/furniture/-', '/storeInventory/deeds/-')}
    for asset in cards.keys() - display.keys():
        path = (source / asset).resolve()
        if not path.is_relative_to(source.resolve()) or path.suffix != '.object':
            raise ValueError('Unexpected card path: ' + asset)
        item = parse_jsonc(path.read_text(encoding='utf-8-sig'))
        fields = {'rarity': item['rarity']}
        if item.get('slotCount'):
            fields['slots'] = item['slotCount']
        if item['objectName'] not in stock or cards[asset] != fields:
            raise ValueError('Unexpected Frögg card: ' + asset)


def validate(source):
    manifest = _read_pinned(TOOLS, 'v130_translations.json')
    display = manifest['display']
    catalog = read(TOOLS / 'ceviriler.json')
    if (manifest['translation_version'] != '0.130.0-beta'
            or manifest['source_commit'] != catalog['source_commit']
            or len(display) != 129 or sum(map(len, display.values())) != 1114):
        raise ValueError('Unexpected v0.130 inventory')
    ops = parse_jsonc((source / (VENDOR + '.patch')).read_text(encoding='utf-8-sig'))
    goods = next(op['value']['items'] for op in ops if op['path'] == '/interactData')
    ids = tuple(g['item'] if isinstance(g['item'], str) else g['item']['name'] for g in goods)
    if ids != STOCK:
        raise ValueError("Vork's inventory changed. Review the new assortment.")
    existing = {(r['asset'], r['pointer']) for r in catalog['translations']}
    for version in range(125, 130):
        previous = _read_pinned(TOOLS, f'v{version}_translations.json')['display']
        existing.update((a, k) for a, rows in previous.items() for k in rows)
    for a, record in _read_pinned(TOOLS, 'production_text.json').items():
        existing.update((a, k) for k in record.get('text', {}))
    if (MANIFOLD, '/shortdescription') not in existing:
        raise ValueError('Missing translation for the quest-gated Warp Manifold')
    validate_cards(source, display, manifest['cards'])
    by_id = {Path(a).stem: a for a in display if not a.endswith('.material')}
    for name in STOCK[:-1]:
        if name not in by_id:
            raise ValueError('Missing product: ' + name)
    for name in STOCK[:4]:
        folder = 'platforms' if name == 'wreckplatform' else 'materials'
        tile = display[f'tiles/{folder}/{name}.material']
        for pointer, pair in display[f'items/materials/{name}.matitem'].items():
            key = pointer if pointer in BASIC else pointer.replace('description', 'Description')
            if tile[key]['tr'] != pair['tr']:
                raise ValueError('Different placed and bag text: ' + name + pointer)
    shared_display_batches(manifest)
    terms = Terminology(read(TOOLS / 'locked_terms.json'))
    rules = read(TOOLS / 'rules/text_integrity.json')
    for asset, rows in display.items():
        if set(rows) != allowed_fields(asset) or (source / asset).exists():
            raise ValueError('Unexpected shared asset or field: ' + asset)
        patch = source / (asset + '.patch')
        if patch.is_file():
            for batch in parse_jsonc(patch.read_text(encoding='utf-8-sig')):
                for op in batch if isinstance(batch, list) else [batch]:
                    if op['op'] != 'test' and op['path'] in rows:
                        if (asset == FROGG and op['path'] == '/slimepersonDescription'
                                and op['op'] == 'add' and op['value'] == rows[op['path']]['en']):
                            continue
                        raise ValueError('Changed FU field: ' + asset + op['path'])
        for pointer, pair in rows.items():
            if (asset, pointer) in existing or pair['en'] == pair['tr']:
                raise ValueError('Duplicate or untranslated field: ' + asset + pointer)
            row = dict(asset=asset, pointer=pointer, **pair)
            terms.validate(row)
            validate_format(row, rules)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    validate(directory)
    print('v0.130 Vork and Frögg shops PASS')
