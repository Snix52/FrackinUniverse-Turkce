"""Guard farm egg and quest result translations against gameplay changes."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
import production_cards as cards
from plan_translation import read
from qa_integrity import Terminology, validate_format


class FarmRewardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = cards._read_pinned(TOOLS, 'v128_translations.json')
        cls.files = cards.production_patches(TOOLS)

    def test_farm_text(self):
        rules = read(TOOLS / 'rules/text_integrity.json')
        terms = Terminology(read(TOOLS / 'locked_terms.json'))
        expected = {'/' + species + 'Description' for species in
                    ('apex', 'avian', 'floran', 'glitch', 'human', 'hylotl', 'novakid')}
        eggs = [a for a in self.data['cards'] if a.startswith('objects/farmables/eggs/')]
        self.assertEqual(len(eggs), 8)
        for asset, fields in self.data['display'].items():
            if asset in eggs:
                self.assertEqual(set(fields), expected | {'/description', '/shortdescription'})
            elif asset.startswith(('monsters/', 'items/')):
                self.assertTrue(set(fields) <= {'/description', '/shortdescription'})
            for path, pair in fields.items():
                row = dict(asset=asset, pointer=path, **pair)
                validate_format(row, rules)
                terms.validate(row)
                self.assertNotEqual(pair['en'], pair['tr'])
                for source in (pair['en'], pair.get('also', pair['en'])):
                    self.assertIn([dict(op='test', path=path, value=source),
                                   dict(op='replace', path=path, value=pair['tr'])],
                                  self.files[asset + '.patch'])

    def test_mooshi_reward_and_hatchling(self):
        egg = self.files['objects/farmables/eggs/mooshiegg/mooshiegg.object.patch']
        original = dict(shortdescription='Mooshi Egg', description='Özel açıklama', price=30,
                        spawnMonster='mooshibaby', hatchTime=4000, forceHatchTime=2000)
        self.assertEqual(build.simulate(original.copy(), egg),
                         dict(original, shortdescription='Mooshi Yumurtası'))
        calf = self.files['monsters/farming/mooshibaby/mooshibaby.monstertype.patch']
        for old in ('Fluffalo Calf', 'Fluffalo Dana'):
            self.assertEqual(build.simulate(dict(shortdescription=old), calf)['shortdescription'],
                             'Yavru Mooshi')

    def test_workstation_names_and_upgrade_control(self):
        root = 'objects/crafting/upgradeablecraftingobjects/inventorstable/'
        groups = self.files[root + 'inventorstable.object.patch']
        for i, name in enumerate(('Mucit Tezgâhı', 'Mühendis Tezgâhı', 'Mimar Tezgâhı')):
            prefix = f'/upgradeStages/{i}/interactData/paneLayoutOverride/windowtitle/'
            for key, text in [('title', name), ('subtitle', 'Üretim istasyonları')]:
                values = [op['value'] for group in groups for op in group
                          if op['op'] == 'replace' and op['path'] == prefix + key]
                self.assertEqual([s.split(';')[-1].strip() for s in values], [text])
        patch = self.files['interface/windowconfig/inventorstable.config.patch']
        button = dict(type='button', base='/interface/crafting/upgradeReady.png',
                      disabledImage='/interface/crafting/upgradeUnready.png', position=[139, 258])
        obj = dict(paneLayout=dict(btnUpgrade=button))
        result = build.simulate(obj, patch)['paneLayout']['btnUpgrade']
        self.assertEqual(result['caption'], 'YÜKSELT')
        self.assertEqual(result['position'], [139, 258])
        self.assertNotEqual(result['base'], result['disabledImage'])
        button['caption'] = 'Özel işlem'
        self.assertEqual(build.simulate(obj, patch), obj)

    def test_quest_dialog(self):
        patch = self.files['interface/windowconfig/questcomplete.config.patch']
        for bonus in ('BONUS:', 'BONUS'):
            layout = dict(imgComplete=dict(type='image', position=[37, 151],
                              file='/interface/quests/questcomplete2/questcomplete.png'),
                          imgRewards=dict(type='image', position=[80, 59],
                              file='/interface/quests/questcomplete2/rewards.png'),
                          rewardItems=dict(dimensions=[5, 1]), btnAccept=dict(caption='Okay'),
                          lblMoney=dict(value='^shadow;' + bonus + '^noshadow;'))
            result = build.simulate(dict(paneLayout=layout), patch)['paneLayout']
            self.assertEqual(result['rewardItems']['dimensions'], [5, 1])
            self.assertEqual(result['btnAccept']['caption'], 'TAMAM')
            self.assertEqual(result['lblMoney']['value'], '^shadow;PRİM:^noshadow;')
            for name, title in (('Complete', 'GÖREV TAMAMLANDI!'), ('Rewards', 'ÖDÜLLER:')):
                self.assertIs(result['img' + name]['visible'], False)
                self.assertIn(title, result['fuTr' + name]['value'])
        custom = dict(imgComplete=dict(type='image', position=[37, 151], file='/custom.png'))
        self.assertEqual(build.simulate(dict(paneLayout=custom), patch)['paneLayout'], custom)
