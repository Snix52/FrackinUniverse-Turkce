"""Regressions for equipment, upgrades and category labels."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v116 as gate
from write_build_evidence import verified_patch_fields


class EquipmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = gate.read(TOOLS / 'ceviriler.json')
        cls.manifest = gate.read(TOOLS / 'v116_translations.json')
        cls.inactive = gate.read(TOOLS / 'v116_inactive.json')
        cls.rows = cls.manifest['translations']

    def test_exact_scope(self):
        gate.validate_manifest(self.manifest, self.catalog, self.inactive)
        changed = [dict(self.rows[0], pointer='/itemName')] + self.rows[1:]
        with self.assertRaisesRegex(ValueError, 'drift'):
            gate.validate_manifest(dict(self.manifest, translations=changed), self.catalog, self.inactive)
        with self.assertRaisesRegex(ValueError, 'Inactive'):
            gate.validate_manifest(self.manifest, self.catalog, dict(self.inactive, rows=[]))

    def test_category_ids_are_never_replaced(self):
        build = gate.build
        keys = [r for r in self.rows if build.protected_category(r['pointer'], r['en'])]
        self.assertEqual(len(keys), 182)
        for r in keys:
            self.assertEqual(build.runtime_text(r), r['en'])
            self.assertEqual(build.translation_patch(r['asset'], [r]), [])
        labels = [r for r in self.rows if r['asset'] == gate.CATEGORIES]
        patch = build.translation_patch(gate.CATEGORIES, labels)
        self.assertEqual(verified_patch_fields(gate.CATEGORIES + '.patch', patch), 56)
        doc = {'labels': {'mechPart': 'Mech Component', 'mechChip': 'different mod'}}
        self.assertEqual(build.simulate(doc, patch)['labels'],
                         {'mechPart': 'Mech Parçası', 'mechChip': 'different mod'})

    def test_mixed_newlines(self):
        build = gate.build
        rows = [r for r in self.rows if r.get('qa', {}).get('source_newline_pattern')]
        self.assertEqual(len(rows), 8)
        for r in rows:
            patch = build.translation_patch(r['asset'], [r])
            variants = {batch[0]['value'] for batch in patch if batch[0]['path'] == r['pointer']}
            self.assertTrue(any('\r\n' in v and '\n' in v.replace('\r\n', '') for v in variants))
            self.assertEqual(verified_patch_fields(r['asset'] + '.patch', patch), 1)

    def test_upgrades_and_radio_use_inventory_terms(self):
        def plain(text):
            return gate.build.COLOR.sub('', text).strip(' \ue024')

        index = {(r['asset'], r['pointer']): r for r in self.catalog['translations']}
        for r in self.rows:
            if r['pointer'].endswith('/shortdescription') and 'upgradeParameters' in r['pointer']:
                base = index.get((r['asset'], '/shortdescription'))
                if base and plain(base['en']) == plain(r['en']):
                    self.assertEqual(plain(base['tr']), plain(r['tr']))
            if "X'ian" in r['en']:
                self.assertIn("X'ian", r['tr'])
            if 'Swim Boost' in r['en']:
                self.assertIn('Yüzme Takviyesi', r['tr'])
            if 'Breach ' in r['en']:
                self.assertIn('Breach ', r['tr'])
        item = index['items/generic/crafting/xibulb.item', '/shortdescription']
        radio = index['radiomessages/exploration.radiomessages', '/radienmsg/text']
        self.assertIn(plain(item['tr']), radio['tr'])

    def test_unmarked_item_references(self):
        index = {(r['asset'], r['pointer']): r for r in self.catalog['translations']}
        for item, asset, path in (
            ('items/active/grapplinghooks/autohookshot/fuautohookshot.activeitem',
             'zb/researchTree/fu_engineering.config', '/strings/research/tinkering1/1'),
            ('items/liquids/ff_mercury.liqitem',
             'radiomessages/fu_ore.radiomessages', '/pickupCinnabar/text'),
            ('tech/items/armorsphere.item',
             'radiomessages/missions.radiomessages', '/fuchallengeball1/text'),
        ):
            name = gate.build.COLOR.sub('', index[item, '/shortdescription']['tr'])
            self.assertIn(name, index[asset, path]['tr'])

    def test_tooltip_fields_match_only_known_strings(self):
        import json
        from item_tooltips import equipment_patches
        labels = gate.read(TOOLS / 'v116_tooltips.json')
        self.assertEqual(sum(map(len, labels.values())), 252)
        patches = equipment_patches(TOOLS)
        self.assertEqual(len(patches), 47)
        for asset, fields in labels.items():
            patch = json.loads(patches[asset + '.patch'])
            for pointer, (source, target, *aliases) in fields.items():
                for value in (source, *aliases, 'Özel mod başlığı'):
                    root = {}
                    gate.build.seed(root, pointer, value)
                    result = gate.build.read_at(gate.build.simulate(root, patch), pointer)
                    self.assertEqual(result, value if value == 'Özel mod başlığı' else target)

    def test_rarity_never_changes_existing_fields(self):
        from item_tooltips import V116_RARITIES
        self.assertEqual(len(V116_RARITIES), 2078)
        asset = 'items/materials/fukirhosstairs2.matitem'
        patch = [gate.build.tooltip_batch(asset)]
        base = {'rarity': 'Common', 'materialId': 6017}
        result = gate.build.simulate(base, patch)
        self.assertEqual(result.pop('tooltipFields'), {'rarityLabel': 'Yaygın'})
        self.assertEqual(result, base)
        for changed in (dict(base, rarity='Rare'), dict(base, tooltipFields={'other': 'abc'})):
            self.assertEqual(gate.build.simulate(changed, patch), changed)

    def test_equipment_rules(self):
        for r in self.rows:
            self.assertTrue(gate.build.allowed(r['asset'], r['pointer']))
            self.assertEqual(r['en'].count('\ue024'), r['tr'].count('\ue024'))
            self.assertNotIn(r['pointer'], ('/itemName', '/strings/logString'))
        self.assertGreaterEqual(gate.check_references(self.catalog['translations']), 468)


if __name__ == '__main__':
    unittest.main()
