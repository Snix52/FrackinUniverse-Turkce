import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from build_validate import simulate
from generate_v129 import display_field
from production_cards import _read_pinned, production_patches, shared_display_batches


class FossilAndMaterialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = _read_pinned(TOOLS, 'v129_translations.json')
        cls.display = data['display']
        cls.files = production_patches(TOOLS)
        cls.extensions = shared_display_batches(data)

    def test_text_only_and_guarded(self):
        self.assertEqual(sum(map(len, self.display.values())), 299)
        for file, batches in self.extensions.items():
            for test, edit in batches:
                self.assertIn([test, edit], self.files[file])
                self.assertTrue(display_field(file[:-6], test['path']))
                self.assertEqual((test['op'], edit['op']), ('test', 'replace'))
                self.assertEqual(test['path'], edit['path'])
                self.assertIsInstance(edit['value'], str)
        self.assertFalse(display_field('items/rotting.config', '/rotTimeDescriptions/3/0'))
        self.assertFalse(display_field('items/fossils/small/amberfossil.item', '/price'))

    def test_fossil_sets_match_collection(self):
        collection = self.display['collections/fossils.collection']
        titles = {v['tr'] for k, v in collection.items() if k.startswith('/collectables/') and k.endswith('/title')}
        names = {row['/completeSetDescriptions/shortdescription']['tr']
                 for row in self.display.values() if '/completeSetDescriptions/shortdescription' in row}
        self.assertEqual(len(names), 23)
        self.assertEqual(names, titles)
        patch = self.files['items/fossils/humanoid/glitchfossil1.item.patch']
        old = dict(completeSetDescriptions=dict(shortdescription='Glitch Fossil', price=1500),
                   description='Özel açıklama', researchRank=40)
        out = simulate(old, patch)
        self.assertEqual(out, dict(old, completeSetDescriptions=dict(shortdescription='Glitch Fosili', price=1500)))
        self.assertEqual(simulate({}, patch), {})

    def test_material_names_match_inventory(self):
        for asset, fields in self.display.items():
            if asset.endswith('.material'):
                key = 'items/materials/' + Path(asset).stem + '.matitem'
                self.assertEqual(fields['/shortdescription']['tr'], self.display[key]['/shortdescription']['tr'])

    def test_food_preserves_intervals_and_other_mod_text(self):
        file = 'items/rotting.config'
        rows = [[n, 'Özel'] for n in (120, 300, 700, 1800, 2400, 3600, 4800, 5800, 7800, 10800, 12000, 999999)]
        for path, pair in self.display[file].items():
            rows[int(path.split('/')[2])][1] = pair['en']
        out = simulate(dict(rotTimeDescriptions=rows), self.files[file + '.patch'])['rotTimeDescriptions']
        self.assertEqual([s for s, _ in out], [s for s, _ in rows])
        self.assertEqual(sum(t == 'Özel' for _, t in out), 7)
        for path, pair in self.display[file].items():
            self.assertEqual(out[int(path.split('/')[2])][1], pair['tr'])
