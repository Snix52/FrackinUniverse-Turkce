"""Generate guarded crafting previews. Inventory hover cards use .tooltip instead."""
import hashlib
import json
from pathlib import Path


MANIFEST_SHA = 'ebd1363aa6345b75611b01e509e16f15b5c67a26359a6a0a6eba710dcde88fb7'
PREFIX = 'interface/itemdescriptions/'


def _manifest(tools):
    path = tools / 'crafting_cards.json'
    raw = path.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError('Crafting preview layout drift')
    return json.loads(raw)


def validate_card_sources(tools, source):
    for name, (_, digest) in _manifest(tools)['sources'].items():
        target = source / (PREFIX + name + '.itemdescription')
        patch = target.with_suffix('.itemdescription.patch')
        if target.is_file() == patch.is_file():
            raise ValueError('Unexpected crafting preview sources: ' + name)
        raw = (target if target.is_file() else patch).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('FU crafting preview changed: ' + name)


def _terms(tools):
    # Reuse the inventory wording, including colour tags, where the text fits.
    inventory = json.loads((tools / 'v116_tooltips.json').read_text(encoding='utf8'))
    terms = {old: new for card in inventory.values() for old, new, *_ in card.values()}
    terms.update({
        'Tier': 'Kademe', 'Armour': 'Zırh', 'Damage :': 'Hasar:', 'Finisher:': 'Bitirici:',
        '^yellow;Tier ^reset;': '^yellow;Kademe^reset;',
        '^yellow;Tier^reset;': '^yellow;Kademe^reset;',
        '^yellow;Dmg +^reset;': '^yellow;Hasar +^reset;',
        '^#61be3f;Ammo^reset;': '^#61be3f;Mermi^reset;',
        '^#3e911f;Reload^reset;': '^#3e911f;Dolum^reset;',
        'Dmg per Shot:': 'Atış Başına Hasar:', 'Dmg (Perfect Shot):': 'Kusursuz Atış Hasarı:',
        'Airborne Dmg Multiplier:': 'Havada Hasar Çarpanı:',
        '^green;[Shift + Left Click]^reset; : Use Special': '^green;Shift + Sol Tık^reset; Özel Saldırı',
    })
    return terms


def _positions(name, widgets):
    """The crafting pane has a 116 px text column and a footer above the controls."""
    result = {}

    def place(key, x, y, **style):
        if key in widgets:
            result[key] = dict(position=[x, y], **style)

    def text(key, x, y, anchor='left', size=7, **style):
        place(key, x, y, fontSize=size, hAnchor=anchor, vAnchor='top', **style)

    def description(y, size=7):
        text('descriptionLabel', 16, y, size=size, wrapWidth=116, lineSpacing=1.0)

    def stat(key, y, size=7):
        text(key + 'TitleLabel', 16, y, size=size)
        text(key + 'Label', 132, y, 'right', size)

    def level(x, y):
        for key in ('levelTitleLabel', 'levelLabelTitle'):
            text(key, x, y)
        text('levelLabel', x + 32, y)

    def icon(size, y):
        place('objectImage', 74, y, maxSize=[size, size], minSize=[size, size])

    place('moneyIcon', 94, 30)
    text('priceLabel', 132, 38, 'right')
    text('rarityLabel', 16, 38)
    place('title', 35, 179, fontSize=7)
    place('subTitle', 35, 169, fontSize=7)
    if name == 'shieldnew':
        level(35, 174)
        icon(34, 136)
        for i, key in enumerate(('health', 'shieldBash', 'block', 'stam')):
            stat(key, 114 - 9 * i)
        for key in ('hpLabel', 'hp2Label', 'energyLabel', 'energy2Label'):
            place(key, widgets[key][0], 119)
        description(77)
    elif name.startswith('armor'):
        text('armorLabelTitle', 35, 174)
        x = 59 if 'armorLabelTitle' in widgets else 35
        level(x, 174)
        text('upgradeLabel', x + 48, 174, size=6)
        description(widgets['descriptionLabel'][1])
    elif name.startswith('mech'):
        description(widgets['descriptionLabel'][1])
    elif 'handednessLabel' not in widgets and 'damagePerShotLabel' not in widgets:
        description(91)
    else:
        level(16, 156)
        text('handednessLabel', 104, 156, 'mid')
        compact = 'airborneBonusLabel' in widgets and 'descriptionLabel' in widgets
        icon(24 if compact else 32, 133 if compact else 130)
        place('damageKindImage', 95, 119, minSize=[10, 10], maxSize=[10, 10])
        left = ('critChance', 'critBonus', 'projectileCount', 'burstCount')
        right = ('magazineSize', 'reloadTime')
        if 'projectileCountLabel' in widgets:
            for i, key in enumerate(left):
                text(key + 'TitleLabel', 16, 145 - i * 9, size=6)
                text(key + 'Label', 54, 145 - i * 9, 'right', 6)
        else:
            for i, key in enumerate(left[:2]):
                text(key + 'TitleLabel', 16, 146 - i * 17)
                text(key + 'Label', 25, 138 - i * 17)
        for i, key in enumerate(right):
            text(key + 'TitleLabel', 132, 146 - i * 17, 'right')
            text(key + 'Label', 124, 138 - i * 17, 'right')

        # Keep the stats together above the variable-length description.
        keys = [k.removesuffix('TitleLabel') for k in widgets if k.endswith('TitleLabel')]
        rows = sorted(set(keys) - set(left + right + ('level',)),
                      key=lambda k: (-widgets[k + 'TitleLabel'][1], k))
        step = 7 if compact else 8 if len(rows) >= 4 else 9
        size = 6 if compact or len(rows) >= 6 else 7
        top = 113 if compact else 110
        if 'descriptionLabel' not in widgets and len(rows) <= 4:
            top = 95
        for i, key in enumerate(rows):
            stat(key, top - i * step, size)
        bottom = top - len(rows) * step
        text('shiftClickLabel', 16, bottom)
        if 'shiftClickLabel' in widgets:
            bottom -= 9
        description(bottom - 1, 6 if len(rows) >= 5 or 'gun' in name else 7)
    return result


