"""Guarded Starbound display labels shared by the builder and package verifier."""
import json
from pathlib import Path

V114_MANIFEST = json.loads(Path(__file__).with_name('v114_translations.json').read_text(encoding='utf-8'))
V114_TOOLTIPS = V114_MANIFEST['tooltips']
RARITY_LABELS = {'common': 'Yaygın', 'uncommon': 'Sıra Dışı', 'rare': 'Nadir',
                 'legendary': 'Efsanevi', 'essential': 'Temel'}


def tooltip_batch(asset):
    # Starbound generates the English labels. Override only their display values
    # when the pinned item stats still match and no other mod supplied a tooltip.
    rarity, slots = V114_TOOLTIPS[asset]
    fields = {'rarityLabel': RARITY_LABELS[rarity.lower()]}
    ops = [{'op': 'test', 'path': '/tooltipFields', 'inverse': True},
           {'op': 'test', 'path': '/rarity', 'value': rarity}]
    if slots is not None:
        ops.append({'op': 'test', 'path': '/slotCount', 'value': slots})
        fields['slotCountLabel'] = f'{slots} yuva'
    return ops + [{'op': 'add', 'path': '/tooltipFields', 'value': fields}]
