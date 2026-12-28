"""Regression checks for the Environmental Data Panel and its companion objects."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import production_cards as cards
from generate_v127 import FIELDS


class BunkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = cards._read_pinned(TOOLS, 'v127_translations.json')
        cls.files = cards.production_patches(TOOLS)

    def test_panel_fallback_and_name(self):
        groups = self.files['objects/human/bunkerpanel1/bunkerpanel1.object.patch']
        for path, en, tr in [
            ('/description', 'This panel appears to monitor some obscure environmental data.',
             'Bu panel, anlaşılması güç bazı çevresel verileri izliyor gibi.'),
            ('/shortdescription', 'Environmental Data Panel', 'Çevresel Veri Paneli'),
        ]:
            self.assertIn([dict(op='test', path=path, value=en),
                           dict(op='replace', path=path, value=tr)], groups)

    def test_all_bunker_fields_are_guarded_individually(self):
        self.assertEqual(len(self.shared['display']), 37)
        for asset, fields in self.shared['display'].items():
            self.assertEqual(set(fields), FIELDS)
            groups = self.files[asset + '.patch']
            for path, pair in fields.items():
                edits = [g for g in groups if any(op['op'] != 'test' and op['path'] == path for op in g)]
                self.assertEqual(edits, [[dict(op='test', path=path, value=pair['en']),
                                          dict(op='replace', path=path, value=pair['tr'])]])
            for group in groups:
                for op in group:
                    if op['op'] != 'test' and op['path'] not in FIELDS:
                        self.assertTrue(op['path'].startswith('/tooltipFields'))
                        self.assertEqual(op['op'], 'add')
                        self.assertTrue(group[-2]['inverse'])

    def test_location_compatibility_is_gated_and_keeps_names(self):
        batch, = self.files['quests/generated/locations.config.patch']
        self.assertEqual(batch[0], dict(op='test', path='/test', inverse=True))
        first_edit = next(i for i, x in enumerate(batch) if x['op'] != 'test')
        guards = {x['path'] for x in batch[:first_edit]}
        copies = [x for x in batch if x['op'] == 'copy']
        self.assertEqual(len({x['path'] for x in copies}), 513)
        for op in copies:
            self.assertIn(op['from'], guards)
            self.assertTrue(op['from'].endswith('/Name') and op['path'].endswith('/name'))
        roots = {op['path']: op['value'] for op in batch if op['op'] == 'add'}
        self.assertTrue(roots.keys() <= guards)
        self.assertIn('towerinvinciblemap1', roots['/volcanic'])
        self.assertIn('entrance', roots['/naturalcave'])
        self.assertTrue(all(x['op'] in ('copy', 'add') for x in batch[first_edit:]))

    def test_template_and_menu_fallbacks_only_replace_exact_text(self):
        for asset, count in [('quests/generated/templates/protect.questtemplate', 53),
                             ('quests/generated/templates/collect_gift.questtemplate', 27),
                             ('interface/windowconfig/multiplayer.config', 5)]:
            groups = self.files[asset + '.patch']
            self.assertEqual(len(groups), count)
            for test, edit in groups:
                self.assertEqual((test['op'], edit['op']), ('test', 'replace'))
                self.assertEqual(test['path'], edit['path'])
                self.assertNotEqual(test['value'], edit['value'])
                self.assertTrue(edit['value'].strip())
