"""Check the crafting pane independently of the inventory tooltip templates."""
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
import crafting_cards as cards


class CraftingCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = cards.crafting_patches(TOOLS)
        cls.manifest = cards._manifest(TOOLS)

    def apply(self, name, **overrides):
        index, _ = self.manifest['sources'][name]
        widgets = self.manifest['layouts'][index]
        state = {k: dict(position=v[:2], value=v[2] if len(v) == 3 else None)
                 for k, v in widgets.items()}
        state.update(overrides)
        ops = json.loads(self.files[cards.PREFIX + name + '.itemdescription.patch'])
        for check, *changes in ops:
            self.assertEqual(check['op'], 'test')
            _, widget, prop = check['path'].split('/')
            if state[widget].get(prop) != check['value']:
                continue
            for change in changes:
                self.assertIn(change['op'], ('replace', 'add'))
                _, key, field = change['path'].split('/')
                self.assertEqual(widget, key)
                self.assertIn(field, ('value', 'position', 'minSize', 'maxSize', 'hAnchor',
                                      'vAnchor', 'lineSpacing', 'fontSize', 'wrapWidth'))
                state[key][field] = change['value']
        return state

    def test_all_previews(self):
        self.assertEqual(len(self.files), 49)
        for name, (index, _) in self.manifest['sources'].items():
            result = self.apply(name)
            for key, source in self.manifest['layouts'][index].items():
                field = result[key]
                if len(source) == 3:
                    self.assertNotEqual(field['value'], source[2], (name, key))
                x, y = field['position']
                self.assertTrue(8 <= x <= 138 and 25 <= y <= 185, (name, key, x, y))
                if key == 'descriptionLabel':
                    self.assertLessEqual(x + field['wrapWidth'], 132)
                if key.endswith('TitleLabel') and y <= 114:
                    self.assertGreaterEqual(y, 51)
                    self.assertEqual(result[key.replace('TitleLabel', 'Label')]['position'][1], y)

    def test_reported_cards(self):
        axe = self.apply('hammer')
        self.assertEqual(axe['speedTitleLabel']['value'], 'Saldırı Hızı:')
        self.assertEqual(axe['damagePerShotTitleLabel']['value'], 'Vuruş Başına Hasar:')
        self.assertEqual(axe['altAbilityLabel']['hAnchor'], 'right')
        self.assertLess(axe['descriptionLabel']['position'][1], axe['altAbilityLabel']['position'][1])
        shield = self.apply('shieldnew')
        self.assertEqual(shield['levelLabelTitle']['value'], 'Kademe')
        self.assertEqual(shield['blockTitleLabel']['value'], 'Kusursuz Blok Süresi:')
        self.assertGreater(shield['descriptionLabel']['position'][1], 70)

    def test_companion_mod(self):
        label = dict(position=[21, 121], value='Özel ad')
        self.assertEqual(self.apply('hammer', speedTitleLabel=label.copy())['speedTitleLabel'], label)
        self.assertEqual(self.apply('sword', damagePerShotTitleLabel=dict(position=[16, 83], value='DPS'))
                         ['damagePerShotTitleLabel']['value'], 'Vuruş Başına Hasar:')
        for check, change in cards.category_batches():
            self.assertTrue(check['path'].startswith('/labels/'))
            self.assertEqual(check['path'], change['path'])

    def test_names_not_ids(self):
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        names = [r for r in rows if r['pointer'] == '/altAbility/name']
        self.assertEqual(len(names), 91)
        for row in names:
            asset = row['asset']
            self.assertTrue(build.allowed(asset, row['pointer']))
            self.assertFalse(build.allowed(asset, '/altAbilityType'))
            item = {'altAbility': {'name': row['en'], 'damage': 17}, 'altAbilityType': 'lance'}
            updated = build.simulate(item, build.translation_patch(asset, [row]))
            self.assertEqual(updated['altAbility'].pop('name'), row['tr'])
            self.assertEqual(updated, {'altAbility': {'damage': 17}, 'altAbilityType': 'lance'})


    def test_furnace_stages(self):
        from item_tooltips import FURNACE
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        furnace = [r for r in rows if r['asset'] == FURNACE]
        doc = {'rarity': 'Essential', 'objectName': 'craftingfurnace'}
        for row in furnace:
            build.seed(doc, row['pointer'], row['en'])
            self.assertTrue(build.allowed(FURNACE, row['pointer']))
        ops = build.translation_patch(FURNACE, furnace)
        result = build.simulate(doc, ops)
        self.assertEqual(result['shortdescription'], '^orange;İlkel Fırın^white;')
        self.assertEqual(result['rarity'], 'Essential')
        self.assertEqual(result['objectName'], 'craftingfurnace')
        self.assertEqual(result['tooltipFields']['rarityLabel'], 'Temel')
        stages = ('İlkel Fırın', 'Endüstriyel Fırın', 'Atomik Fırın', 'Fisyon Fırını')
        for index, name in enumerate(stages):
            base = '/upgradeStages/' + str(index)
            self.assertIn(name, build.read_at(result, base + '/itemSpawnParameters/shortdescription'))
            title = base + '/interactData/paneLayoutOverride/windowtitle/title'
            self.assertEqual(build.read_at(result, title).strip(), name)
        self.assertFalse(build.allowed(FURNACE, '/upgradeStages/0/interactData/upgradeMaterials'))
        other = dict(doc, tooltipFields={'rarityLabel': 'Mod'})
        self.assertEqual(build.simulate(other, ops)['tooltipFields'], other['tooltipFields'])

    def test_shared_names(self):
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        shared = [r for r in rows if r['pointer'] in ('/ability/name', '/primaryAbility/name')]
        self.assertEqual(len(shared), 268)
        for row in shared:
            self.assertTrue(build.allowed(row['asset'], row['pointer']))
            self.assertFalse(build.allowed(row['asset'], '/ability/type'))
            self.assertEqual(row['en'].count('<elementalName>'), row['tr'].count('<elementalName>'))
        terms = {r['en']: r['tr'] for r in shared}
        self.assertEqual(terms['Triple Shot'], 'Üçlü Atış')
        self.assertEqual(terms['Telebrium Burst'], 'Telebrium Patlaması')

    def test_one_path_per_asset_on_windows(self):
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        paths = {r['asset'] for r in rows}
        self.assertEqual(len(paths), len({p.casefold() for p in paths}))
