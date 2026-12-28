"""Render labels without altering item identities or unrelated translations."""
import copy
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
import production_cards as cards


class SharedDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = cards._read_pinned(TOOLS, 'v125_translations.json')
        cls.groups = cards.shared_display_batches(cls.manifest)

    def test_card_subtitles_and_untouched_mod_values(self):
        groups = self.groups['items/categories.config.patch']
        for old in ('Crafting Material', 'Üretim Materyalleri'):
            original = {'labels': {'medicine': 'Medicine', 'craftingMaterial': old,
                                   'decorative': 'Decorative', 'fuel': 'Özel Yakıt', 'modded': 'extra'}}
            self.assertEqual(build.simulate(original, groups)['labels'], {
                'medicine': 'İlaç', 'craftingMaterial': 'Üretim Malzemesi', 'decorative': 'Dekoratif',
                'fuel': 'Özel Yakıt', 'modded': 'extra'})
        self.assertTrue(all(op['path'].startswith('/labels/') for g in groups for op in g))

    def test_counters_and_item_names(self):
        player = self.groups['player.config.patch']
        hud = self.groups['interface.config.patch']
        for template in ['^green;Learned to craft: <ItemName>.', '^green;Yeni Zanaat öğrendim: <ItemName>.']:
            result = build.simulate({'blueprintUnlock': template}, player)
            self.assertEqual(result['blueprintUnlock'].replace('<ItemName>', 'Hortlak'),
                             '^green;Yeni tarif açıldı: Hortlak.')
        for old in ['^green;+<count> more^reset;', '^green;+<count>daha fazla^reset;']:
            result = build.simulate({'overflowMessageText': old}, hud)
            self.assertEqual(result['overflowMessageText'].replace('<count>', '22'), '^green;+22 daha^reset;')
        self.assertEqual(build.simulate({'blueprintUnlock': 'Custom'}, player), {'blueprintUnlock': 'Custom'})

    def test_chat_and_pet_labels(self):
        self.assertEqual(build.simulate({'gui': {'say': {'value': 'Say:'}}},
                         self.groups['interface/chat/chat.config.patch'])['gui']['say']['value'], 'Yaz:')
        stats = cards.inventory_stat_labels()
        for pair in ['companionHealthBar', 'companionAttackStat', 'companionDefenseStat']:
            self.assertIn('/paneLayout/' + pair + '/position', [op['path'] for op in stats if op['op'] == 'test'])
        self.assertEqual([op['value']['value'] for op in stats if op['op'] == 'add'
                          and op['value']['type'] == 'label'], ['SAL', 'SAV', 'CAN'])
        self.assertNotIn('’', str(self.manifest['display']))

    def test_placeholders_and_colours(self):
        for key in ('<ItemName>', '^green;'):
            broken = copy.deepcopy(self.manifest)
            row = broken['display']['player.config']['/blueprintUnlock']
            row['tr'] = row['tr'].replace(key, '')
            with self.assertRaises(ValueError):
                cards.shared_display_batches(broken)

    def test_shared_data_is_shipped_with_production_patches(self):
        actual = cards.production_patches(TOOLS)
        for key, batches in self.groups.items():
            self.assertEqual(actual[key][-len(batches):], batches)
            for test, edit in batches:
                self.assertEqual((test['op'], edit['op']), ('test', 'replace'))
                self.assertEqual(test['path'], edit['path'])
                self.assertNotEqual(test['value'], edit['value'])
        self.assertEqual(len(self.manifest['display']['items/categories.config']), 94)
