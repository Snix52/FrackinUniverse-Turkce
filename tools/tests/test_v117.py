"""Source IDs, item names and literal-only Lua changes for v0.117."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v117 as gate
from qa_raw import LITERAL_NOTICES, validate_tokens


class NonWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = gate.read(TOOLS / 'ceviriler.json')
        cls.manifest = gate.read(TOOLS / 'v117_translations.json')

    def test_species_knockback_uses_equipment_term(self):
        for row in self.manifest['translations']:
            if row['asset'].startswith('species/'):
                self.assertEqual(row['en'].lower().count('knockback'),
                                 row['tr'].count('Geri Tepme'), row['asset'])

    def test_inventory(self):
        gate.validate_manifest(self.manifest, self.catalog)
        for field in ('translations', 'identifiers', 'retained'):
            with self.assertRaisesRegex(ValueError, 'inventory drift'):
                gate.validate_manifest(dict(self.manifest, **{field: self.manifest[field][1:]}),
                                       self.catalog)

    def test_identifiers_must_not_be_translated(self):
        for field in ('identifiers', 'retained'):
            with self.assertRaisesRegex(ValueError, 'overwritten'):
                gate.validate_manifest(self.manifest, dict(
                    translations=self.catalog['translations'] + [self.manifest[field][0]]))

    def test_recipe_requires_component_not_scenery(self):
        index = {(r['asset'], r['pointer']): r for r in self.catalog['translations']}
        key = ('codex/elder/elderbowbook.codex', '/contentPages/0')
        row = index[key]
        index[key] = dict(row, tr=row['tr'].replace('Kadim Artefakt', 'Kadim Eser'))
        with self.assertRaisesRegex(ValueError, 'Recipe name mismatch'):
            gate.check_recipes(index)

    def test_literal_notices_cannot_authorize_placeholder_edits(self):
        for asset, pointer, en, tr in LITERAL_NOTICES:
            row = dict(asset=asset, pointer=pointer, en=en, tr=tr)
            validate_tokens(row)
            for changed in (dict(row, pointer='/other'), dict(row, tr=tr + '<id>')):
                with self.assertRaisesRegex(ValueError, 'control mismatch'):
                    validate_tokens(changed)
