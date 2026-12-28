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
    'Blueprint': 'Şema', 'craftingIngredient': 'Üretim Malzemesi',
    'Matter Manipulator': 'Madde Manipülatörü', 'Tool ^green;[R]': 'Alet ^green;[R]',
    'Junk': 'Hurda', 'Drone': 'Dron', 'genboss': 'Kadim Düzenek',
    'Upgrade Component': 'Yükseltme Bileşeni',
    'playerstation': 'Uzay İstasyonu', 'reactormagnet': 'Reaktör Mıknatısı',
    'Smart Box': 'Akıllı Kutu', 'container': 'Depo', 'Other': 'Diğer', 'Unhandled': 'Tanınmayan',
    'Chunk Loader': 'Bölge Yükleyici', 'Decoration': 'Dekoratif', 'petbed': 'Evcil Hayvan Yatağı',
    'pot': 'Saksı', '^orange;Extraction Device^reset;': '^orange;Çıkarma Cihazı^reset;',
    '^orange;Centrifuge^reset;': '^orange;Santrifüj^reset;',
}
DIGESTS = {
    'v133_translations.json': '7bd53dde608e867205946f1d93cef5c632e702201c190c9f6d5d436cfef07b89',
    'v132_translations.json': '9fbce38aa2907d7126317f08e943e933136baedcb40b8ad1cb2d8098bfe9a0c4',
    'v131_translations.json': '63baf3f568d48013f93d154547b4a5a99954da620ef6f28f7bed9ee6bd2f8d3e',
    'v130_translations.json': '02feab761e6fb1a7106704e1d42638ea5b52187cd55d6362ae017f62217b0405',
    'v129_translations.json': '58cd4fdf309ad7b6545139525c15d6f85861d444dacc809c73f022836ac89f70',
    'v128_translations.json': '00b16c9beec7e4cec2b4d3d07d8fcf817b3a0edd202fe65cb7ff828b4c122ffe',
    'v127_translations.json': '050f26c004d091cc6bfbe70d9b69cc2a9277f3e2704abad4e42829a196aee0cc',
    'v126_translations.json': '223b476ac605652f17903a78c257b84e6fee4cb6e4e3ab0776c64701e6793081',
    'v125_translations.json': '043f823354c8f54329a0edc54e3ce451d51f5ae870104bd7c62bbe4966163354',
    'production_text.json': '6780e87ffe745871e74b9e63ccd66f9e164317cc6bfeadeaa646dcbe7fca35ae',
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


def inventory_stat_labels():
    """The stock inventory background has three pet stat abbreviations baked in."""
    guards = [
        dict(op='test', path='/paneLayout/background/fileBody', value='/interface/inventory/inventorybody.png'),
        dict(op='test', path='/paneLayout/companionAttackStat/position', value=[175, 159]),
        dict(op='test', path='/paneLayout/companionDefenseStat/position', value=[175, 150]),
        dict(op='test', path='/paneLayout/companionHealthBar/position', value=[154, 142]),
    ]
    widgets = {'fuTrStatBg': dict(type='image', position=[136, 139], zlevel=1,
                                 file='/cinematics/story/white.png?crop=0;0;16;26?multiply=171717ff')}
    for key, value, y in [('Attack', 'SAL', 159), ('Defense', 'SAV', 150), ('Health', 'CAN', 141)]:
        widgets['fuTr' + key] = dict(type='label', position=[144, y], fontSize=6,
                                    hAnchor='mid', value=value, zlevel=2)
    for key in widgets:
        guards.append(dict(op='test', path='/paneLayout/' + key, inverse=True))
    return guards + [dict(op='add', path='/paneLayout/' + k, value=v) for k, v in widgets.items()]


def shared_display_batches(manifest):
    """Match shared Starbound strings individually, preserving other mods' labels."""
    result = {}
    tokens = re.compile(r'\^[a-z0-9#,]+;|<\w+>|\[[A-Z]+\]|\n')
    for asset, fields in manifest['display'].items():
        batches = result[asset + '.patch'] = []
        for path, text in fields.items():
            pairs = [(text['en'], text['tr'])]
            if 'also' in text:
                pairs.append((text['also'], text['tr']))
            if 'variant' in text:
                pairs.append(text['variant'])
            for source, target in pairs:
                if not target.strip() or tokens.findall(source) != tokens.findall(target):
                    raise ValueError('Invalid display tokens: ' + asset + path)
                if source != target:
                    batches.append([dict(op='test', path=path, value=source),
                                    dict(op='replace', path=path, value=target)])
    return result


def quest_result_patches():
    """Keep the engine's named image widgets, replacing only stock lettering."""
    def caption(widget, file, position, center, text, size, color):
        root = '/paneLayout/' + widget
        label = '/paneLayout/fuTr' + widget[3:]
        return [
            dict(op='test', path=root + '/type', value='image'),
            dict(op='test', path=root + '/file', value=file),
            dict(op='test', path=root + '/position', value=position),
            dict(op='test', path=root + '/visible', inverse=True),
            dict(op='test', path=label, inverse=True),
            dict(op='add', path=root + '/visible', value=False),
            dict(op='add', path=label, value=dict(
                type='label', hAnchor='mid', vAnchor='mid', position=center,
                value='^shadow;' + text + '^noshadow;', color=color, fontSize=size, zlevel=2)),
        ]

    def translate(path, old, new):
        return [dict(op='test', path=path, value=old), dict(op='replace', path=path, value=new)]

    images = '/interface/quests/questcomplete2/'
    complete = caption('imgComplete', images + 'questcomplete.png', [37, 151],
                       [139, 163], 'GÖREV TAMAMLANDI!', 18, 'orange')
    rewards = caption('imgRewards', images + 'rewards.png', [80, 59],
                      [116, 65], 'ÖDÜLLER:', 13, 'yellow')
    failed = caption('imgComplete', '/interface/quests/questfailed/questfailed.png',
                     [30, 148], [139, 160], 'GÖREV BAŞARISIZ!', 18, 'red')
    button = '/paneLayout/btnAccept/caption'
    accept = translate(button, 'Okay', 'TAMAM')
    money = [translate('/paneLayout/lblMoney/value', '^shadow;' + old + '^noshadow;',
                       '^shadow;PRİM:^noshadow;') for old in ('BONUS:', 'BONUS')]
    return {
        'interface/windowconfig/questcomplete.config.patch': [complete, rewards, accept, *money],
        'interface/windowconfig/questcomplete_bounty.config.patch': [complete, accept],
        'interface/windowconfig/questfailed.config.patch': [failed, translate(button, 'OKAY :(', 'Peki...')],
    }


def upgrade_caption():
    """Use a native caption on the original control, including its disabled state."""
    button = '/paneLayout/btnUpgrade/'
    # Both stock button backgrounds are 54x14. Keep the upgrade hit box at 86x18.
    scale = '?scalenearest=1.593;1.286'
    return [
        dict(op='test', path=button + 'type', value='button'),
        dict(op='test', path=button + 'base', value='/interface/crafting/upgradeReady.png'),
        dict(op='test', path=button + 'disabledImage', value='/interface/crafting/upgradeUnready.png'),
        dict(op='test', path=button + 'caption', inverse=True),
        dict(op='test', path=button + 'hover', inverse=True),
        dict(op='replace', path=button + 'base', value='/interface/buttonactive.png' + scale),
        dict(op='replace', path=button + 'disabledImage', value='/interface/buttongrayed.png' + scale),
        dict(op='add', path=button + 'hover', value='/interface/buttonactivehover.png' + scale),
        dict(op='add', path=button + 'caption', value='YÜKSELT'),
    ]


def production_patches(tools):
    if tools.resolve() != Path(__file__).resolve().parent and not (tools / 'production_text.json').exists():
        return {}
    result = preview_patches(tools)
    categories = result['items/categories.config.patch'] = []
    for key, value in CATEGORIES.items():
        path = '/labels/' + key
        categories.append([dict(op='test', path=path, inverse=True), dict(op='add', path=path, value=value)])
        categories.append([dict(op='test', path=path, value=key), dict(op='replace', path=path, value=value)])
    result['interface/windowconfig/playerinventory.config.patch'] = [inventory_stat_labels()]
    shared = shared_display_batches(_read_pinned(tools, 'v125_translations.json'))
    for name, batches in shared.items():
        result.setdefault(name, []).extend(batches)
    seen = set()
    for asset, record in _read_pinned(tools, 'production_text.json').items():
        if (not asset.startswith(('objects/', 'items/', 'codex/', 'bees/', 'tiles/', 'spawners/'))
                or '..' in PurePosixPath(asset).parts or '\\' in asset or asset.casefold() in seen):
            raise ValueError('Unsafe or duplicate production asset: ' + asset)
        seen.add(asset.casefold())
        ops = []
        for pointer, pair in record.get('text', {}).items():
            ops.extend(_text_batches(asset, pointer, *pair))
            # Exact names from the companion Turkish pack. Preserve unrelated edits.
            for alias in record.get('aliases', {}).get(pointer, []):
                ops.extend(_text_batches(asset, pointer, alias, pair[1]))
        if 'display' in record:
            ops.extend(_display_batches(asset, record['display']))
        result[asset + '.patch'] = ops
    # Some shared objects already have translated cards. Keep those batches
    # and guard each new inspection string independently for mod compatibility.
    for manifest in ('v126_translations.json', 'v127_translations.json',
                     'v128_translations.json', 'v129_translations.json',
                     'v130_translations.json', 'v131_translations.json'):
        shared_objects = _read_pinned(tools, manifest)
        for name, batches in shared_display_batches(shared_objects).items():
            result.setdefault(name, []).extend(batches)
        for asset, card in shared_objects['cards'].items():
            result.setdefault(asset + '.patch', []).extend(_display_batches(asset, card))
            if asset.startswith('bees/bees/') and asset.endswith('.item'):
                result[asset + '.patch'].append([
                    dict(op='test', path='/builder', value='/bees/beeBuilder.lua'),
                    dict(op='replace', path='/builder', value='/scripts/fu_tr_vendor_bee.lua'),
                ])
        for asset in shared_objects.get('upgradeButtons', []):
            result.setdefault(asset + '.patch', []).append(upgrade_caption())
    # Run the display hook after the stock sign editor. Do not take ownership
    # of a script list already modified by another editor or by a new game build.
    scripts = ['/scripts/util.lua', '/scripts/vec2.lua', '/interface/easel/signstoregui.lua',
               '/objects/outpost/signstore/customeasel-data.lua']
    result.setdefault('interface/easel/signstoregui.config.patch', []).append([
        dict(op='test', path='/scripts', value=scripts),
        dict(op='replace', path='/scripts', value=scripts + ['/scripts/fu_tr_easel.lua'])
    ])
    for name, batches in quest_result_patches().items():
        result.setdefault(name, []).extend(batches)
    from location_compat import quest_extensions
    for name, batches in quest_extensions(tools).items():
        result.setdefault(name, []).extend(batches)
    # FU creates the name and description after loading the sapling object.
    result.setdefault('objects/generic/sapling/sapling.object.patch', []).append([
        dict(op='test', path='/builder', value='/items/buildscripts/buildsapling.lua'),
        dict(op='replace', path='/builder', value='/scripts/fu_tr_sapling.lua'),
    ])
    # This vanilla builder clears tooltipFields. Delegate all calculations to it first.
    for name in ('startershield', 'riotshield', 'mushroomshield'):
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


def reviewed_production_patches(tools):
    # Keep the historical batches available to the source gates for their own releases.
    result = production_patches(tools)
    if result:
        apply_shared(result, _read_pinned(tools, 'v132_translations.json')['shared'])
        inventory = _read_pinned(tools, 'v133_translations.json')
        apply_shared(result, inventory['shared'])
        for name, batches in shared_display_batches(inventory).items():
            result.setdefault(name, []).extend(batches)
    return result


def apply_shared(patches, changes):
    """Update only the replacements already guarded by the approved source or its aliases."""
    for row in changes:
        asset, key = row['asset'], row['pointer']
        selected = []
        for batch in patches.get(asset + '.patch', []):
            if not isinstance(batch, list) or len(batch) != 2:
                continue
            guard, action = batch
            if (guard.get('op') == 'test' and guard.get('path') == key
                    and not guard.get('inverse') and isinstance(guard.get('value'), str)
                    and action == dict(op='replace', path=key, value=row['previous'])):
                selected.append((guard['value'], action))
        if not any(source == row['en'] for source, _ in selected):
            raise ValueError('Missing guarded editorial target: ' + asset + key)
        # Only accept the exact alternate wording seen at this same location.
        # Unrecognized changes from other mods must still pass through untouched.
        if 'also' in row:
            alias = row['also']
            if not isinstance(alias, str) or not alias.strip() or alias in (row['tr'], row['en']):
                raise ValueError('Invalid editorial alias: ' + asset + key)
            if not any(source == alias for source, _ in selected):
                patches[asset + '.patch'].append([
                    dict(op='test', path=key, value=alias),
                    dict(op='replace', path=key, value=row['tr']),
                ])
        for _, action in selected:
            action['value'] = row['tr']
