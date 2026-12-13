"""Known inventory labels from Workshop 2854928268 for FU-localized items."""

# Asset -> (upstream name, catalog name, companion localization).
LABELS = {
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
