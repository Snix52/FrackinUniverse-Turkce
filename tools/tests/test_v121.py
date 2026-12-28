"""Checks for the FU 6.5.8 dialogue, equipment and reader translation batch."""
from collections import Counter
from pathlib import Path
import re
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import build_validate as build
from plan_translation import read, digest


class ExtendedTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read(TOOLS / 'v121_translations.json')
        cls.rows = cls.manifest['translations']

    def test_exact_coverage(self):
        self.assertEqual(digest(self.manifest), build.V121_SHA256)
        catalog = {(r['asset'], r['pointer']): r for r in read(TOOLS / 'ceviriler.json')['translations']}
        self.assertEqual(len(self.rows), 3003)
        for row in self.rows:
            k = row['asset'], row['pointer']
            self.assertEqual(catalog[k], row)
            self.assertNotIn('/-/', row['pointer'])
            self.assertFalse(row['pointer'].endswith('/-'))
            self.assertFalse(row['pointer'].endswith('Description') and row['asset'].endswith('.object'))
            self.assertEqual(row['en'].count('\n'), row['tr'].count('\n'))
        self.assertEqual(sum(r['asset'].startswith('dialog/') for r in self.rows), 1233)
        self.assertEqual(sum(r['asset'] == 'monsters/statuses.config' for r in self.rows), 331)

    def test_reader_routes_are_untouched(self):
        readers = [r for r in self.rows if r['asset'].endswith('.sbvn')]
        self.assertEqual(sorted(Counter(r['asset'] for r in readers).values()), [187, 808])
        for row in readers:
            self.assertRegex(row['pointer'], r'^/(?:displayConfig/(?:title|subtitle)|scenes/[^/]+/(?:text|options/\d+/0))$')
            self.assertEqual(re.findall(r'[\[\]<>]', row['en']), re.findall(r'[\[\]<>]', row['tr']))

    def test_bounty_appends_do_not_touch_vanilla_duplicates(self):
        for row in self.rows:
            a, path = row['asset'], row['pointer']
            for parent, start in self.manifest['append_offsets'].get(a, {}).items():
                if not path.startswith(parent + '/'):
                    continue
                self.assertGreaterEqual(int(path[len(parent)+1:].split('/')[0]), start)
                patch = build.translation_patch(a, [row])
                fixture = {}
                build.seed(fixture, path, 'Other mod')
                self.assertEqual(build.simulate(fixture, patch), fixture)
        asset = 'quests/bounty/bounty.config'
        tiny = next(r for r in self.rows if r['asset'] == asset and r['en'] == 'Tiny ')
        self.assertEqual(tiny['pointer'], '/prefix/65')
        data = {'prefix': ['Tiny '] * 66}
        actual = build.simulate(data, build.translation_patch(asset, [tiny]))
        self.assertEqual(actual['prefix'][27], 'Tiny ')
        self.assertEqual(actual['prefix'][65], tiny['tr'])

    def test_erchius_and_food(self):
        texts = {r['pointer']: r['tr'] for r in self.rows if r['asset'].endswith('/human_mission1.questtemplate')}
        self.assertIn('20 Erchius Kristali', texts['/text'])
        self.assertIn('Penguin Pete', texts['/scriptConfig/descriptions/turnIn'])
        self.assertIn('Erchius Kristali', texts['/scriptConfig/descriptions/turnIn'])
        self.assertIn('Mech Hangarı', texts['/completionText'])
        food = [r for r in self.rows if r['asset'] == 'items/rotting.config']
        self.assertEqual(len(food), 7)
        self.assertTrue(all(re.fullmatch(r'/rotTimeDescriptions/\d+/1', r['pointer']) for r in food))


if __name__ == '__main__':
    unittest.main()
