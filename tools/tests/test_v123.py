import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
from custom_assets import inspection_patches
from generate_v123 import check_inventory
from plan_translation import digest, read


class InspectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read(TOOLS / 'v123_translations.json')
        cls.rows = cls.manifest['translations']

    def test_scope_and_coverage(self):
        check_inventory(self.rows)
        self.assertEqual(digest(self.manifest), build.V123_SHA256)
        self.assertEqual(sum('/upgradeStages/' in t['pointer'] for t in self.rows), 16)
        self.assertEqual(sum(t.get('qa', {}).get('layered_source', False) for t in self.rows), 176)
        self.assertTrue(all(build.allowed(t['asset'], t['pointer']) for t in self.rows))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            check_inventory(self.rows + self.rows[:1])
        with self.assertRaisesRegex(ValueError, 'Not an inspection'):
            check_inventory([dict(self.rows[0], pointer='/description')])

    def test_ancient_console_has_distinct_voices(self):
        lines = {r['pointer']: r['tr'] for r in self.rows
                 if r['asset'].endswith('/fuancientconsole.object')}
        self.assertIn('sss', lines['/floranDescription'])
        self.assertTrue(lines['/glitchDescription'].startswith('Etkilenmiş.'))
        self.assertIn('Hele', lines['/novakidDescription'])
        self.assertEqual(len(set(lines.values())), len(lines))

    def test_scanner_variable_and_inverted_gate(self):
        names = [r for r in self.rows if '<selfname>' in r['en']]
        self.assertTrue(names)
        for row in names:
            self.assertEqual(row['en'].count('<selfname>'), row['tr'].count('<selfname>'))
        gate = [r['tr'] for r in self.rows if r['asset'].endswith('/swtjc_wp_nxor3i2h.object')]
        self.assertEqual(len(gate), 2)
        for text in gate:
            self.assertIn('NXOR', text)
            self.assertIn('2', text)
            self.assertIn('kapanır', text)

    def test_moved_clues_guard_identity_and_existing_descriptions(self):
        patches = inspection_patches(TOOLS)
        self.assertEqual(len(patches), 5)
        rows = {r['asset']: r for r in self.rows if r['pointer'] == '/slimepersonDescription'}
        for name, data in patches.items():
            old = name.replace('objects/clues/', 'objects/').removesuffix('.patch')
            row = rows[old]
            add, replace = json.loads(data)
            identity = {'op': 'test', 'path': '/objectName', 'value': Path(old).stem}
            self.assertEqual(add[0], identity)
            self.assertEqual(replace[0], identity)
            self.assertEqual(add[1], {'op': 'test', 'path': row['pointer'], 'inverse': True})
            self.assertEqual(replace[1], {'op': 'test', 'path': row['pointer'], 'value': row['en']})
            for group, op in ((add, 'add'), (replace, 'replace')):
                self.assertEqual(group[2:], [{'op': op, 'path': row['pointer'], 'value': row['tr']}])
