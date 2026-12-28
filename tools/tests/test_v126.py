"""Guard common and species-specific inspection text independently."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import production_cards as cards
from plan_translation import read
from qa_integrity import Terminology


class SharedObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = cards.production_patches(TOOLS)
        cls.shared = cards._read_pinned(TOOLS, 'v126_translations.json')
        cls.chime = 'objects/biome/dark/shadowchimes/shadowchimes.object'

    def test_reported_fallback_and_name(self):
        patches = self.files[self.chime + '.patch']
        for key, en, tr in [
            ('/description', 'Many find the gentle ringing of wind chimes like these quite soothing.',
             'Böyle rüzgâr çanlarının hafif tınısı çoğu kişiye huzur verir.'),
            ('/shortdescription', 'Wind Chimes', 'Rüzgâr Çanı'),
        ]:
            self.assertIn([dict(op='test', path=key, value=en),
                           dict(op='replace', path=key, value=tr)], patches)

    def test_preserve_existing_translations_and_object_properties(self):
        inspections = 0
        for asset, fields in self.shared['display'].items():
            patches = self.files[asset + '.patch']
            for path, pair in fields.items():
                # An override at one path must not affect any other description.
                edits = [g for g in patches if any(op['path'] == path and op['op'] != 'test' for op in g)]
                self.assertEqual(edits, [[dict(op='test', path=path, value=pair['en']),
                                          dict(op='replace', path=path, value=pair['tr'])]])
                if path.endswith('Description'):
                    inspections += 1
            for group in patches:
                for op in group:
                    if op['op'] != 'test' and op['path'] not in fields:
                        self.assertTrue(op['path'].startswith('/tooltipFields')
                                        or op['path'] in ('/description', '/shortdescription'))
        self.assertEqual(inspections, 610)
        self.assertEqual(len(self.shared['cards']), 50)

    def test_wind_chimes_term_in_names_and_text(self):
        terms = Terminology(read(TOOLS / 'locked_terms.json'))
        for en in ('Wind Chimes', 'These wind chimes give off a pleasant sound.'):
            with self.assertRaisesRegex(ValueError, 'LOCKED'):
                terms.validate(dict(asset=self.chime, pointer='/description', en=en, tr='Ziller'))

    def test_wild_and_cultivated_seed_inspections(self):
        display = self.shared['display']
        wild = [a for a in display if '/wild' in a]
        self.assertEqual(len(wild), 33)
        for a in wild:
            normal = a.replace('/wild', '/')
            for path, text in display[normal].items():
                other = display[a][path]
                if text['en'] == other['en']:
                    self.assertEqual(text['tr'], other['tr'])
            for batch in self.files[normal + '.patch']:
                if batch[0]['path'] == '/shortdescription':
                    self.assertEqual(display[a]['/shortdescription']['tr'], batch[1]['value'])
        for name in ('grapesseed', 'wildgrapesseed'):
            self.assertIn([dict(op='test', path='/description', value='Grapes, natures snackfood.'),
                           dict(op='replace', path='/description', value='Üzüm, doğanın atıştırmalığı.')],
                          self.files['objects/farmables/grapes/' + name + '.object.patch'])
        self.assertIn([dict(op='test', path='/shortdescription', value='Grapes'),
                       dict(op='replace', path='/shortdescription', value='Üzüm')],
                      self.files['items/generic/produce/grapes.consumable.patch'])
