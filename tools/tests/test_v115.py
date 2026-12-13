"""Regression checks for names players must find and the new visible fields."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v115 as gate
from item_references import BOARD, check_references


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = gate.read(TOOLS / 'ceviriler.json')
        cls.rows = cls.catalog['translations']

    def test_oil_compatibility_does_not_change_tar_or_custom_names(self):
        from write_build_evidence import verified_patch_fields
        asset = 'items/liquids/oil.liqitem'
        row = dict(pointer='/shortdescription', en='Oil', tr='Yağ')
        patch = gate.build.translation_patch(asset, [row])
        self.assertEqual(verified_patch_fields(asset + '.patch', patch), 1)
        for name in ('Oil', 'Katran', 'Özel Ad'):
            expected = name if name == 'Özel Ad' else 'Yağ'
            self.assertEqual(gate.build.simulate(dict(shortdescription=name), patch)['shortdescription'], expected)
        for wrong in (patch + [patch[-1]], patch[::-1]):
            with self.assertRaises(ValueError):
                verified_patch_fields(asset + '.patch', wrong)
        with self.assertRaises(ValueError):
            verified_patch_fields('other.liqitem.patch', patch)

    def test_id_requires_the_inventory_name_even_in_plain_text(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            source = Path(folder)
            path = 'example.questtemplate'
            (source / path).write_text('{"scriptConfig":{"conditions":[{"itemName":"wire"}]}}')
            row = dict(asset=path, pointer='/text', tr='9 Bakır Kablo üret.')
            self.assertEqual(gate.check_gather_items(source, gate.build.parse_jsonc, [row]), 1)
            with self.assertRaisesRegex(ValueError, 'Quest target name mismatch'):
                gate.check_gather_items(source, gate.build.parse_jsonc, [dict(row, tr='9 Kablo üret.')])

    def test_known_companion_names_follow_inventory(self):
        from companion_labels import LABELS
        from write_build_evidence import verified_patch_fields
        for asset, (source, translation, alt) in LABELS.items():
            row = next(r for r in self.rows if r['asset'] == asset and r['pointer'] == '/shortdescription')
            self.assertEqual((row['en'], row['tr']), (source, translation))
            patch = gate.build.translation_patch(asset, [row])
            self.assertEqual(verified_patch_fields(asset + '.patch', patch), 1)
            self.assertEqual(gate.build.simulate(dict(shortdescription=alt), patch)['shortdescription'], translation)
            self.assertEqual(gate.build.simulate(dict(shortdescription='Özel'), patch)['shortdescription'], 'Özel')

    def test_alternate_upgrade_and_inventory_labels_are_field_specific(self):
        from companion_labels import STAGE_LABELS
        from write_build_evidence import verified_patch_fields
        index = {(r['asset'], r['pointer']): r for r in self.rows}
        for key, (source, label, alternate) in STAGE_LABELS.items():
            asset, path = key
            row = index[key]
            patch = gate.build.translation_patch(asset, [row])
            self.assertEqual((row['en'], row['tr']), (source, label))
            self.assertEqual(verified_patch_fields(asset + '.patch', patch), 1)
            for value in (source, alternate, 'Özel ad'):
                fixture = {}
                gate.build.seed(fixture, path, value)
                result = gate.build.simulate(fixture, patch)
                self.assertEqual(gate.build.read_at(result, path), value if value == 'Özel ad' else label)
            with self.assertRaises(ValueError):
                verified_patch_fields('other.object.patch', patch)

    def test_guide_and_bonus_names_follow_inventory(self):
        from item_references import check_guide_names
        check_guide_names(self.rows)
        for term in ('Madencilik Lazeri', 'Prizma Parçası', 'Sinyal Tekrarlayıcı',
                     'Ekşimiş Süt ve Arılar', 'Aether Donutu'):
            broken = [dict(r, tr=r['tr'].replace(term, 'Başka')) if r['pointer'] != '/shortdescription'
                      else r for r in self.rows]
            with self.subTest(term=term), self.assertRaisesRegex(ValueError, 'Guide inventory mismatch'):
                check_guide_names(broken)

    def test_placement_checks_the_requirement_after_the_flavour_text(self):
        from item_references import PLACER, check_placer
        descriptions = [r for r in self.rows if r['asset'] == PLACER and
                        r['pointer'] == '/matMods/90/description']
        self.assertEqual(len(descriptions), 1)
        mods = [{} for _ in range(130)]
        mods[90] = {'fuel': 'nocxiumore'}
        load = lambda asset: {'matMods': mods} if asset == PLACER else {'itemName': 'nocxiumore'}
        item = dict(asset='items/generic/crafting/nocxiumore.item',
                    pointer='/shortdescription', tr='Ham Nocxium')
        broken = dict(descriptions[0], tr='Ham Nocxium. Yerleştirmek için Nocxium Cevheri gerekir.')
        with self.assertRaisesRegex(ValueError, 'Placement ingredient mismatch: 90 nocxiumore'):
            check_placer(load, [item, broken])

    def test_router_buttons_match_help_and_guide(self):
        import qa_integrity as qa
        router = 'interface/kheAA/kheAA_router/kheAA_routerGui'
        captions = {r['pointer']: r['tr'] for r in self.rows if r['asset'] == router + '.config'}
        guide = {r['pointer']: r['tr'] for r in self.rows
                 if r['asset'] == 'codex/documents/networkguide.codex'}
        raw = qa.validate_raw(gate.read(TOOLS / 'raw_text_translations.json'),
                              gate.read(TOOLS / 'rules/text_integrity.json'), qa.validate_format)
        help_text = [r['tr'] for r in raw if r['asset'] == router + '.lua']
        for slot in ('invInputSlot', 'invOutputSlot'):
            button = captions[f'/gui/{slot}/caption']
            self.assertIn(f'Kırmızı {button} düğmesi', guide['/contentPages/9'])
        for i in range(1, 6):
            button = captions[f'/gui/item{i}ButtonInvert/caption']
            self.assertIn(button, guide['/contentPages/10'])
            self.assertTrue(any(text.startswith(button + ':') for text in help_text))
        for slot in ('leaveOneItemMode', 'onlyStackMode', 'roundRobinSlotMode'):
            button = captions[f'/gui/{slot}/caption']
            self.assertTrue(any(text.startswith(button + ':') for text in help_text))

    def test_research_cost_aliases_are_guarded(self):
        from companion_labels import COST_IDS, COST_FIELDS, companion_labels
        from write_build_evidence import verified_patch_fields
        self.assertEqual(len(COST_IDS), 59)
        for (asset, path), (source, name) in COST_FIELDS.items():
            row = dict(pointer=path, en=source, tr=name)
            patch = gate.build.translation_patch(asset, [row])
            self.assertEqual(verified_patch_fields(asset + '.patch', patch), 1)
            for before in (source, *companion_labels(asset, path, source, name), 'Özel ad'):
                root = {path[1:]: before}
                result = gate.build.simulate(root, patch)
                self.assertEqual(result[path[1:]], before if before == 'Özel ad' else name)

    def test_searchable_resource_names_in_dialogue(self):
        for current, obsolete in [('Yalağa', 'Yemliğe'), ('Antik Öz', 'Kadim Öz'),
                                  ('Durasteel Külçesi', 'Çelik Külçesi')]:
            rows = [dict(row, tr=row['tr'].replace(current, obsolete))
                    if row['asset'].startswith(('quests/', 'radiomessages/')) else row
                    for row in self.rows]
            with self.subTest(current=current), self.assertRaisesRegex(ValueError, 'Inventory reference'):
                check_references(rows)

    def test_pinned_inventory(self):
        manifest = gate.read(TOOLS / 'v115_translations.json')
        gate.validate_manifest(manifest, self.catalog)
        for row in manifest['translations']:
            self.assertTrue(gate.build.allowed(row['asset'], row['pointer']))
        manifest['translations'][0]['pointer'] = '/itemName'
        with self.assertRaisesRegex(ValueError, 'drift'):
            gate.validate_manifest(manifest, self.catalog)

    def test_storage_and_armour_have_distinct_names(self):
        names = {r['tr'] for r in self.rows if r['en'] == 'Hellfire Chest'}
        self.assertEqual(names, {'Cehennem Ateşi Göğüslüğü', 'Cehennem Ateşi Sandığı'})

    def test_player_facing_names(self):
        self.assertGreaterEqual(check_references(self.rows), 416)
        for asset, en, tr, wrong in (
            ('quests/example', 'F4 Energy Rifle', 'F4 Enerji Tüfeğini', 'F4 Enerji Silahını'),
            ('zb/researchTree/example', 'Cattle Feed', 'Sığır Yemini', 'Hayvan Yemini'),
            ('radiomessages/example', 'Apiary Crafting Station', 'Arıcılık Üretim İstasyonunda', 'Arıcılık Masasında'),
        ):
            with self.subTest(en=en):
                item = next(r for r in self.rows if r['pointer'] == '/shortdescription'
                            and r['en'].replace('^cyan;', '').replace('^reset;', '') == en)
                row = dict(asset=asset, pointer='/text', en='^orange;' + en + '^reset;', tr=tr)
                self.assertEqual(check_references([item, row]), 1)
                with self.assertRaisesRegex(ValueError, 'reference mismatch'):
                    check_references([item, dict(row, tr=wrong)])

    def test_unmarked_research_names_follow_inventory(self):
        for name in ('Su Kapsülleri', 'Altın Mantarı', 'Enerji Çiçeği', 'Kabarcık Kapsüllerini',
                     'Enerji Odunu', 'yosunlar'):
            rows = [dict(r, tr=r['tr'].replace(name, 'Yanlış')) if r['asset'].startswith('zb/researchTree/')
                    else r for r in self.rows]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Research item mismatch'):
                check_references(rows)

    def test_station_and_ingredients_are_required(self):
        row = next(r for r in self.rows if r['asset'] == BOARD and r['pointer'] == '/text')
        for name in ('İmalat Tezgâhı', 'Silisyum', 'Bakır Kablo', 'Silisyum Devre Kartı'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'reference mismatch'):
                check_references([dict(r, tr=r['tr'].replace(name, 'Yanlış', 1)) if r is row else r
                                  for r in self.rows])
