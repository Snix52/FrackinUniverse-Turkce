"""Regression checks for player-facing names and gameplay instructions."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import qa_integrity as qa
from generate_v119 import MANIFEST_SHA256
from plan_translation import digest, read


class ClarityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read(TOOLS / 'v119_translations.json')
        cls.policy = read(TOOLS / 'rules/text_integrity.json')
        cls.fields = {(r['asset'], r['pointer']): r for r in read(TOOLS / 'ceviriler.json')['translations']}
        for asset, data in read(TOOLS / 'production_text.json').items():
            for p, (en, tr) in data.get('text', {}).items():
                cls.fields[asset, p] = dict(asset=asset, pointer=p, en=en, tr=tr)

    def test_revision_matches_every_guarded_card_and_catalog_entry(self):
        self.assertEqual(digest(self.manifest), MANIFEST_SHA256)
        keys = set()
        preserved = []
        for section in ('translations', 'production'):
            for r in self.manifest[section]:
                key = r['asset'], r['pointer']
                self.assertNotIn(key, keys)
                keys.add(key)
                self.assertEqual(self.fields[key], r)
                if r['en'] == r['tr']:
                    preserved.append((key, r['tr']))
        self.assertEqual(preserved, [
            (('objects/arttrophies/venusdepixel/venusdepixel.object', '/shortdescription'), 'Venus de Pixel')
        ])

    def test_quest_instructions_match_the_menu_and_inventory(self):
        root = 'quests/fu_questlines/'
        spear = qa.plain(self.fields[root + 'tutorial/vinj/bonespear.questtemplate', '/text']['tr'])
        self.assertLess(spear.index('[C] ile Üretim'), spear.index('Silahlar sekmesinden'))
        self.assertIn('İlkel Mızrak', spear)
        wine = self.fields['items/generic/crafting/starbooze/wartwine.consumable', '/shortdescription']['tr']
        self.assertEqual(wine, 'Siğil Otu Şarabı')
        recipe = self.fields[root + 'outpost/booze/2brew_d.questtemplate', '/text']['tr']
        self.assertIn(wine, recipe)
        self.assertIn('2 ^orange;Siğil Otu^reset;', recipe)
        text = self.fields['zb/researchTree/fu_engineering.config', '/strings/research/shields/1']['tr']
        for part in ('Alan İşareti', 'Alan Genişletici', 'Alan Jeneratörü'):
            self.assertIn(part, text)

    def test_circuit_descriptions_and_equipment_are_not_interchangeable(self):
        def label(asset, pointer='/shortdescription'):
            return self.fields['objects/' + asset + '.object', pointer]['tr']

        for kind in ('gauss', 'laser'):
            name = 'fu_' + kind + 'turret'
            self.assertEqual(label('wired/fu_turrets/' + name + '/' + name),
                             ('Gauss' if kind == 'gauss' else 'Lazer') + ' Tareti')
        self.assertEqual(label('mission/lunarbasechair/lunarbasechair'), 'Ay Üssü Sandalyesi')
        self.assertEqual(label('mantizi/imperialbowl/imperialbowl'), 'Mantizi Kâsesi')
        self.assertEqual(label('ship/fu_thrusters/glitch/thruster_glitch1'), 'Büyük İtici (Glitch)')
        self.assertIn('1 giriş açıkken kapanır', label('wired/logic/swtjc_wp_nxor3i1h', '/description'))
        self.assertIn('OR kapısı en az 1 giriş', label('wired/logic/swtjc_wp_or3i', '/description'))
        self.assertNotEqual(label('wired/logic/countdowntimer'), label('wired/logic/swtjc_wp_countdowndelay'))

    def test_species_bonuses_and_indix_malformed_source(self):
        desc = '/charCreationTooltip/description'
        self.assertIn('Mızrak ve üç dişli mızrak', self.fields['species/merrkin.species', desc]['tr'])
        indix = self.fields['species/indix.species', desc]
        self.assertIn('+^green;25^reset;% Kritik Hasarı', indix['tr'])
        qa.validate_format(indix, self.policy)
        for wrong in ('-^green;25', '+^green;35'):
            broken = dict(indix, tr=indix['tr'].replace('+^green;25', wrong))
            with self.assertRaises(ValueError):
                qa.validate_format(broken, self.policy)
        self.assertNotIn('^reset%;', self.fields['species/viera.species', desc]['tr'])


if __name__ == '__main__':
    unittest.main()
