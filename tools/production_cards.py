"""Crafting preview adjustments, applied after the equipment translations."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path, PurePosixPath

PREFIX = 'interface/itemdescriptions/'


def preview_batches(name, widgets):
    batches = []

    def place(key, x, y, **style):
        if key not in widgets:
            return
        root = '/' + key + '/'
        ops = [dict(op='test', path=root + 'position', value=widgets[key]),
               dict(op='replace', path=root + 'position', value=[x, y])]
        ops.extend(dict(op='add', path=root + k, value=v) for k, v in style.items())
        batches.append(ops)

    def text(key, x, y, size=6, align='left', **style):
        place(key, x, y, fontSize=size, hAnchor=align, vAnchor='top', **style)

    def description(top, size=6, spacing=1.0):
        text('descriptionLabel', 15, top, size, wrapWidth=118, lineSpacing=spacing)

    # Reserve two lines above the category, even for long equipment names.
    text('title', 35, 186, wrapWidth=103, lineSpacing=1.0)
    for key in ('subTitle', 'toolLabel', 'armorLabelTitle'):
        text(key, 35, 173, 7)
    place('moneyIcon', 94, 30)
    text('priceLabel', 132, 38, 7, 'right')
    text('rarityLabel', 16, 38, 7)
    if 'altAbilityLabel' in widgets:
        x, y = widgets['altAbilityLabel']
        text('altAbilityLabel', x, y, 6, 'right')
    if name == 'fuammogun':
        batches.append([dict(op='test', path='/levelTitleLabel', inverse=True),
                        dict(op='add', path='/levelTitleLabel',
                             value=dict(type='label', position=[16, 156], vAnchor='top',
                                        fontSize=7, value='^yellow;Kademe^reset;'))])
    if name.startswith('armor'):
        x = 59 if 'armorLabelTitle' in widgets else 35
        text('levelLabelTitle', x, 173, 7)
        text('levelLabel', x + 32, 173, 7)
        text('upgradeLabel', x + 47, 173, 6)
        if name != 'armor':
            place('objectImage', 35, 134, minSize=[39, 40], maxSize=[39, 40])
            batches.append([
                dict(op='test', path='/statusList/schema/memberSize', value=[999, 15]),
                dict(op='replace', path='/statusList/schema/memberSize', value=[999, 12]),
                dict(op='replace', path='/statusList/schema/spacing', value=[0, 0]),
            ])
            description(110, 6, 0.86)
        else:
            description(91, 7)
    elif name == 'shieldnew':
        text('levelLabelTitle', 35, 173, 7)
        text('levelLabel', 67, 173, 7)
        description(77, 7)
    elif name == 'shield':
        for key, y in [('health', 97), ('cooldown', 87)]:
            text(key + 'TitleLabel', 16, y, 7)
            text(key + 'Label', 132, y, 7, 'right')
        description(76, 7)
    elif name.startswith('mech'):
        description(106)
    elif name == 'food':
        text('foodValueLabel', 131, 156, 7, 'right')
        place('objectImage', 74, 123, minSize=[42, 36], maxSize=[56, 40])
        description(99)
    elif name in ('base', 'baseaugment', 'basenew', 'beeframe', 'eppaugment'):
        place('objectImage', 74, 129, minSize=[42, 36], maxSize=[60, 44])
        description(103)
    elif name == 'staff':
        for i, key in enumerate(('staffDamage', 'staffEnergy', 'primaryAbility',
                                 'altAbility', 'staffProjectile', 'staffRange')):
            text(key + 'TitleLabel', 16, 111 - 7 * i)
            text(key + 'Label', 132, 111 - 7 * i, 6, 'right')
        description(68)
    elif 'airborneBonusLabel' in widgets and 'descriptionLabel' in widgets:
        description(57, 6, 0.9)
    elif 'damagePerShotLabel' in widgets and 'descriptionLabel' in widgets:
        if name.startswith('sword'):
            description(82)
        elif 'shiftClickLabel' in widgets:
            description(73)
        elif 'overheatLabel' in widgets:
            description(70)
        elif name.startswith('hammer'):
            description(77, 7)
        else:
            description(77, 6, 0.95)
    elif 'descriptionLabel' in widgets:
        description(93, 6 if name in ('object', 'container', 'fossil', 'codex') else 7)
    for key, target in {'seed': 'Tohum', 'vehicle': 'Araç', 'filledcapturepod': 'Kapsül'}.items():
        if name == key and 'toolLabel' in widgets:
            for source in ('Tool', 'Alet'):
                batches.append([dict(op='test', path='/toolLabel/value', value=source),
                                dict(op='replace', path='/toolLabel/value', value=target)])
    return batches


def preview_patches(tools):
    source = _read_pinned(tools, 'production_layouts.json')
    return {PREFIX + k + '.itemdescription.patch': preview_batches(k, widgets)
            for k, widgets in source.items()}


# Additional category IDs used verbatim by FU objects.
CATEGORIES = {
    'playerstation': 'Uzay İstasyonu', 'reactormagnet': 'Reaktör Mıknatısı',
    'Smart Box': 'Akıllı Kutu', 'container': 'Depo', 'Other': 'Diğer', 'Unhandled': 'Tanınmayan',
    'Chunk Loader': 'Bölge Yükleyici', 'Decoration': 'Dekoratif', 'petbed': 'Evcil Hayvan Yatağı',
    'pot': 'Saksı', '^orange;Extraction Device^reset;': '^orange;Çıkarma Cihazı^reset;',
    '^orange;Centrifuge^reset;': '^orange;Santrifüj^reset;',
}
DIGESTS = {
    'production_text.json': 'f3e664ebe81dc841df6253e8f97715bc45e802ab54e5f9327aa55d2989a96df7',
    'production_layouts.json': '51f3890a992ecb0496fcd5555cf2a85de193a80c12bb582926167c5a2b243180',
}


def _read_pinned(tools, name):
    raw = (tools / name).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != DIGESTS[name]:
        raise ValueError('Unreviewed crafting data: ' + name)
    return json.loads(raw)


def encoded(batches):
    return (json.dumps(batches, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf8')


def _text_batches(asset, pointer, source, target):
    if not re.fullmatch(r'/(?:shortdescription|description|upgradeStages/[01]/(?:itemSpawnParameters/'
                        r'(?:shortdescription|description)|interactData/paneLayoutOverride/windowtitle/'
                        r'(?:title|subtitle)))', pointer):
        raise ValueError('Unexpected crafting field: ' + asset + pointer)
    tokens = r'\^[^;\s]+;|\d+|[%\ue024\n]|\[[A-Z]+\]'
    if not target.strip() or Counter(re.findall(tokens, source)) != Counter(re.findall(tokens, target)):
        raise ValueError('Crafting text token mismatch: ' + asset + pointer)
    normalized = source.replace('\r\n', '\n')
    variants = dict.fromkeys([source, normalized, normalized.replace('\n', '\r\n')])
    return [[dict(op='test', path=pointer, value=old),
             dict(op='replace', path=pointer, value=target)] for old in variants]


def _display_batches(asset, display):
    from item_tooltips import RARITY_LABELS
    base = '/itemConfig' if asset.endswith('.codex') else ''
    root = base + '/tooltipFields'
    rarity = display['rarity']
    fields = {'rarityLabel': RARITY_LABELS[rarity.lower()]}
    guards = [dict(op='test', path=base + '/rarity', value=rarity)]
    if 'slots' in display:
        slots = display['slots']
        guards.append(dict(op='test', path='/slotCount', value=slots))
        fields['slotCountLabel'] = str(slots) + ' yuva'
    if 'defaultBoth' in display:
        guards.append(dict(op='test', path='/twoHanded', inverse=True))
        fields['handednessLabel'] = 'Çift Elli' if display['defaultBoth'] else 'Tek Elli'
    elif 'both' in display:
        guards.append(dict(op='test', path='/twoHanded', value=display['both']))
        fields['handednessLabel'] = 'Çift Elli' if display['both'] else 'Tek Elli'
    batches = [guards + [dict(op='test', path=root, inverse=True),
                         dict(op='add', path=root, value=fields)]]
    # Existing mods may supply nutrition, price, a weapon ability or a custom name.
    for key, value in fields.items():
        path = root + '/' + key
        batches.append(guards + [dict(op='test', path=root),
                                 dict(op='test', path=path, inverse=True),
                                 dict(op='add', path=path, value=value)])
    return batches


def production_patches(tools):
    if tools.resolve() != Path(__file__).resolve().parent and not (tools / 'production_text.json').exists():
        return {}
    result = preview_patches(tools)
    categories = result['items/categories.config.patch'] = []
    for key, value in CATEGORIES.items():
        path = '/labels/' + key
        categories.append([dict(op='test', path=path, inverse=True), dict(op='add', path=path, value=value)])
        categories.append([dict(op='test', path=path, value=key), dict(op='replace', path=path, value=value)])
    seen = set()
    for asset, record in _read_pinned(tools, 'production_text.json').items():
        if (not asset.startswith(('objects/', 'items/', 'codex/', 'bees/', 'tiles/', 'spawners/'))
                or '..' in PurePosixPath(asset).parts or '\\' in asset or asset.casefold() in seen):
            raise ValueError('Unsafe or duplicate production asset: ' + asset)
        seen.add(asset.casefold())
        ops = []
        for pointer, pair in record.get('text', {}).items():
            ops.extend(_text_batches(asset, pointer, *pair))
        if 'display' in record:
            ops.extend(_display_batches(asset, record['display']))
        result[asset + '.patch'] = ops
    # This vanilla builder clears tooltipFields. Delegate all calculations to it first.
    for name in ('startershield', 'riotshield'):
        result['items/active/shields/' + name + '.activeitem.patch'].append([
            dict(op='test', path='/builder', value='/items/buildscripts/buildunrandshield.lua'),
            dict(op='replace', path='/builder', value='/scripts/fu_tr_shield.lua'),
        ])
    # This recipe supplies its own tooltipFields, overriding those of the capture pod.
    root = '/output/parameters/tooltipFields/'
    result['recipes/peacekeeperstore/peacekeeperdrone.recipe.patch'] = [[
        dict(op='test', path='/output/item', value='filledcapturepod'),
        dict(op='test', path=root + 'objectImage',
             value='/monsters/ghosts/peacekeeperdrone/body/peacekeeperdrone.png:windup.1'),
        dict(op='test', path=root + 'rarityLabel', inverse=True),
        dict(op='add', path=root + 'rarityLabel', value='Yaygın'),
    ]]
    return result