def crafting_patches(tools):
    if not (tools / 'crafting_cards.json').exists() and tools != Path(__file__).resolve().parent:
        return {}
    data = _manifest(tools)
    terms = _terms(tools)
    files = {}
    for name, (index, _) in data['sources'].items():
        widgets = data['layouts'][index]
        batches = []
        for key, (*_, value) in widgets.items():
            if not isinstance(value, str):
                continue
            target = terms[value]
            if value == 'Rate of Fire:' and name.startswith(('hammer', 'sword', 'fist')):
                target = 'Saldırı Hızı:'
            path = '/' + key + '/value'
            sources = [value]
            if name in ('sword', 'fistweapon', 'gun', 'bow'):
                # Known v23 strings. DPS is inaccurate for per-swing damage.
                alias = {'Damage Per Swing:': 'DPS', 'Rate of Fire:': 'Atış Hızı' if name == 'gun' else 'Hızı',
                         'Base Max Damage:': 'Temel Hasar', 'Damage Per Shot:': 'Temel Hasar',
                         'Energy Per Shot:': 'Enerji Maliyeti'}.get(value)
                if alias:
                    sources.append(alias)
            for source in sources:
                batches.append([dict(op='test', path=path, value=source),
                                dict(op='replace', path=path, value=target)])
        for key, style in _positions(name, widgets).items():
            prefix = '/' + key + '/'
            # A companion translation may change the label without moving it.
            ops = [dict(op='test', path=prefix + 'position', value=widgets[key][:2])]
            for prop, value in style.items():
                op = 'replace' if prop == 'position' else 'add'
                ops.append(dict(op=op, path=prefix + prop, value=value))
            batches.append(ops)
        asset = PREFIX + name + '.itemdescription.patch'
        files[asset] = (json.dumps(batches, ensure_ascii=False) + '\n').encode('utf8')
    return files


# These FU weapons use case-sensitive category IDs that differ from vanilla.
# Add their display strings without ever rewriting an item's category.
CATEGORY_NAMES = {
    'Rapier': 'Meç', 'Quarterstaff': 'Dövüş Asası', 'Shotgun': 'Pompalı Tüfek',
    'Assault Shotgun': 'Taarruz Pompalısı', 'Pistol': 'Tabanca', 'Tool': 'Alet',
    'Minigun': 'Döner Makineli Tüfek',
    '^#e43774;Upgradeable Weapon^reset;': '^#e43774;Yükseltilebilir Silah^reset;',
}


def category_batches():
    batches = []
    for key, label in CATEGORY_NAMES.items():
        path = '/labels/' + key
        batches.append([dict(op='test', path=path, inverse=True),
                        dict(op='add', path=path, value=label)])
        batches.append([dict(op='test', path=path, value=key),
                        dict(op='replace', path=path, value=label)])
    return batches
