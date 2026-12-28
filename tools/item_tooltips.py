"""Guarded Starbound display labels shared by the builder and package verifier."""
import hashlib
import json
from pathlib import Path

V114_MANIFEST = json.loads(Path(__file__).with_name('v114_translations.json').read_text(encoding='utf-8'))
V114_TOOLTIPS = V114_MANIFEST['tooltips']
RARITY_LABELS = {'common': 'Yaygın', 'uncommon': 'Sıra Dışı', 'rare': 'Nadir',
                 'legendary': 'Efsanevi', 'essential': 'Temel'}


_rarity_data = Path(__file__).with_name('v116_rarities.json').read_text(encoding='utf8')
if hashlib.sha256(_rarity_data.encode('utf8')).hexdigest() != '4866b6303a5279005e89a86d5c5f26f19962a5722787d85df79a9c31b48bbd67':
    raise ValueError('Equipment rarity source drift')
V116_RARITIES = json.loads(_rarity_data)
V124_RARITIES = json.loads(Path(__file__).with_name('v124_translations.json').read_text(encoding='utf8'))['rarities']
FURNACE = 'objects/crafting/upgradeablecraftingobjects/craftingfurnace/craftingfurnace.object'
LABEL_ASSETS = V114_TOOLTIPS.keys() | V116_RARITIES.keys() | V124_RARITIES.keys() | {FURNACE}


def tooltip_batch(asset):
    # Starbound generates the English labels. Override only their display values
    # when the pinned item stats still match and no other mod supplied a tooltip.
    slots = both = None
    if asset == FURNACE:
        rarity = 'Essential'  # FU overrides the original Uncommon rarity.
    elif asset in V124_RARITIES:
        rarity = V124_RARITIES[asset]
    elif asset in V116_RARITIES:
        rarity, both = V116_RARITIES[asset]
    else:
        rarity, slots = V114_TOOLTIPS[asset]
    fields = {'rarityLabel': RARITY_LABELS[rarity.lower()]}
    ops = [{'op': 'test', 'path': '/tooltipFields', 'inverse': True},
           {'op': 'test', 'path': '/rarity', 'value': rarity}]
    if both is not None:
        ops.append({'op': 'test', 'path': '/twoHanded', 'value': both})
        fields['handednessLabel'] = 'Çift Elli' if both else 'Tek Elli'
    if slots is not None:
        ops.append({'op': 'test', 'path': '/slotCount', 'value': slots})
        fields['slotCountLabel'] = f'{slots} yuva'
    return ops + [{'op': 'add', 'path': '/tooltipFields', 'value': fields}]


def equipment_patches(tools):
    """Generate guarded display-only patches separately from the item catalog."""
    path = tools / 'v116_tooltips.json'
    if not path.is_file() and tools != Path(__file__).resolve().parent:
        return {}
    data = path.read_text(encoding='utf-8')
    if hashlib.sha256(data.encode('utf8')).hexdigest() != '8633da4ab303a0a80708accc9e1ff759d01e5729fd21ac8d3954b517c77191bc':
        raise ValueError('Equipment label revision drift')
    files = {}
    for asset, labels in json.loads(data).items():
        operations = []
        for pointer, (source, target, *aliases) in labels.items():
            if not pointer.endswith('/value') or not source or not target:
                raise ValueError('Invalid equipment label ' + pointer)
            for value in (source, *aliases):
                operations.append([{'op': 'test', 'path': pointer, 'value': value},
                                   {'op': 'replace', 'path': pointer, 'value': target}])
        files[asset + '.patch'] = (json.dumps(operations, ensure_ascii=False, indent=2) + '\n').encode('utf8')
    return files
