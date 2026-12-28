"""Cross-check searchable item names in quests, research and radio messages."""
import re
from collections import defaultdict

COLOR = re.compile(r'\^[^;\n]+;')
MARKED = re.compile(r'\^(?:orange|green|yellow|cyan|blue|#\w+);([^^\n]+)\^(?:reset|white);')
# Also check uncoloured agriculture and construction names in research prose.
PLANTS = re.compile(r'\b(gold shroom|aquapod|blister pod|energiflower|algae|energy ?wood)s?\b', re.I)
QUEST = 'quests/fu_questlines/'
TURN_IN = '/scriptConfig/turnInDescription'
# These five FU templates all say "Armorworks". Their gatherItem IDs differ.
DELIVERIES = {
    'electronics': ('powerstation', 'Elektronik Merkezi'),
    'greenhouse': ('designlab', 'Sera'),
    'tinkertable': ('nanofabricator', 'İnce İşçilik Tezgâhı'),
    'growingtray': ('fu_growingtray', 'Yetiştirme Tepsisi'),
    'woodencentrifuge': ('woodencentrifuge', 'Ahşap Santrifüj'),
}
# Check production steps against the recipe group, not obsolete quest prose.
RECIPES = {
    'mechanical/create_extractor': ('auto-assembler', 'Elektronik Merkezi', 'prototyper/labs/extractors/extractionlab', 'powerstation1', 'extractionlab'),
    'electronics/create_solarpanel': ('power station', 'Elektronik Merkezi', 'powerstation/power/isn_solarpanel', 'powerstation1', 'isn_solarpanel'),
    'electronics/create_watcher': ('power station', 'Elektronik Merkezi', 'powerstation/tool/fu_watcher', 'powerstation1', 'fu_watcher'),
    'genetics/create_miraclegrass': ('gene design lab', 'Sera', 'designlab/crops2/miraclegrassseed', 'designlab1', 'miraclegrassseed'),
    'genetics/create_ignuschili': ('gene design lab', 'Botanik Laboratuvarı', 'designlab/throwableplants1/ignuschiliseed', 'designlab2', 'ignuschiliseed'),
    'genetics/fuquest_oonforta': ('greenhouse', 'Botanik Laboratuvarı', 'designlab/utilityplants1/oonforta', 'designlab2', 'oonfortaseed'),
    'physics/create_protocite': ('fission furnace', 'Endüstriyel Fırın', 'craftingfurnace/protocitebar', 'craftingfurnace2', 'protocitebar'),
    'physics/create_tritium': ('fission reactor', 'Atomik Fırın', 'craftingfurnace/tritium', 'craftingfurnace3', 'tritium'),
}
OVERRIDES = {(QUEST + 'tutorial/vinj/create_' + name + '.questtemplate', TURN_IN, 'armorworks'): tr
             for name, (_, tr) in DELIVERIES.items()}
OVERRIDES.update({(QUEST + 'science/' + path + '.questtemplate', '/text', key): tr
                  for path, (key, tr, *_) in RECIPES.items()})
BOARD = QUEST + 'science/electronics/create_circuitboard.questtemplate'
OVERRIDES[BOARD, '/text', 'matter assembler'] = 'İmalat Tezgâhı'
OVERRIDES[BOARD, '/text', 'copper wire'] = 'Bakır Kablo'
OVERRIDES[QUEST + 'science/physics/create_tritium.questtemplate', '/text', 'power station'] = 'Trityum Çubuğu'
# The extractor tutorial only tests research currency. The obsolete English
# instruction asks for a plant and a delivery that the game never checks.
OVERRIDES[QUEST + 'tutorial/extractor/extractor4.questtemplate', '/text', 'plant fibre'] = 'Araştırma'
# This is the command to research other uses for wood, not the currency.
OVERRIDES[('radiomessages/exploration.radiomessages', '/pickupWood/text', 'research')] = 'Araştır'
# Corruption here is a biome, not the material with the same English name.
OVERRIDES[('zb/researchTree/fu_geology.config', '/strings/research/metals_lasombrium/1', 'corruption')] = 'Yozlaşma'


def normalize(value):
    return ' '.join(COLOR.sub('', value).casefold().replace('\u0307', '').split())


