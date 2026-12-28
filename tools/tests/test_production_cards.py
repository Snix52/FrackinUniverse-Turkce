"""Regression checks for the small product preview and its late-bound labels."""
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import item_references
import production_cards as cards


class ProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = cards.production_patches(TOOLS)
        cls.text = cards._read_pinned(TOOLS, 'production_text.json')

    def test_text_and_display_are_guarded(self):
        self.assertEqual(len(self.text), 4578)
        extra = {}
        for version in range(126, 132):
            for asset, fields in cards._read_pinned(TOOLS, f'v{version}_translations.json')['display'].items():
                # The same field may have distinct English and companion-mod
                # guards, but each source value must select only one translation.
                for key, pair in fields.items():
                    for source in {pair['en'], pair.get('also', pair['en'])}:
                        self.assertNotIn((asset, key, source), extra)
                        extra[asset, key, source] = pair['tr']
        # Both representations of material 6223 now use the main catalog.
        self.assertNotIn('items/materials/nightarpurplewall.matitem', self.text)
        self.assertEqual(len({a.casefold() for a in self.files}), len(self.files))
        for asset, record in self.text.items():
            groups = self.files[asset + '.patch']
            for ops in groups:
                self.assertEqual(ops[0]['op'], 'test')
                for op in ops:
                    if op['op'] == 'test':
                        continue
                    key = op['path']
                    if (asset, key, ops[0].get('value')) in extra:
                        expected = extra[asset, key, ops[0]['value']]
                        self.assertEqual(ops, [dict(op='test', path=key, value=ops[0]['value']),
                                               dict(op='replace', path=key, value=expected)])
                    elif key in record.get('text', {}):
                        source, target = record['text'][key]
                        self.assertEqual(ops[0]['path'], key)
                        sources = [source] + record.get('aliases', {}).get(key, [])
                        self.assertIn(ops[0]['value'].splitlines(), [s.splitlines() for s in sources])
                        self.assertEqual(op['value'], target)
                    elif key == '/builder' and asset == 'objects/generic/sapling/sapling.object':
                        self.assertEqual(ops[0]['value'], '/items/buildscripts/buildsapling.lua')
                        self.assertEqual(op['value'], '/scripts/fu_tr_sapling.lua')
                    elif key == '/builder':
                        self.assertIn(asset.split('/')[-1], ('startershield.activeitem', 'riotshield.activeitem', 'mushroomshield.activeitem'))
                        self.assertEqual(ops[0]['value'], '/items/buildscripts/buildunrandshield.lua')
                    else:
                        self.assertIn('/tooltipFields', key)
                        self.assertEqual(op['op'], 'add')
                        self.assertTrue(ops[-2].get('inverse'))
                        self.assertEqual(ops[-2]['path'], key)

    def test_display_tokens_and_forbidden_fields(self):
        for key, tr in [('/price', 'ücret'), ('/description', 'Yüzde 12'),
                        ('/description', '^red;13%'), ('/description', '')]:
            with self.assertRaises(ValueError):
                cards._text_batches('demo', key, '^red;12%', tr)
        ops = cards._text_batches('demo', '/description', 'Test\n12%', 'Deneme\n12%')
        self.assertEqual({g[0]['value'] for g in ops}, {'Test\n12%', 'Test\r\n12%'})

    def test_preview_bounds(self):
        layouts = cards._read_pinned(TOOLS, 'production_layouts.json')
        self.assertEqual(len(layouts), 68)
        for name, widgets in layouts.items():
            ops = self.files[cards.PREFIX + name + '.itemdescription.patch']
            edits = {op['path']: op['value'] for group in ops for op in group if op['op'] != 'test'}
            for key in ('title', 'descriptionLabel'):
                if key in widgets:
                    x, y = edits['/' + key + '/position']
                    self.assertLessEqual(x + edits['/' + key + '/wrapWidth'], 138, name)
                    self.assertGreater(y, 40, name)
            if 'title' in widgets and 'subTitle' in widgets:
                self.assertGreaterEqual(edits['/title/position'][1] - edits['/subTitle/position'][1],
                                        2 * edits['/title/fontSize'])

    def test_research_and_quest_names(self):
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        rows.extend(dict(asset=a, pointer=k, en=q[0], tr=q[1])
                    for a, d in self.text.items() for k, q in d.get('text', {}).items()
                    if k.endswith('/shortdescription'))
        self.assertGreaterEqual(item_references.check_references(rows), 486)
