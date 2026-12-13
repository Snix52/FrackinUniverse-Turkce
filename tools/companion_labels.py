"""Exact inventory names from Workshop 2854928268 and Steam FU 6.5.8."""

# Asset -> (upstream name, catalog name, companion localization).
LABELS = {
    'items/generic/crafting/durasteelore.item': ('Durasteel Ore', 'Durasteel Cevheri', 'Çelik Cevheri'),
    'items/generic/crafting/feroziumore.item': ('Ferozium Ore', 'Ferozium Cevheri', 'Ferozyum Cevheri'),
    'items/generic/crafting/solariumore.item': ('Solarium Ore', 'Solarium Cevheri', 'Solaryum Cevheri'),
    'items/generic/crafting/moonstoneore.item': ('Telebrium Crystal', 'Telebrium Kristali', 'Aytaşı Cevheri'),
    'items/generic/crafting/triangliumore.item': ('Trianglium Ore', 'Trianglium Cevheri', 'Triangliyum Cevheri'),
    'items/generic/crafting/violiumore.item': ('Violium Ore', 'Violium Cevheri', 'Violyum Cevheri'),
    # Steam FU 6.5.8 uses different capitalization from the pinned Git source.
    'items/materials/penumbradirtmaterial.matitem': ('Umbral Dirt', 'Gölgeli Toprak', 'Umbral dirt'),
    'items/materials/penumbrastonematerial.matitem': ('Umbral Stone', 'Gölgeli Taş', 'Umbral stone'),
    'items/armors/backitems/breathprotection/breathprotection.back': ('Breathing EPP', "Solunum EPP'si", 'Oksijen ÇKP'),
    'items/armors/backitems/coldprotection/coldprotection.back': ('Heating EPP', "Isıtma EPP'si", 'Isıtma ÇKP Yükseltmesi'),
    'items/armors/backitems/heatprotection/heatprotection.back': ('Cooling EPP', "Soğutma EPP'si", 'Soğutma ÇKP Yükseltmesi'),
    'items/armors/backitems/lanternstick/lanternstick.back': ('Lantern Stick', 'Fener Çubuğu', 'Fener Sopası'),
    'items/armors/backitems/radiationprotection/radiationprotection.back': ('Radiation EPP', "Radyasyon EPP'si", 'Radyasyon ÇKP Yükseltmesi'),
    'items/generic/crafting/alienwoodsap.item': ('Xenophagic Substance', 'Ksenofajik Madde', 'Uzaylı Ağaç Özü'),
    'items/generic/crafting/cellmateria.item': ('Cell Material', 'Hücre Materyali', 'Hücre Malzemesi'),
    'items/generic/crafting/inferiorbrain.item': ('Inferior Brain', 'Düşük Kaliteli Beyin', 'Kalitesiz Beyin'),
    'items/generic/crafting/siliconboard.item': ('Silicon Board', 'Silisyum Devre Kartı', 'Silikon Plaka'),
    'items/generic/crafting/silverbar.item': ('Silver Bar', 'Gümüş Külçesi', 'Gümüş Külçe'),
    'items/generic/mechparts/arm/mecharmdrill.item': ('Tungsten Drill Arm', 'Tungsten Matkap Kolu', 'Matkap Meka Kolu'),
    'items/generic/mechparts/arm/mecharmshielddrone.item': ('War Ward Mech Arm', 'War Ward Mech Kolu', 'Kalkan Dron Meka Kolu'),
    'items/liquids/oil.liqitem': ('Oil', 'Yağ', 'Katran'),
    'items/materials/sand.matitem': ('Loose Silt', 'Gevşek Mil', 'Gevşek Kum'),
}


def companion_label(asset, path, source, translation):
    entry = LABELS.get(asset)
    if path == '/shortdescription' and entry and entry[:2] == (source, translation):
        return entry[2]
    return None