def occurs(name, text):
    base = normalize(name)
    forms = [base]
    # Turkish plurals and possessive endings on compound nouns.
    if base.endswith(('ı', 'i', 'u', 'ü')):
        stem = base[:-1]
        if stem.endswith('s') and stem[-2:-1] in 'aeıioöuü':
            stem = stem[:-1]
            forms.extend(stem + suffix for suffix in ('nı', 'ni', 'nu', 'nü'))
        if stem.endswith('ğ'):
            stem = stem[:-1] + 'k'
        forms.extend(stem + suffix for suffix in ('ları', 'leri'))
        forms.extend(stem + suffix for suffix in ('ını', 'ini', 'unu', 'ünü'))
    if base.endswith(('k', 'ç', 'p', 't')):
        forms.append(base[:-1] + {'k': 'ğ', 'ç': 'c', 'p': 'b', 't': 'd'}[base[-1]])
    return any(re.search(r'(?<!\w)' + re.escape(form) + r"(?:['’]?[a-zçğıöşü]{0,7})(?!\w)", text)
               for form in forms)


def check_references(rows, additional_overrides=None):
    overrides = {**OVERRIDES, **(additional_overrides or {})}
    names = defaultdict(set)
    for r in rows:
        if r['asset'].startswith(('objects/', 'items/', 'spawners/')) and r['pointer'].endswith('/shortdescription'):
            key = normalize(r['en'])
            if len(key) >= 5:
                names[key].add(normalize(r['tr']))
    count = 0
    for r in rows:
        if not r['asset'].startswith(('quests/', 'zb/researchTree/', 'radiomessages/')):
            continue
        tr = normalize(re.sub(r'\b[A-ZÇĞİÖŞÜ]+\b', lambda m: m[0].replace('I', 'ı'), r['tr']))
        if r['asset'].startswith('zb/researchTree/'):
            for term in PLANTS.findall(COLOR.sub('', r['en'])):
                key = normalize(term).replace('energywood', 'energy wood')
                if not any(occurs(name, tr) for name in names.get(key, ())):
                    raise ValueError(f"Research item mismatch: {r['asset']}{r['pointer']} {term}")
                count += 1
        for marked in MARKED.findall(r['en']):
            key = normalize(marked)
            if key not in names:
                key = key.removesuffix('s')
            override = overrides.get((r['asset'], r['pointer'], key))
            choices = {override} if override else names.get(key)
            if not choices:
                continue
            if r['asset'] == BOARD and r['pointer'] == '/text' and key == 'silicon':
                if 'silisyum' not in map(normalize, MARKED.findall(r['tr'])):
                    raise ValueError('Inventory reference mismatch: Silicon ingredient')
            if not any(occurs(name, tr) for name in choices):
                raise ValueError(f"Inventory reference mismatch: {r['asset']}{r['pointer']} {marked} -> {sorted(choices)}")
            count += 1
    return count


def check_targets(source, parse, rows):
    def load(path):
        return parse((source / path).read_text(encoding='utf-8-sig'))

    check_quest_hints(load, rows)
    check_research_costs(load, rows)
    check_placer(load, rows)
    check_guide_names(rows)
    geology = load('zb/researchTree/fu_geology.config')['researchTree']['fu_geology']
    if ['prisiliteore', 1] not in geology['metals_prisilite']['price']:
        raise ValueError('Prisilite research ingredient changed')
    expected = {QUEST + 'tutorial/vinj/create_' + name + '.questtemplate': item
                for name, (item, _) in DELIVERIES.items()}
    expected[BOARD] = 'siliconboard'
    patch = load('recipes/furnace3/ingredients/siliconboard.recipe.patch')
    edits = {op['path']: op.get('value') for op in patch if op['op'] in ('add', 'replace')}
    if (edits.get('/input/0/item'), edits.get('/input/1/item'), edits.get('/groups/0')) != (
            'ff_silicon', 'wire', 'prototyper1'):
        raise ValueError('Silicon Board ingredients or station changed')
    machine = load('objects/crafting/matterassembler/prototyper.object')
    if 'prototyper1' not in machine['upgradeStages'][0]['interactData']['filter']:
        raise ValueError('Machining Table filter changed')
    for path, (_, _, recipe, group, item) in RECIPES.items():
        data = load('recipes/' + recipe + '.recipe')
        if group not in data['groups'] or data['output']['item'] != item:
            raise ValueError('Quest recipe changed: ' + recipe)
        expected[QUEST + 'science/' + path + '.questtemplate'] = item
    for path, item in expected.items():
        if item not in {c.get('itemName') for c in load(path)['scriptConfig']['conditions']}:
            raise ValueError('Quest target changed: ' + path)
    for item, label in DELIVERIES.values():
        candidates = [r for r in rows if r['pointer']=='/shortdescription'
                      and normalize(r['tr']) == normalize(label) and r['asset'].endswith('.object')]
        if not any(load(r['asset']).get('objectName') == item for r in candidates):
            raise ValueError('Quest inventory target missing: ' + item)


