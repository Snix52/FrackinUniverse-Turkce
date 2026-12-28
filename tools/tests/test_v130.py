import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from build_validate import simulate
from generate_v130 import (CHIP, CRATE, DEED, FROGG, LIGHT, MANUAL, MANIFOLD,
                           STOCK, STORE, TITLE, VENDOR, allowed_fields)
from plan_translation import read
from production_cards import _read_pinned, production_patches, shared_display_batches


class ScrapYardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = _read_pinned(TOOLS, 'v130_translations.json')
        cls.display = cls.data['display']
        cls.guarded = shared_display_batches(cls.data)
        cls.files = production_patches(TOOLS)

    def test_stock_names_and_prices(self):
        rows = [(f'objects/wreck/{i}/{i}.object', name, price) for i, name, price in [
            ('wreckbed', 'Harap Yatak', 125), ('wreckdoor', 'Harap Kapı', 95),
            ('wrecklocker', 'Harap Dolap', 85), ('wreckchair', 'Harap Sandalye', 75),
            ('wrecktable', 'Harap Masa', 55), ('wrecksmalltable', 'Küçük Harap Masa', 60)]]
        rows += [(LIGHT, 'Kırmızı Lamba', 60), (CRATE, 'Paslı Kasa', 110), (CHIP, 'Araç Çipi', 100)]
        for a, name, price in rows:
            with self.subTest(asset=a):
                data = dict(shortdescription=self.display[a]['/shortdescription']['en'], price=price)
                self.assertEqual(simulate(data, self.files[a+'.patch']),
                                 dict(shortdescription=name, price=price))
        by_id = {Path(a).stem: a for a in self.display if not a.endswith('.material')}
        self.assertFalse(set(STOCK[:-1]) - by_id.keys())
        # The quest reward is FU-native and lives in the main catalog.
        manifold = [r['tr'] for r in read(TOOLS/'ceviriler.json')['translations']
                    if r['asset'] == MANIFOLD and r['pointer'] == '/shortdescription']
        self.assertEqual(manifold, ['Warp Manifoldu'])

    def test_keep_unrelated_edits_and_item_data(self):
        def fixture(rows, version):
            doc = {}
            for key, pair in rows.items():
                value = 'Özel metin' if version == 'custom' else pair.get(version, pair['en'])
                parts = key[1:].split('/')
                if parts[0] == 'contentPages':
                    doc.setdefault('contentPages', [None] * 3)[int(parts[1])] = value
                else:
                    parent = doc
                    for name in parts[:-1]:
                        parent = parent.setdefault(name, {})
                    parent[parts[-1]] = value
            return doc

        for asset, rows in self.display.items():
            with self.subTest(asset=asset):
                self.assertEqual(set(rows), allowed_fields(asset))
                patch = self.guarded[asset + '.patch']
                for group in patch:
                    self.assertIn(group, self.files[asset+'.patch'])
                for version in ('en', 'also'):
                    self.assertEqual(simulate(fixture(rows, version), patch), fixture(rows, 'tr'))
                custom = fixture(rows, 'custom')
                self.assertEqual(simulate(custom.copy(), patch), custom)
                self.assertEqual(simulate({}, patch), {})

    def test_frogg_product_and_controls(self):
        doc = dict(shortdescription='^yellow;Colony Deed', rarity='Common',
                   objectName='colonydeed', price=750, tooltipFields={'custom': 7})
        out = simulate(doc, self.files[DEED + '.patch'])
        self.assertEqual(out, {**doc, 'shortdescription': '^yellow;Koloni Tapusu',
                               'tooltipFields': {'custom': 7, 'rarityLabel': 'Yaygın'}})
        self.assertEqual(self.display[FROGG][TITLE + 'title']['tr'], 'Frögg Mobilya')
        labels = {'lblSchematics': '^#b9b5b2;TOPLAMA', 'lblProducttitle': '^#b9b5b2;ADET',
                  'lblDeeds': 'İşler', 'lblProduct': 'KARŞILANABİLİNEN'}
        doc = {'paneLayout': {k: dict(value=v) for k, v in labels.items()}}
        layout = simulate(doc, self.files[STORE + '.patch'])['paneLayout']
        self.assertEqual([layout[k]['value'] for k in labels],
                         ['^#b9b5b2;KOLEKSİYON', '^#b9b5b2;ÜRÜN', 'Tapular', 'ALABİLDİKLERİM'])
        book = simulate({'itemConfig': dict(rarity='Common', price=25)}, self.files[MANUAL + '.patch'])
        self.assertEqual(book, {'itemConfig': dict(rarity='Common', price=25,
                                                  tooltipFields={'rarityLabel': 'Yaygın'})})

    def test_card_only_patches_preserve_overrides(self):
        cards = self.data['cards']
        for asset in cards.keys() - self.display.keys():
            with self.subTest(asset=asset):
                doc = dict(rarity=cards[asset]['rarity'], shortdescription='Özel ad',
                           tooltipFields={'rarityLabel': 'Özel etiket'}, price=50)
                self.assertEqual(simulate(doc, self.files[asset + '.patch']), doc)

    def test_container_labels_and_merchant(self):
        for stem, slots in [('wrecklocker', 16), ('wreckcrate1', 16), ('scorchedcitycrate', 24)]:
            a = next(a for a in self.display if Path(a).stem == stem)
            doc = dict(rarity='Common', slotCount=slots, tooltipFields=dict(custom='Özel'))
            out = simulate(doc, self.files[a+'.patch'])
            self.assertEqual(out['slotCount'], slots)
            self.assertEqual(out['tooltipFields']['slotCountLabel'], f'{slots} yuva')
            self.assertEqual(out['tooltipFields']['custom'], 'Özel')
        goods = [dict(item=name, price=i+1) for i, name in enumerate(STOCK)]
        vendor = dict(shortdescription='Welding Penguin', interactData=dict(items=goods))
        out = simulate(vendor, self.files[VENDOR+'.patch'])
        self.assertEqual(out['interactData']['items'], goods)
        self.assertEqual(out['shortdescription'], 'Kaynakçı Penguen')


if __name__ == '__main__':
    unittest.main()