# Vanilla IDs and names used by FU quests, including the companion TR patch.
EXTERNAL_NAMES = {
    'wire': 'Bakır Kablo', 'potato': 'Patates', 'cookedalienmeat': 'Pişmiş Biftek',
    'liquidoil': 'Yağ', 'fuscienceresource': 'Araştırma', 'blackglass': 'Siyah Cam',
    'flowerred': 'Kırmızı Çiçek',
}


def check_gather_items(source, parse, rows):
    names = dict(EXTERNAL_NAMES)
    quests = defaultdict(dict)
    for row in rows:
        path = row['asset']
        if path.endswith('.questtemplate'):
            quests[path][row['pointer']] = row['tr']
        if row['pointer'] != '/shortdescription' or not path.startswith(('items/', 'objects/', 'bees/')):
            continue
        file = source / path
        item = parse(file.read_text(encoding='utf-8-sig')) if file.is_file() else {}
        key = item.get('itemName') or item.get('objectName')
        if not key and path.endswith('.item'):
            key = file.stem
        if key:
            names[key] = row['tr']
    checked = 0
    for path, messages in quests.items():
        file = source / path
        if not file.is_file():
            continue
        template = parse(file.read_text(encoding='utf-8-sig'))
        config = template.get('scriptConfig', {})
        # A completed quest or a disabled turn-in prompt cannot guide a player.
        active = [messages.get('/text', '')]
        if config.get('requireTurnIn'):
            active.append(messages.get(TURN_IN, ''))
        elif template.get('script') == '/quests/scripts/main.lua':
            if re.search(r'\b(?:bana|buraya|karakoluna) (?:getir\w*|göster|götür\w*)\b',
                         normalize(active[0])):
                raise ValueError('Manual delivery in an automatic quest: ' + path)
        for condition in config.get('conditions', []):
            if not isinstance(condition, dict) or not condition.get('itemName'):
                continue
            key = condition['itemName']
            # The hidden objective in this story quest would reveal the boss.
            if path.endswith('/shoggoth_defeat.questtemplate') and key == 'shoggothflesh':
                continue
            if key not in names or not occurs(names[key], normalize(' '.join(active))):
                raise ValueError(f'Quest target name mismatch: {path} {key} {names.get(key)}')
            checked += 1
    return checked


def check_quest_hints(load, rows):
    """Check recipe instructions independently of English dialogue and path names."""
    texts = {(r['asset'], r['pointer']): normalize(r['tr']) for r in rows}

    def hint(quest, required, forbidden=(), field='/text'):
        path = QUEST + quest + '.questtemplate'
        text = texts.get((path, field), '')
        if (not all(occurs(name, text) for name in required)
                or any(occurs(name, text) for name in forbidden)):
            raise ValueError('Quest production hint changed: ' + path + field)

    station = 'objects/crafting/powerstation/powerstation.object'
    first = load(station)['upgradeStages'][0]
    if ('powerstation1' not in first['interactData']['filter'] or
            texts.get((station, '/upgradeStages/0/itemSpawnParameters/shortdescription'))
            != normalize('Elektronik Merkezi')):
        raise ValueError('Electronics Center tier changed')
    for path, (_, _, _, group, _) in RECIPES.items():
        if group == 'powerstation1':
            hint('science/' + path, ['Elektronik Merkezi'], ['Otomatik Birleştirici'])

    # Both basic machines use the first output column. Ten logs give five methanol.
    for machine in ('handmill', 'extractionlab'):
        if load(f'objects/crafting/{machine}/{machine}.object')['fu_stationTechLevel'] != 1:
            raise ValueError('Extractor tier changed: ' + machine)
    recipes = load('objects/generic/extractionlab_recipes.config')
    for material, amount, product, yield_count in (
            ('logblock', 2, 'methanol', 1), ('liquidwater', 10, 'fu_hydrogen', 2),
            ('corn', 1, 'liquidoil', 1), ('calichewall', 6, 'iodine', 1),
            ('dirtmaterial', 50, 'fu_nitrogen', 1)):
        matches = [r['outputs'].get(product) for r in recipes if r.get('inputs') == {material: amount}]
        if len(matches) != 1 or not isinstance(matches[0], list) or matches[0][0] != yield_count:
            raise ValueError('Extraction recipe changed: ' + material)
    hint('tutorial/extractor/extractor1', ['20 Kütük', '10 Metanol'])
    for number in range(2, 6):
        quest = f'tutorial/extractor/extractor{number}'
        template = load(QUEST + quest + '.questtemplate')
        config = template['scriptConfig']
        conditions = config['conditions']
        if (config.get('requireTurnIn') or len(conditions) != 1 or
                conditions[0].get('itemName') != 'fuscienceresource' or
                conditions[0].get('count') != 5 or conditions[0].get('consume')):
            raise ValueError('Research objective changed: ' + quest)
        hint(quest, ['Araştırma', 'en az beş' if number < 4 else 'en az 5'])

    for product, group, ingredients in (
            ('grapemash', 'winepress', dict(grapes=1, darkwoodmaterial=1, liquidwater=1)),
            ('darkmalt', 'campfire', dict(malt=1)),
            ('honeybucket', 'boozekit', dict(darkwoodmaterial=1, fu_liquidhoney=5)),
            ('beer', 'fermenter', dict(wort=1, hops=2, fu_carbondioxide=2, yeastwater=1, bottle=2))):
        recipe = load('recipes/starbooze/booze/' + product + '.recipe')
        if (group not in recipe['groups'] or recipe['output']['item'] != product
                or len(recipe['input']) != len(ingredients)
                or {i['item']: i['count'] for i in recipe['input']} != ingredients):
            raise ValueError('Brewing recipe changed: ' + product)
    hint('outpost/booze/2brew_c', ['Meyve Presi', 'Üzüm', 'Kereste', 'Su'], ['Şişe'])
    hint('outpost/booze/4malt', ['Kamp Ateşi', 'Koyu Malt'], ['Fırın'], '/completionText')
    hint('outpost/booze/9merrymead', ['Bal Dolu Kova', 'İçki Kiti', 'Fermentör'])


PLACER = 'interface/scripted/fu_matmodplacer/fu_matmodplacer.config'
# Base-game items whose names come from the companion Turkish translation.
BASE_NAMES = {
    'aegisaltore': 'Aegisalt Cevheri',
    'coalore': 'Kömür',
    'copperore': 'Bakır Cevheri',
    'solidfuel': 'Kristal Erchius Yakıtı',
    'goldore': 'Altın Cevheri',
    'ironore': 'Demir Cevheri',
    'silverore': 'Gümüş Cevheri',
    'tungstenore': 'Tungsten Cevheri',
    'uraniumore': 'Uranyum Cevheri',
    'bone': 'Kemik',
}
# These are inventory IDs, not ore names. The UI search uses the display name.
SEARCH_NAMES = {
    'corruptionore': 'Lasombrium Cevheri',
    'solarishard': 'Lunari Parçası',
    'magnesiumore': 'Manyezit',
    'nocxiumore': 'Ham Nocxium',
    'blooddiamond': 'Plazmik Kristal',
    'protociteore': 'Protocite',
    'prisiliteore': 'Prizma Parçası',
    'moonstoneore': 'Telebrium Kristali',
}


def check_placer(load, rows):
    index = {(r['asset'], r['pointer']): COLOR.sub('', r['tr']).strip() for r in rows}
    mods = load(PLACER)['matMods']
    needed = {mod['fuel'] for mod in mods if 'fuel' in mod}
    labels = dict(BASE_NAMES)
    for row in rows:
        asset, pointer = row['asset'], row['pointer']
        if pointer != '/shortdescription':
            continue
        if asset.startswith(('items/generic/crafting/', 'items/generic/other/', 'objects/gels/')):
            key = asset.rsplit('/', 1)[-1].split('.')[0]
            if key in needed:
                item = None if row.get('qa', {}).get('layered_source') else load(asset)
                if item is not None and item.get('itemName', item.get('objectName')) != key:
                    raise ValueError('Placement item ID changed: ' + asset)
                labels[key] = index[asset, pointer]
    count = 0
    for i, mod in enumerate(mods):
        if 'fuel' not in mod:
            continue
        key = mod['fuel']
        base = f'/matMods/{i}/'
        text = index.get((PLACER, base + 'description'), '')
        match = re.search(r'Yerleştirmek için (.+) gerekir\.$', text)
        if not match or match[1] != labels.get(key):
            raise ValueError(f'Placement ingredient mismatch: {i} {key} {labels.get(key)}')
        if key in SEARCH_NAMES and index.get((PLACER, base + 'name')) != SEARCH_NAMES[key]:
            raise ValueError(f'Placement search label mismatch: {i} {key}')
        count += 1
    if count != 61:
        raise ValueError('Placement source scope changed')
    return count


def check_guide_names(rows):
    # Keep these unmarked references searchable, including the research price.
    checks = {
        ('zb/researchTree/fu_geology.config', '/strings/research/metals_prisilite/1'): 'Prizma Parçası',
        ('dialog/converse.config', '/converse/apex/radien/7'): 'Aether Donutu',
        ('codex/documents/networkguide.codex', '/contentPages/9'): 'Sinyal Tekrarlayıcı',
        ('codex/documents/networkguide.codex', '/contentPages/15'): 'Sinyal Tekrarlayıcı',
        ('codex/documents/scienceoutpost_kevin.codex', '/contentPages/84'): 'Ekşimiş Süt ve Arılar',
        ('codex/documents/scienceoutpost_khe.codex', '/contentPages/5'): 'Ekşimiş Süt ve Arılar',
    }
    for part in ('head', 'chest', 'legs'):
        checks['items/armors/tier5/fuwarphunter/fuwarphunter.' + part, '/description'] = 'Madencilik Lazeri'
    names = {COLOR.sub('', r['tr']).strip() for r in rows if r['pointer'] == '/shortdescription'}
    texts = {(r['asset'], r['pointer']): r['tr'] for r in rows}
    for key, label in checks.items():
        if label not in names or not occurs(label, normalize(texts.get(key, ''))):
            raise ValueError(f'Guide inventory mismatch: {key} {label}')


def check_research_costs(load, rows):
    from companion_labels import COST_FIELDS, COST_IDS

    by_key = {(r['asset'], r['pointer']): (r['en'], r['tr']) for r in rows}
    for key, expected in COST_FIELDS.items():
        if by_key.get(key) != expected:
            raise ValueError('Research inventory field mismatch: ' + repr(key))
    costs = []
    for asset in sorted({r['asset'] for r in rows if r['asset'].startswith('zb/researchTree/')
                         and r['pointer'].startswith('/strings/research/')}):
        for tree in load(asset)['researchTree'].values():
            for node, info in tree.items():
                if (asset, f'/strings/research/{node}/0') not in by_key:
                    raise ValueError('Missing research title: ' + node)
                costs.extend(info.get('price', []))
    ids = {item for item, quantity in costs}
    if len(costs) != 911 or len(ids) != 239 or not set(COST_IDS.values()) <= ids:
        raise ValueError('Research cost scope changed')
    for row in rows:
        asset = row['asset']
        if (asset in COST_IDS and row['pointer'] == '/shortdescription'
                and not row.get('qa', {}).get('layered_source')):
            config = load(asset)
            if config.get('itemName', config.get('objectName')) != COST_IDS[asset]:
                raise ValueError('Research inventory ID mismatch: ' + asset)
    return len(costs)
