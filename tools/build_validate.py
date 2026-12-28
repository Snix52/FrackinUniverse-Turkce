#!/usr/bin/env python3
"""FU TÜRKÇE patch üretim ve statik doğrulama aracı.

Python 3.11+, yalnızca standart kütüphane.
Türkçe Unicode zorunludur; ASCII yedek sürüm bilinçli olarak desteklenmez.
"""
from __future__ import annotations
from companion_labels import companion_labels, COST_FIELDS
import argparse, copy, hashlib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from rule_data import rule as load_rule, protected_category
from qa_integrity import numeric_source, validate_project
from qa_raw import verify_source_blob, validate_manifest_pin
from write_build_evidence import verify_source, record_validation
from custom_assets import load_custom_assets
from character_layout import layout_batches
from item_tooltips import FURNACE, V114_MANIFEST, LABEL_ASSETS, V114_TOOLTIPS, tooltip_batch

COLOR=re.compile(r'\^[^;\s]*;')
CONTROL=re.compile(r'\[(?![^\]]*\^)[^\]]+\]|<[^>]+>')
NUMBER=re.compile(r'\d+(?:[.,]\d+)?')
SIGNED_NUMBER=re.compile(r'[+-]\s*%?\s*\d+(?:[.,]\d+)?')
ICON=re.compile(r'[\uE000-\uF8FF]')
PRINTF=re.compile(r'%(?!Electric\b|Elektrik\b)(?:\d+\$)?[-+0#]*(?:\d+|\*)?(?:\.\d+|\.\*)?(?:hh|h|ll|l|L|z|j|t)?[diuoxXfFeEgGaAcspn%]')
BRACE_PLACEHOLDER=re.compile(r'\{(?:\d+|[A-Za-z_][A-Za-z0-9_.:-]*)\}')
DOLLAR_PLACEHOLDER=re.compile(r'\$(?:\{[A-Za-z_][A-Za-z0-9_.:-]*\}|[A-Za-z_][A-Za-z0-9_.:-]*)')
ASCII_PAREN=re.compile(r'\([ -~]*[A-Za-z][ -~]*\)')
LOWERCASE_MECH=re.compile(r'\bmech\b')

# Geriye dönük LQA'da yakalanan ve tekrar projeye sızmaması gereken Türkçe hatalar.
BAD_TR_PATTERNS = load_rule('BAD_TR_PATTERNS')

# FU 6.5.8 pinned kaynağında strings.research altında dursa da aktif researchTree
# düğümüne bağlı olmayan metinler. Oyuncuya görünmedikleri için yamaya alınmaz.
NONVISIBLE_QUEST_ASSETS = load_rule('NONVISIBLE_QUEST_ASSETS')

SCIENCE_EXTERNAL_QUEST_ASSETS = load_rule('SCIENCE_EXTERNAL_QUEST_ASSETS')

# v0.18: objects/power, objects/bees ve objects/scienceoutpost altındaki 57
# aday runtime tarifleri, araştırma düğümleri, dükkânlar ve Tiled yerleşimleriyle
# denetlendi. Aşağıdaki 47 asset gerçekten erişilebilir; kalan 10 asset bilinçli
# olarak dışarıda tutulur.
V018_OBJECT_ASSETS = load_rule('V018_OBJECT_ASSETS')

V018_DEAD_OBJECT_ASSETS = load_rule('V018_DEAD_OBJECT_ASSETS')

V018_CHAT_OPTION_ASSETS = load_rule('V018_CHAT_OPTION_ASSETS')

# v0.19: items/generic/crafting altındaki daha önce kapsanmayan 261 adayın
# runtime bağlantıları denetlendi. 235 etkin asset yalnızca envanter adı ve
# açıklama alanlarıyla kapsanır. Aşağıdaki 26 asset etkin tarif/ganimet/görev
# akışına bağlı değildir ya da yalnız deprecated kayıt temizliği içindir.
V019_DEAD_CRAFTING_ITEM_ASSETS = load_rule('V019_DEAD_CRAFTING_ITEM_ASSETS')

# v0.20: FU ana görev aileleri dışındaki 97 questtemplate adayı runtime
# başlangıçları, pickupQuestTemplates, NPC offeredQuests, SAIL görevleri,
# Tiled yerleşimleri ve görev ödülleri üzerinden denetlendi. Aşağıdaki 29
# görev oyuncuya gerçekten ulaşır; yalnızca görünür görev metni alanları
# yerelleştirilir.
V020_ACTIVE_QUEST_ASSETS = load_rule('V020_ACTIVE_QUEST_ASSETS')

# Kaynakta bulunmasına rağmen normal oyuncu akışına bağlı olmayan v0.20
# adayları. Optional Hardmode'un başlangıcı NPC dosyasında devre dışıdır;
# çoğu eski teknoloji görevi techshop tarafından başlatılmaz; görünmez
# takip/fix görevleri de oyuncu metni üretmez.
V020_INACTIVE_QUEST_ASSETS = load_rule('V020_INACTIVE_QUEST_ASSETS')

_V072_MANIFEST = json.loads(Path(__file__).with_name('v072_translations.json').read_text(encoding='utf-8'))
V072_DIALOGUE_FIELDS = {(r['asset'], r['pointer']) for r in _V072_MANIFEST['translations']}
if len(V072_DIALOGUE_FIELDS) != 404 or len(_V072_MANIFEST['translations']) != 404:
    raise ValueError('v0.72 dialogue manifest field inventory drift')

_V073_MANIFEST = json.loads(Path(__file__).with_name('v073_translations.json').read_text(encoding='utf-8'))
V073_DIALOGUE_FIELDS = {(r['asset'], r['pointer']) for r in _V073_MANIFEST['translations']}
if len(V073_DIALOGUE_FIELDS) != 400 or len(_V073_MANIFEST['translations']) != 400:
    raise ValueError('v0.73 dialogue manifest field inventory drift')

_V074_MANIFEST = json.loads(Path(__file__).with_name('v074_translations.json').read_text(encoding='utf-8'))
V074_DIALOGUE_FIELDS = {(r['asset'], r['pointer']) for r in _V074_MANIFEST['translations']}
if len(V074_DIALOGUE_FIELDS) != 34 or len(_V074_MANIFEST['translations']) != 34:
    raise ValueError('v0.74 dialogue manifest field inventory drift')

_V075_MANIFEST = json.loads(Path(__file__).with_name('v075_translations.json').read_text(encoding='utf-8'))
V075_DIALOGUE_FIELDS = {(r['asset'], r['pointer']) for r in _V075_MANIFEST['translations']}
if len(V075_DIALOGUE_FIELDS) != 400 or len(_V075_MANIFEST['translations']) != 400:
    raise ValueError('v0.75 dialogue manifest field inventory drift')

_V076_MANIFEST = json.loads(Path(__file__).with_name('v076_translations.json').read_text(encoding='utf-8'))
V076_DIALOGUE_FIELDS = {(r['asset'], r['pointer']) for r in _V076_MANIFEST['translations']}
if len(V076_DIALOGUE_FIELDS) != 400 or len(_V076_MANIFEST['translations']) != 400:
    raise ValueError('v0.76 dialogue manifest field inventory drift')

_V077_MANIFEST = json.loads(Path(__file__).with_name('v077_translations.json').read_text(encoding='utf-8'))
V077_CREW_FIELDS = {(r['asset'], r['pointer']) for r in _V077_MANIFEST['translations']}
if len(V077_CREW_FIELDS) != 400 or len(_V077_MANIFEST['translations']) != 400:
    raise ValueError('v0.77 crew manifest field inventory drift')

_V078_MANIFEST = json.loads(Path(__file__).with_name('v078_translations.json').read_text(encoding='utf-8'))
V078_CREW_FIELDS = {(r['asset'], r['pointer']) for r in _V078_MANIFEST['translations']}
if len(V078_CREW_FIELDS) != 301 or len(_V078_MANIFEST['translations']) != 301:
    raise ValueError('v0.78 crew manifest field inventory drift')

_V079_MANIFEST = json.loads(Path(__file__).with_name('v079_translations.json').read_text(encoding='utf-8'))
V079_OUTPOST_FIELDS = {(r['asset'], r['pointer']) for r in _V079_MANIFEST['translations']}
if len(V079_OUTPOST_FIELDS) != 342 or len(_V079_MANIFEST['translations']) != 342:
    raise ValueError('v0.79 outpost manifest field inventory drift')

_V080_MANIFEST = json.loads(Path(__file__).with_name('v080_translations.json').read_text(encoding='utf-8'))
V080_RADIO_FIELDS = {(r['asset'], r['pointer']) for r in _V080_MANIFEST['translations']}
if len(V080_RADIO_FIELDS) != 350 or len(_V080_MANIFEST['translations']) != 350:
    raise ValueError('v0.80 radio manifest field inventory drift')

_V081_MANIFEST = json.loads(Path(__file__).with_name('v081_translations.json').read_text(encoding='utf-8'))
V081_RADIO_FIELDS = {(r['asset'], r['pointer']) for r in _V081_MANIFEST['translations']}
if len(V081_RADIO_FIELDS) != 350 or len(_V081_MANIFEST['translations']) != 350:
    raise ValueError('v0.81 radio manifest field inventory drift')

_V082_MANIFEST = json.loads(Path(__file__).with_name('v082_translations.json').read_text(encoding='utf-8'))
V082_RADIO_FIELDS = {(r['asset'], r['pointer']) for r in _V082_MANIFEST['translations']}
if len(V082_RADIO_FIELDS) != 133 or len(_V082_MANIFEST['translations']) != 133:
    raise ValueError('v0.82 radio manifest field inventory drift')

_V083_MANIFEST = json.loads(Path(__file__).with_name('v083_translations.json').read_text(encoding='utf-8'))
V083_MOB_FIELDS = {(r['asset'], r['pointer']) for r in _V083_MANIFEST['translations']}
if len(V083_MOB_FIELDS) != 66 or len(_V083_MANIFEST['translations']) != 66:
    raise ValueError('v0.83 mob manifest field inventory drift')

_V084_MANIFEST = json.loads(Path(__file__).with_name('v084_translations.json').read_text(encoding='utf-8'))
V084_DUNGEON_FIELDS = {(r['asset'], r['pointer']) for r in _V084_MANIFEST['translations']}
if len(V084_DUNGEON_FIELDS) != 65 or len(_V084_MANIFEST['translations']) != 65:
    raise ValueError('v0.84 dungeon manifest field inventory drift')

_V085_MANIFEST = json.loads(Path(__file__).with_name('v085_translations.json').read_text(encoding='utf-8'))
V085_NIGHTAR_FIELDS = {(r['asset'], r['pointer']) for r in _V085_MANIFEST['translations']}
if len(V085_NIGHTAR_FIELDS) != 58 or len(_V085_MANIFEST['translations']) != 58:
    raise ValueError('v0.85 Nightar manifest field inventory drift')

_V086_MANIFEST = json.loads(Path(__file__).with_name('v086_translations.json').read_text(encoding='utf-8'))
V086_SNOWCRASH_FIELDS = {(r['asset'], r['pointer']) for r in _V086_MANIFEST['translations']}
if len(V086_SNOWCRASH_FIELDS) != 53 or len(_V086_MANIFEST['translations']) != 53:
    raise ValueError('v0.86 Snow Crash manifest field inventory drift')

_V087_MANIFEST = json.loads(Path(__file__).with_name('v087_translations.json').read_text(encoding='utf-8'))
V087_VOLCANOBASE_FIELDS = {(r['asset'], r['pointer']) for r in _V087_MANIFEST['translations']}
if len(V087_VOLCANOBASE_FIELDS) != 48 or len(_V087_MANIFEST['translations']) != 48:
    raise ValueError('v0.87 Volcano Base manifest field inventory drift')

_V088_MANIFEST = json.loads(Path(__file__).with_name('v088_translations.json').read_text(encoding='utf-8'))
V088_ANCIENTTEMPLE_FIELDS = {(r['asset'], r['pointer']) for r in _V088_MANIFEST['translations']}
if len(V088_ANCIENTTEMPLE_FIELDS) != 48 or len(_V088_MANIFEST['translations']) != 48:
    raise ValueError('v0.88 Ancient Temple manifest field inventory drift')

_V089_MANIFEST = json.loads(Path(__file__).with_name('v089_translations.json').read_text(encoding='utf-8'))
V089_INFILTRATION_FIELDS = {(r['asset'], r['pointer']) for r in _V089_MANIFEST['translations']}
if len(V089_INFILTRATION_FIELDS) != 29 or len(_V089_MANIFEST['translations']) != 29:
    raise ValueError('v0.89 Infiltration manifest field inventory drift')

_V090_MANIFEST = json.loads(Path(__file__).with_name('v090_translations.json').read_text(encoding='utf-8'))
V090_MERCHANT_FIELDS = {(r['asset'], r['pointer']) for r in _V090_MANIFEST['translations']}
if len(V090_MERCHANT_FIELDS) != 63 or len(_V090_MANIFEST['translations']) != 63:
    raise ValueError('v0.90 merchant manifest field inventory drift')

_V091_MANIFEST = json.loads(Path(__file__).with_name('v091_translations.json').read_text(encoding='utf-8'))
V091_SUNSET_FIELDS = {(r['asset'], r['pointer']) for r in _V091_MANIFEST['translations']}
if len(V091_SUNSET_FIELDS) != 46 or len(_V091_MANIFEST['translations']) != 46:
    raise ValueError('v0.91 Sunset Riders manifest field inventory drift')

_V092_MANIFEST = json.loads(Path(__file__).with_name('v092_translations.json').read_text(encoding='utf-8'))
V092_PAVILLION_FIELDS = {(r['asset'], r['pointer']) for r in _V092_MANIFEST['translations']}
if len(V092_PAVILLION_FIELDS) != 29 or len(_V092_MANIFEST['translations']) != 29:
    raise ValueError('v0.92 Pavillion manifest field inventory drift')

_V093_MANIFEST = json.loads(Path(__file__).with_name('v093_translations.json').read_text(encoding='utf-8'))
V093_MAGICKA_FIELDS = {(r['asset'], r['pointer']) for r in _V093_MANIFEST['translations']}
if len(V093_MAGICKA_FIELDS) != 28 or len(_V093_MANIFEST['translations']) != 28:
    raise ValueError('v0.93 Magicka Forest manifest field inventory drift')

_V094_MANIFEST = json.loads(Path(__file__).with_name('v094_translations.json').read_text(encoding='utf-8'))
V094_JAPANESE_RUINS_FIELDS = {(r['asset'], r['pointer']) for r in _V094_MANIFEST['translations']}
if len(V094_JAPANESE_RUINS_FIELDS) != 20 or len(_V094_MANIFEST['translations']) != 20:
    raise ValueError('v0.94 Mount Gigant manifest field inventory drift')

_V095_MANIFEST = json.loads(Path(__file__).with_name('v095_translations.json').read_text(encoding='utf-8'))
V095_SKYTEMPLE_FIELDS = {(r['asset'], r['pointer']) for r in _V095_MANIFEST['translations']}
if len(V095_SKYTEMPLE_FIELDS) != 20 or len(_V095_MANIFEST['translations']) != 20:
    raise ValueError('v0.95 Sky Boulevard manifest field inventory drift')

_V096_MANIFEST = json.loads(Path(__file__).with_name('v096_translations.json').read_text(encoding='utf-8'))
V096_COLOURFUL_FIELDS = {(r['asset'], r['pointer']) for r in _V096_MANIFEST['translations']}
if len(V096_COLOURFUL_FIELDS) != 16 or len(_V096_MANIFEST['translations']) != 16:
    raise ValueError('v0.96 Colourful manifest field inventory drift')

_V097_MANIFEST = json.loads(Path(__file__).with_name('v097_translations.json').read_text(encoding='utf-8'))
V097_PENGUINHIGHWAY_FIELDS = {(r['asset'], r['pointer']) for r in _V097_MANIFEST['translations']}
if len(V097_PENGUINHIGHWAY_FIELDS) != 16 or len(_V097_MANIFEST['translations']) != 16:
    raise ValueError('v0.97 Penguin Highway manifest field inventory drift')

_V098_MANIFEST = json.loads(Path(__file__).with_name('v098_translations.json').read_text(encoding='utf-8'))
V098_LETHEIA_FIELDS = {(r['asset'], r['pointer']) for r in _V098_MANIFEST['translations']}
if len(V098_LETHEIA_FIELDS) != 14 or len(_V098_MANIFEST['translations']) != 14:
    raise ValueError('v0.98 Letheia manifest field inventory drift')

_V099_MANIFEST = json.loads(Path(__file__).with_name('v099_translations.json').read_text(encoding='utf-8'))
V099_FORESTOFFAE_FIELDS = {(r['asset'], r['pointer']) for r in _V099_MANIFEST['translations']}
if len(V099_FORESTOFFAE_FIELDS) != 12 or len(_V099_MANIFEST['translations']) != 12:
    raise ValueError('v0.99 grimdark cultist manifest field inventory drift')

_V100_MANIFEST = json.loads(Path(__file__).with_name('v100_translations.json').read_text(encoding='utf-8'))
V100_GRANDARENA_FIELDS = {(r['asset'], r['pointer']) for r in _V100_MANIFEST['translations']}
if len(V100_GRANDARENA_FIELDS) != 12 or len(_V100_MANIFEST['translations']) != 12:
    raise ValueError('v0.100 Grand Arena manifest field inventory drift')

_V101_MANIFEST = json.loads(Path(__file__).with_name('v101_translations.json').read_text(encoding='utf-8'))
V101_ALIENJUNGLE_FIELDS = {(r['asset'], r['pointer']) for r in _V101_MANIFEST['translations']}
if len(V101_ALIENJUNGLE_FIELDS) != 10 or len(_V101_MANIFEST['translations']) != 10:
    raise ValueError('v0.101 Alien Jungle manifest field inventory drift')

_V102_MANIFEST = json.loads(Path(__file__).with_name('v102_translations.json').read_text(encoding='utf-8'))
V102_MICRODUNGEONS_FIELDS = {(r['asset'], r['pointer']) for r in _V102_MANIFEST['translations']}
if len(V102_MICRODUNGEONS_FIELDS) != 9 or len(_V102_MANIFEST['translations']) != 9:
    raise ValueError('v0.102 Microdungeons manifest field inventory drift')

_V103_MANIFEST = json.loads(Path(__file__).with_name('v103_translations.json').read_text(encoding='utf-8'))
V103_PROTECTORATE_FIELDS = {(r['asset'], r['pointer']) for r in _V103_MANIFEST['translations']}
if len(V103_PROTECTORATE_FIELDS) != 8 or len(_V103_MANIFEST['translations']) != 8:
    raise ValueError('v0.103 Protectorate overlay manifest inventory drift')

_V104_MANIFEST = json.loads(Path(__file__).with_name('v104_translations.json').read_text(encoding='utf-8'))
V104_CATVISITOR_FIELDS = {(r['asset'], r['pointer']) for r in _V104_MANIFEST['translations']}
if len(V104_CATVISITOR_FIELDS) != 4 or len(_V104_MANIFEST['translations']) != 4:
    raise ValueError('v0.104 catvisitor manifest field inventory drift')

_V105_MANIFEST = json.loads(Path(__file__).with_name('v105_translations.json').read_text(encoding='utf-8'))
V105_CULTISTMERCHANTS_FIELDS = {(r['asset'], r['pointer']) for r in _V105_MANIFEST['translations']}
if len(V105_CULTISTMERCHANTS_FIELDS) != 4 or len(_V105_MANIFEST['translations']) != 4:
    raise ValueError('v0.105 cultistmerchants manifest field inventory drift')

_V106_MANIFEST = json.loads(Path(__file__).with_name('v106_translations.json').read_text(encoding='utf-8'))
V106_FROGG_FIELDS = {(r['asset'], r['pointer']) for r in _V106_MANIFEST['translations']}
if len(V106_FROGG_FIELDS) != 3 or len(_V106_MANIFEST['translations']) != 3:
    raise ValueError('v0.106 Frogg preservation field inventory drift')

_V107_MANIFEST = json.loads(Path(__file__).with_name('v107_translations.json').read_text(encoding='utf-8'))
V107_SHROOMMERCHANT_FIELDS = {(row['asset'], row['pointer']) for row in _V107_MANIFEST['translations']}
if len(V107_SHROOMMERCHANT_FIELDS) != 2 or len(_V107_MANIFEST['translations']) != 2:
    raise ValueError('v0.107 field inventory drift')

_V108_MANIFEST = json.loads(Path(__file__).with_name('v108_translations.json').read_text(encoding='utf-8'))
V108_PRODUCE_OBJECTS_FIELDS = {(row['asset'], row['pointer']) for row in _V108_MANIFEST['translations']}
if len(V108_PRODUCE_OBJECTS_FIELDS) != 337 or len(_V108_MANIFEST['translations']) != 337:
    raise ValueError('v0.108 field inventory drift')

_V109_MANIFEST = json.loads(Path(__file__).with_name('v109_translations.json').read_text(encoding='utf-8'))
V109_PRODUCE_ITEMS_FIELDS = {(row['asset'], row['pointer']) for row in _V109_MANIFEST['translations']}
if len(V109_PRODUCE_ITEMS_FIELDS) != 225 or len(_V109_MANIFEST['translations']) != 225:
    raise ValueError('v0.109 field inventory drift')

_V110_MANIFEST = json.loads(Path(__file__).with_name('v110_translations.json').read_text(encoding='utf-8'))
V110_OBJECT_FAMILIES_FIELDS = {(row['asset'], row['pointer']) for row in _V110_MANIFEST['translations']}
if len(V110_OBJECT_FAMILIES_FIELDS) != 564 or len(_V110_MANIFEST['translations']) != 564:
    raise ValueError('v0.110 field inventory drift')

_V111_MANIFEST = json.loads(Path(__file__).with_name('v111_translations.json').read_text(encoding='utf-8'))
V111_OUTPOST_PROTECTORATE_TECH_FIELDS = {(row['asset'], row['pointer']) for row in _V111_MANIFEST['translations']}
if len(V111_OUTPOST_PROTECTORATE_TECH_FIELDS) != 597 or len(_V111_MANIFEST['translations']) != 597:
    raise ValueError('v0.111 field inventory drift')

_V112_MANIFEST = json.loads(Path(__file__).with_name('v112_translations.json').read_text(encoding='utf-8'))
V112_AUTOMATION_KITCHEN_TRADE_FIELDS = {(row['asset'], row['pointer']) for row in _V112_MANIFEST['translations']}
if len(V112_AUTOMATION_KITCHEN_TRADE_FIELDS) != 620 or len(_V112_MANIFEST['translations']) != 620:
    raise ValueError('v0.112 field inventory drift')

_V113_MANIFEST = json.loads(Path(__file__).with_name('v113_translations.json').read_text(encoding='utf-8'))
V113_FURNITURE_FIELDS = {(row['asset'], row['pointer']) for row in _V113_MANIFEST['translations']}
if len(V113_FURNITURE_FIELDS) != 2394 or len(_V113_MANIFEST['translations']) != 2394:
    raise ValueError('v0.113 field inventory drift')

V114_ITEM_FIELDS = {(r['asset'], r['pointer']) for r in V114_MANIFEST['translations']}
if len(V114_ITEM_FIELDS) != 10 or len(V114_TOOLTIPS) != 270:
    raise ValueError('v0.114 inventory drift')

# Aktif fu_warcraft ağacındaki bonegear, irongear, telebriumgear ve
# tungstengear düğümlerinin açtığı; gerçek üretim tarifi bulunan v0.21
# erken oyun silahları. Önceden kapsanan 3 asset kendi eski allowlist'inde
# kalır; burada yalnız v0.21'de eklenen 121 asset bulunur.
V021_EARLY_WEAPON_ASSETS = load_rule('V021_EARLY_WEAPON_ASSETS')

# Aktif fu_warcraft ağacındaki Kademe 1-2 zırh kollarının açtığı,
# gerçek üretim tarifi bulunan v0.25 zırh parçaları. EPP düğümleri ayrı
# sistem olarak sonraki kapsama bırakılmıştır. Burada 114 yeni asset vardır.
V025_EARLY_ARMOR_ASSETS = load_rule('V025_EARLY_ARMOR_ASSETS')

# Aktif fu_warcraft ağacındaki yedi Kademe 5 kolunun açtığı ve gerçek
# üretim tarifi bulunan v0.29 zırh parçaları. Runtime araştırma/tarif
# zinciri esas olduğu için kaynak yolu tier4 veya tier6 olan parçalar da vardır.
V029_TIER5_ARMOR_ASSETS = load_rule('V029_TIER5_ARMOR_ASSETS')

# v0.30: etkin fu_warcraft düğümü + gerçek tarif çıktısı + görünür ekipman
# kesişiminde kalan 413 asset. Yol listesi çeviri manifestinde tek kaynak olarak
# tutulur; yalnız ad ve açıklama alanlarına izin verilir.
_V030_MANIFEST = json.loads(
    Path(__file__).with_name('v030_translations.json').read_text(encoding='utf-8')
)
V030_RESEARCH_GEAR_ASSETS = {spec['asset'] for spec in _V030_MANIFEST.values()}
if len(_V030_MANIFEST) != 413 or len(V030_RESEARCH_GEAR_ASSETS) != 413:
    raise ValueError('v0.30 ekipman manifesti 413 benzersiz asset içermeli')

_V031_MANIFEST = json.loads(
    Path(__file__).with_name('v031_translations.json').read_text(encoding='utf-8')
)
V031_SAIL_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V031_MANIFEST['translations']}
if len(V031_SAIL_UI_FIELDS) != len(_V031_MANIFEST['translations']):
    raise ValueError('v0.31 SAIL manifestinde yinelenen alan var')

_V0311_MANIFEST = json.loads(
    Path(__file__).with_name('v0311_translations.json').read_text(encoding='utf-8')
)
V0311_QUEST_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V0311_MANIFEST['translations']}
if len(V0311_QUEST_UI_FIELDS) != len(_V0311_MANIFEST['translations']):
    raise ValueError('v0.31.1 Görev Terminali manifestinde yinelenen alan var')

_V0312_MANIFEST = json.loads(
    Path(__file__).with_name('v0312_translations.json').read_text(encoding='utf-8')
)
V0312_RESEARCH_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V0312_MANIFEST['translations']}
if len(V0312_RESEARCH_UI_FIELDS) != len(_V0312_MANIFEST['translations']):
    raise ValueError('v0.31.2 araştırma arayüzü manifestinde yinelenen alan var')

_V032_MANIFEST = json.loads(
    Path(__file__).with_name('v032_translations.json').read_text(encoding='utf-8')
)
V032_MACHINE_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V032_MANIFEST['translations']}
if len(V032_MACHINE_UI_FIELDS) != len(_V032_MANIFEST['translations']):
    raise ValueError('v0.32 makine/üretim arayüzü manifestinde yinelenen alan var')

_V033_MANIFEST = json.loads(
    Path(__file__).with_name('v033_translations.json').read_text(encoding='utf-8')
)
V033_COCKPIT_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V033_MANIFEST['translations']}
if len(V033_COCKPIT_UI_FIELDS) != len(_V033_MANIFEST['translations']):
    raise ValueError('v0.33 cockpit/navigasyon manifestinde yinelenen alan var')

_V034_MANIFEST = json.loads(
    Path(__file__).with_name('v034_translations.json').read_text(encoding='utf-8')
)
V034_COCKPIT_DESCRIPTION_FIELDS = {(row['asset'], row['pointer']) for row in _V034_MANIFEST['translations']}
if len(V034_COCKPIT_DESCRIPTION_FIELDS) != len(_V034_MANIFEST['translations']):
    raise ValueError('v0.34 cockpit açıklama manifestinde yinelenen alan var')

_V035_MANIFEST = json.loads(
    Path(__file__).with_name('v035_translations.json').read_text(encoding='utf-8')
)
V035_MATMOD_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V035_MANIFEST['translations']}
if len(V035_MATMOD_UI_FIELDS) != len(_V035_MANIFEST['translations']):
    raise ValueError('v0.35 malzeme modu arayüzü manifestinde yinelenen alan var')

_V036_MANIFEST = json.loads(
    Path(__file__).with_name('v036_translations.json').read_text(encoding='utf-8')
)
V036_SHIP_NAMEPLATE_FIELDS = {(row['asset'], row['pointer']) for row in _V036_MANIFEST['translations']}
if len(V036_SHIP_NAMEPLATE_FIELDS) != len(_V036_MANIFEST['translations']):
    raise ValueError('v0.36 gemi isim plakası manifestinde yinelenen alan var')

_V037_MANIFEST = json.loads(
    Path(__file__).with_name('v037_translations.json').read_text(encoding='utf-8')
)
V037_KHEAA_ROUTER_FIELDS = {(row['asset'], row['pointer']) for row in _V037_MANIFEST['translations']}
if len(V037_KHEAA_ROUTER_FIELDS) != len(_V037_MANIFEST['translations']):
    raise ValueError('v0.37 KheAA yönlendirici manifestinde yinelenen alan var')

_V038_MANIFEST = json.loads(
    Path(__file__).with_name('v038_translations.json').read_text(encoding='utf-8')
)
V038_EXTRA_STATS_FIELDS = {(row['asset'], row['pointer']) for row in _V038_MANIFEST['translations']}
if len(V038_EXTRA_STATS_FIELDS) != len(_V038_MANIFEST['translations']):
    raise ValueError('v0.38 gelişmiş istatistikler manifestinde yinelenen alan var')

_V039_MANIFEST = json.loads(
    Path(__file__).with_name('v039_translations.json').read_text(encoding='utf-8')
)
V039_STAT_WINDOW_FIELDS = {(row['asset'], row['pointer']) for row in _V039_MANIFEST['translations']}
if len(V039_STAT_WINDOW_FIELDS) != len(_V039_MANIFEST['translations']):
    raise ValueError('v0.39 ana Tricorder manifestinde yinelenen alan var')

_V040_MANIFEST = json.loads(
    Path(__file__).with_name('v040_translations.json').read_text(encoding='utf-8')
)
V040_CHAR_CREATION_FIELDS = {(row['asset'], row['pointer']) for row in _V040_MANIFEST['translations']}
if len(V040_CHAR_CREATION_FIELDS) != len(_V040_MANIFEST['translations']):
    raise ValueError('v0.40 karakter oluşturma manifestinde yinelenen alan var')

_V041_MANIFEST = json.loads(
    Path(__file__).with_name('v041_translations.json').read_text(encoding='utf-8')
)
V041_SPACE_STATION_FIELDS = {(row['asset'], row['pointer']) for row in _V041_MANIFEST['translations']}
if len(V041_SPACE_STATION_FIELDS) != len(_V041_MANIFEST['translations']):
    raise ValueError('v0.41 Space Station manifestinde yinelenen alan var')

_V042_MANIFEST = json.loads(
    Path(__file__).with_name('v042_translations.json').read_text(encoding='utf-8')
)
V042_FUNCTIONAL_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V042_MANIFEST['translations']}
if len(V042_FUNCTIONAL_UI_FIELDS) != len(_V042_MANIFEST['translations']):
    raise ValueError('v0.42 işlevsel arayüz manifestinde yinelenen alan var')

_V043_MANIFEST = json.loads(
    Path(__file__).with_name('v043_translations.json').read_text(encoding='utf-8')
)
V043_LIVE_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V043_MANIFEST['translations']}
if len(V043_LIVE_UI_FIELDS) != len(_V043_MANIFEST['translations']):
    raise ValueError('v0.43 canlı arayüz manifestinde yinelenen alan var')

_V044_MANIFEST = json.loads(
    Path(__file__).with_name('v044_translations.json').read_text(encoding='utf-8')
)
V044_FINAL_UI_FIELDS = {(row['asset'], row['pointer']) for row in _V044_MANIFEST['translations']}
if len(V044_FINAL_UI_FIELDS) != len(_V044_MANIFEST['translations']):
    raise ValueError('v0.44 arayüz kapanış manifestinde yinelenen alan var')

_V045_MANIFEST = json.loads(
    Path(__file__).with_name('v045_translations.json').read_text(encoding='utf-8')
)
V045_QUEST_PATCH_FIELDS = {(row['asset'], row['pointer']) for row in _V045_MANIFEST['translations']}
if len(V045_QUEST_PATCH_FIELDS) != len(_V045_MANIFEST['translations']):
    raise ValueError('v0.45 görev kapanış manifestinde yinelenen alan var')

_V046_MANIFEST = json.loads(
    Path(__file__).with_name('v046_translations.json').read_text(encoding='utf-8')
)
V046_RACES_SAIL_FIELDS = {
    (row['asset'], row['pointer']) for row in _V046_MANIFEST['translations']
}
if len(V046_RACES_SAIL_FIELDS) != len(_V046_MANIFEST['translations']):
    raise ValueError('v0.46 Irklar/SAIL manifestinde yinelenen alan var')

_V047_MANIFEST = json.loads(
    Path(__file__).with_name('v047_translations.json').read_text(encoding='utf-8')
)
V047_PLANT_FIELDS = {
    (row['asset'], row['pointer']) for row in _V047_MANIFEST['translations']
}
if len(V047_PLANT_FIELDS) != len(_V047_MANIFEST['translations']):
    raise ValueError('v0.47 bitki manifestinde yinelenen alan var')

_V048_MANIFEST = json.loads(
    Path(__file__).with_name('v048_translations.json').read_text(encoding='utf-8')
)
V048_WOOD_TILE_FIELDS = {
    (row['asset'], row['pointer']) for row in _V048_MANIFEST['translations']
}
if len(V048_WOOD_TILE_FIELDS) != len(_V048_MANIFEST['translations']):
    raise ValueError('v0.48 ahşap yapı malzemesi manifestinde yinelenen alan var')

_V049_MANIFEST = json.loads(
    Path(__file__).with_name('v049_translations.json').read_text(encoding='utf-8')
)
V049_WOOD_MATERIAL_FIELDS = {
    (row['asset'], row['pointer']) for row in _V049_MANIFEST['translations']
}
if len(V049_WOOD_MATERIAL_FIELDS) != len(_V049_MANIFEST['translations']):
    raise ValueError('v0.49 ahşap malzeme manifestinde yinelenen alan var')

_V050_MANIFEST = json.loads(
    Path(__file__).with_name('v050_translations.json').read_text(encoding='utf-8')
)
V050_BEEKEEPING_FIELDS = {
    (row['asset'], row['pointer']) for row in _V050_MANIFEST['translations']
}
if len(V050_BEEKEEPING_FIELDS) != len(_V050_MANIFEST['translations']):
    raise ValueError('v0.50 arıcılık manifestinde yinelenen alan var')

_V051_MANIFEST = json.loads(
    Path(__file__).with_name('v051_translations.json').read_text(encoding='utf-8')
)
V051_PLATFORM_FIELDS = {
    (row['asset'], row['pointer']) for row in _V051_MANIFEST['translations']
}
if len(V051_PLATFORM_FIELDS) != len(_V051_MANIFEST['translations']):
    raise ValueError('v0.51 platform manifestinde yinelenen alan var')

_V052_MANIFEST = json.loads(
    Path(__file__).with_name('v052_translations.json').read_text(encoding='utf-8')
)
V052_MATERIAL_FIELDS = {
    (row['asset'], row['pointer']) for row in _V052_MANIFEST['translations']
}
if len(V052_MATERIAL_FIELDS) != len(_V052_MANIFEST['translations']):
    raise ValueError('v0.52 malzeme manifestinde yinelenen alan var')

_V053_MANIFEST = json.loads(
    Path(__file__).with_name('v053_translations.json').read_text(encoding='utf-8')
)
V053_PEGLACI_FIELDS = {
    (row['asset'], row['pointer']) for row in _V053_MANIFEST['translations']
}
if len(V053_PEGLACI_FIELDS) != len(_V053_MANIFEST['translations']):
    raise ValueError('v0.53 Peglaci manifestinde yinelenen alan var')

_V054_MANIFEST = json.loads(
    Path(__file__).with_name('v054_translations.json').read_text(encoding='utf-8')
)
V054_HONEY_FIELDS = {
    (row['asset'], row['pointer']) for row in _V054_MANIFEST['translations']
}
if len(V054_HONEY_FIELDS) != len(_V054_MANIFEST['translations']):
    raise ValueError('v0.54 bal malzemeleri manifestinde yinelenen alan var')

_V055_MANIFEST = json.loads(
    Path(__file__).with_name('v055_translations.json').read_text(encoding='utf-8')
)
V055_STRUCTURE_FIELDS = {
    (row['asset'], row['pointer']) for row in _V055_MANIFEST['translations']
}
if len(V055_STRUCTURE_FIELDS) != len(_V055_MANIFEST['translations']):
    raise ValueError('v0.55 yapı malzemeleri manifestinde yinelenen alan var')

_V056_MANIFEST = json.loads(
    Path(__file__).with_name('v056_translations.json').read_text(encoding='utf-8')
)
V056_TILES_FIELDS = {
    (row['asset'], row['pointer']) for row in _V056_MANIFEST['translations']
}
if len(V056_TILES_FIELDS) != len(_V056_MANIFEST['translations']):
    raise ValueError('v0.56 karo manifestinde yinelenen alan var')

_V057_MANIFEST = json.loads(
    Path(__file__).with_name('v057_translations.json').read_text(encoding='utf-8')
)
V057_MONSTER_FIELDS = {
    (row['asset'], row['pointer']) for row in _V057_MANIFEST['translations']
}
if len(V057_MONSTER_FIELDS) != len(_V057_MANIFEST['translations']):
    raise ValueError('v0.57 canavar manifestinde yinelenen alan var')

_V058_MANIFEST = json.loads(
    Path(__file__).with_name('v058_translations.json').read_text(encoding='utf-8')
)
V058_CREATURE_FIELDS = {
    (row['asset'], row['pointer']) for row in _V058_MANIFEST['translations']
}
if len(V058_CREATURE_FIELDS) != len(_V058_MANIFEST['translations']):
    raise ValueError('v0.58 yaratık manifestinde yinelenen alan var')

_V059_MANIFEST = json.loads(
    Path(__file__).with_name('v059_translations.json').read_text(encoding='utf-8')
)
V059_MONSTER_FIELDS = {
    (row['asset'], row['pointer']) for row in _V059_MANIFEST['translations']
}
if len(V059_MONSTER_FIELDS) != len(_V059_MANIFEST['translations']):
    raise ValueError('v0.59 canavar manifestinde yinelenen alan var')

_V060_MANIFEST = json.loads(
    Path(__file__).with_name('v060_translations.json').read_text(encoding='utf-8')
)
V060_MINIBIOME_FIELDS = {
    (row['asset'], row['pointer']) for row in _V060_MANIFEST['translations']
}
if len(V060_MINIBIOME_FIELDS) != len(_V060_MANIFEST['translations']):
    raise ValueError('v0.60 mini-biome manifestinde yinelenen alan var')

_V061_MANIFEST = json.loads(
    Path(__file__).with_name('v061_translations.json').read_text(encoding='utf-8')
)
V061_FOOD_SERVICE_FIELDS = {
    (row['asset'], row['pointer']) for row in _V061_MANIFEST['translations']
}
if len(V061_FOOD_SERVICE_FIELDS) != len(_V061_MANIFEST['translations']):
    raise ValueError('v0.61 yeme-içme nesneleri manifestinde yinelenen alan var')

_V062_MANIFEST = json.loads(
    Path(__file__).with_name('v062_translations.json').read_text(encoding='utf-8')
)
V062_MECH_PART_FIELDS = {
    (row['asset'], row['pointer']) for row in _V062_MANIFEST['translations']
}
if len(V062_MECH_PART_FIELDS) != len(_V062_MANIFEST['translations']):
    raise ValueError('v0.62 mek parçaları manifestinde yinelenen alan var')

_V063_MANIFEST = json.loads(
    Path(__file__).with_name('v063_translations.json').read_text(encoding='utf-8')
)
V063_FOOD_FIELDS = {
    (row['asset'], row['pointer']) for row in _V063_MANIFEST['translations']
}
if len(V063_FOOD_FIELDS) != len(_V063_MANIFEST['translations']):
    raise ValueError('v0.63 yiyecek manifestinde yinelenen alan var')

_V064_MANIFEST = json.loads(
    Path(__file__).with_name('v064_translations.json').read_text(encoding='utf-8')
)
V064_FOOD_FIELDS = {
    (row['asset'], row['pointer']) for row in _V064_MANIFEST['translations']
}
if len(V064_FOOD_FIELDS) != len(_V064_MANIFEST['translations']):
    raise ValueError('v0.64 derin yiyecek manifestinde yinelenen alan var')

_V065_MANIFEST = json.loads(
    Path(__file__).with_name('v065_translations.json').read_text(encoding='utf-8')
)
V065_CODEX_FIELDS = {
    (row['asset'], row['pointer']) for row in _V065_MANIFEST['translations']
}
if len(V065_CODEX_FIELDS) != len(_V065_MANIFEST['translations']):
    raise ValueError('v0.65 kodeks belgesi manifestinde yinelenen alan var')

_V066_MANIFEST = json.loads(
    Path(__file__).with_name('v066_translations.json').read_text(encoding='utf-8')
)
V066_P0_P1_FIELDS = {(row['asset'], row['pointer']) for row in _V066_MANIFEST['translations']}
if len(V066_P0_P1_FIELDS) != 454 or len(_V066_MANIFEST['translations']) != 454:
    raise ValueError('v0.66 P0/P1 manifest field inventory drift')

_V067_MANIFEST = json.loads(
    Path(__file__).with_name('v067_translations.json').read_text(encoding='utf-8')
)
V067_DIALOGUE_FIELDS = {(row['asset'], row['pointer']) for row in _V067_MANIFEST['translations']}
if len(V067_DIALOGUE_FIELDS) != 376 or len(_V067_MANIFEST['translations']) != 376:
    raise ValueError('v0.67 dialogue manifest field inventory drift')

_V068_MANIFEST = json.loads(
    Path(__file__).with_name('v068_translations.json').read_text(encoding='utf-8')
)
V068_DIALOGUE_FIELDS = {(row['asset'], row['pointer']) for row in _V068_MANIFEST['translations']}
if len(V068_DIALOGUE_FIELDS) != 380 or len(_V068_MANIFEST['translations']) != 380:
    raise ValueError('v0.68 dialogue manifest field inventory drift')

_V069_MANIFEST = json.loads(
    Path(__file__).with_name('v069_translations.json').read_text(encoding='utf-8')
)
V069_DIALOGUE_FIELDS = {(row['asset'], row['pointer']) for row in _V069_MANIFEST['translations']}
if len(V069_DIALOGUE_FIELDS) != 399 or len(_V069_MANIFEST['translations']) != 399:
    raise ValueError('v0.69 dialogue manifest field inventory drift')

_V070_MANIFEST = json.loads(
    Path(__file__).with_name('v070_translations.json').read_text(encoding='utf-8')
)
V070_DIALOGUE_FIELDS = {(row['asset'], row['pointer']) for row in _V070_MANIFEST['translations']}
if len(V070_DIALOGUE_FIELDS) != 375 or len(_V070_MANIFEST['translations']) != 375:
    raise ValueError('v0.70 dialogue manifest field inventory drift')

_V071_MANIFEST = json.loads(
    Path(__file__).with_name('v071_translations.json').read_text(encoding='utf-8')
)
V071_DIALOGUE_FIELDS = {(row['asset'], row['pointer']) for row in _V071_MANIFEST['translations']}
_V0711_MANIFEST = json.loads(Path(__file__).with_name('v0711_translations.json').read_text(encoding='utf-8'))
V0711_OUTPOST_RADIO_FIELDS = {(r['asset'], r['pointer']) for r in _V0711_MANIFEST['translations']}
if len(V0711_OUTPOST_RADIO_FIELDS) != 15 or len(_V0711_MANIFEST['translations']) != 15:
    raise ValueError('v0.71.1 outpost radio field inventory drift')

if len(V071_DIALOGUE_FIELDS) != 352 or len(_V071_MANIFEST['translations']) != 352:
    raise ValueError('v0.71 dialogue manifest field inventory drift')

# Aktif fu_warcraft ağacındaki yedi Kademe 5 savaş ekipmanı kolunun
# gerçek üretim tarifi bulunan v0.28 assetleri. Ferozium Satırı önceki
# Battle paketinde çevrildiği için burada 96 yeni asset vardır.
V028_TIER5_COMBAT_ASSETS = load_rule('V028_TIER5_COMBAT_ASSETS')

# Aktif fu_warcraft ağacındaki yedi Kademe 4 zırh kolunun açtığı ve
# gerçek üretim tarifi bulunan v0.27 zırh parçaları. Dosya yolu tier5
# olsa da Cute seti bu Kademe 4 araştırma/tarif zincirinden açılır.
V027_TIER4_ARMOR_ASSETS = load_rule('V027_TIER4_ARMOR_ASSETS')

# Aktif fu_warcraft ağacındaki altı Kademe 3 zırh kolunun açtığı,
# gerçek üretim tarifi bulunan v0.26 zırh parçaları. Mutavisk miğferi
# önceki Science paketinde çevrildiği için burada 75 yeni asset vardır.
V026_TIER3_ARMOR_ASSETS = load_rule('V026_TIER3_ARMOR_ASSETS')

# Aktif fu_warcraft ağacındaki irradiumgear, triangliumgear, prisilitegear,
# quietusgear ve bioweaponsgear düğümlerinin açtığı, gerçek üretim tarifi
# bulunan v0.24 Kademe 4 savaş ekipmanı. Burada 148 yeni asset vardır.
V024_TIER4_REMAINING_COMBAT_ASSETS = load_rule('V024_TIER4_REMAINING_COMBAT_ASSETS')

# Aktif fu_warcraft ağacındaki advancealloygear ve durasteelgear
# düğümlerinin açtığı, gerçek üretim tarifi bulunan v0.23 Kademe 4
# çekirdek savaş ekipmanı. Burada 48 yeni asset vardır.
V023_TIER4_CORE_COMBAT_ASSETS = load_rule('V023_TIER4_CORE_COMBAT_ASSETS')

# Aktif fu_warcraft ağacındaki altı Kademe 3 düğümünün açtığı ve gerçek
# üretim tarifi bulunan v0.22 savaş ekipmanı. Daha önce çevrilen
# energyassault kendi eski allowlist'inde kalır; burada 157 yeni asset vardır.
V022_TIER3_COMBAT_ASSETS = load_rule('V022_TIER3_COMBAT_ASSETS')

# v0.22 görev metninde Usta Manipülatör olarak anılan iki erişilebilir
# eşyanın oyuncuya gösterilen alanları. Kırık augment Khe görevinden gelir;
# tamamlanmış araç da Nanoüretici tarifinin gerçek çıktısıdır.
V022_MASTER_MANIPULATOR_ASSETS = load_rule('V022_MASTER_MANIPULATOR_ASSETS')

def v021_weapon_pointer(p):
    return p in ('/shortdescription','/description')

def v020_quest_pointer(p):
    return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription')

def v019_crafting_item(a,p):
    return (a.startswith('items/generic/crafting/')
            and (a.endswith('.item') or a.endswith('.consumable'))
            and p in ('/shortdescription','/description'))

def v018_object_pointer(a,p):
    if p in ('/shortdescription','/description','/subtitle'):
        return True
    if re.fullmatch(r'/[A-Za-z0-9_]+Description',p):
        return True
    if re.fullmatch(r'/interactData/paneLayoutOverride/(windowtitle/(title|subtitle)|lbl(Title|SubTitle)/value)',p):
        return True
    if a=='objects/power/fu_rockcrusher/fu_rockcrusher.object' and p=='/category':
        return True
    if a=='objects/power/fu_rechargesensor/fu_rechargesensor.object':
        return bool(re.fullmatch(r'/chatStrings/(noBatteries|tooltip|statusOn|statusOff)',p))
    if a=='objects/power/fu_weatherbeacon/fu_weatherbeacon.object':
        return bool(re.fullmatch(r'/chatStrings/(solarPanel|solarArray|solarTower|nocturnArray|windTurbine)',p))
    if a in V018_CHAT_OPTION_ASSETS:
        return bool(re.fullmatch(r'/chatOptions/\d+',p))
    return False

OUTPOST_SHOP_QUEST_ASSETS = load_rule('OUTPOST_SHOP_QUEST_ASSETS')

NONVISIBLE_RESEARCH_IDS = load_rule('NONVISIBLE_RESEARCH_IDS')

# v0.17: objects/crafting ağacındaki daha önce çevrilmemiş etkin üretim nesneleri.
V017_CRAFTING_ASSETS = load_rule('V017_CRAFTING_ASSETS')

def v017_crafting_pointer(p):
    if p in ('/shortdescription','/description','/subtitle','/category'):
        return True
    if re.fullmatch(r'/[A-Za-z0-9_]+Description',p):
        return True
    if re.fullmatch(r'/interactData/paneLayoutOverride/(windowtitle/(title|subtitle)|lbl(Title|SubTitle)/value)',p):
        return True
    return bool(re.fullmatch(r'/upgradeStages/\d+/(itemSpawnParameters/(shortdescription|description|subtitle|[A-Za-z0-9_]+Description)|interactData/paneLayoutOverride/(windowtitle/(title|subtitle)|lbl(Title|SubTitle)/value))',p))

def nonvisible_research_pointer(a,p):
    m=re.fullmatch(r'/strings/research/([^/]+)/[01]',p)
    return bool(m and m.group(1) in NONVISIBLE_RESEARCH_IDS.get(a,set()))

def tokens(p):
    if not p.startswith('/'): raise ValueError('Geçersiz JSON Pointer: '+p)
    return [x.replace('~1','/').replace('~0','~') for x in p[1:].split('/')]

def read_at(root,p):
    x=root
    for k in tokens(p): x=x[int(k)] if isinstance(x,list) else x[k]
    return x

def replace_at(root,p,v):
    a=tokens(p);x=root
    for k in a[:-1]: x=x[int(k)] if isinstance(x,list) else x[k]
    k=a[-1]
    if isinstance(x,list): x[int(k)]=v
    elif k in x: x[k]=v
    else: raise KeyError(p)

def seed(root,p,v):
    a=tokens(p);x=root
    for i,k in enumerate(a):
        last=i==len(a)-1
        if isinstance(x,list):
            n=int(k)
            while len(x)<=n:x.append(None)
            if last:x[n]=v;return
            if x[n] is None:x[n]=[] if a[i+1].isdigit() else {}
            x=x[n]
        else:
            if last:x[k]=v;return
            if k not in x:x[k]=[] if a[i+1].isdigit() else {}
            x=x[k]

def simulate(root,patch):
    r=copy.deepcopy(root)
    if patch and isinstance(patch[0],list):
        for batch in patch:
            candidate=copy.deepcopy(r)
            for op in batch:
                if op['op']=='test':
                    # A test without a value checks existence, including false/zero.
                    try:
                        actual=read_at(candidate,op['path'])
                        matched='value' not in op or actual==op['value']
                    except (KeyError,IndexError,TypeError):
                        matched=False
                    if matched==op.get('inverse',False):break
                elif op['op']=='add':
                    parent_path=op['path'].rsplit('/',1)[0]
                    parent=read_at(candidate,parent_path) if parent_path else candidate
                    if not isinstance(parent,dict):
                        raise ValueError('Yalnızca nesne alanı eklenebilir: '+op['path'])
                    parent[tokens(op['path'])[-1]]=copy.deepcopy(op['value'])
                elif op['op']=='replace':replace_at(candidate,op['path'],op['value'])
                else:raise ValueError('Desteklenmeyen patch işlemi')
            else:
                r=candidate
        return r
    for op in patch:
        if op['op']=='test':
            if read_at(r,op['path'])!=op['value']: raise ValueError('Kaynak uyuşmazlığı: '+op['path'])
        elif op['op']=='replace': replace_at(r,op['path'],op['value'])
        else: raise ValueError('Desteklenmeyen patch işlemi')
    return r

def runtime_text(row):
    return row['en'] if protected_category(row['pointer'], row['en']) else row['tr']


def translation_patch(asset, rows):
    # A source mismatch must only skip its own field. Steam FU also retains
    # CRLF inside many multiline strings whereas the pinned Git blobs use LF.
    batches=[]
    for r in rows:
        if protected_category(r['pointer'], r['en']):
            continue
        values=[r['en']]
        values.extend(companion_labels(asset, r['pointer'], r['en'], r['tr']))
        if '\n' in r['en'] and '\r' not in r['en']:
            values.append(r['en'].replace('\n','\r\n'))
        pattern=r.get('qa',{}).get('source_newline_pattern')
        if pattern is not None:
            if ('\r' in r['en'] or len(pattern)!=r['en'].count('\n')
                    or any(c not in 'LC' for c in pattern)):
                raise ValueError('Invalid source newline pattern: '+asset+r['pointer'])
            parts=r['en'].split('\n')
            mixed=parts[0]+''.join(('\r\n' if c=='C' else '\n')+part
                                   for c,part in zip(pattern,parts[1:]))
            values.append(mixed)
        for value in dict.fromkeys(values):
            batches.append([{'op':'test','path':r['pointer'],'value':value},
                            {'op':'replace','path':r['pointer'],'value':r['tr']}])
    if batches and asset in LABEL_ASSETS:
        batches.append(tooltip_batch(asset))
    return batches

def source_patch_operations(operations, source_patch):
    if not isinstance(operations, list):
        raise ValueError('Unsupported layered source patch: ' + source_patch)
    for group in operations:
        if isinstance(group, dict):
            yield group
        elif isinstance(group, list) and all(isinstance(op, dict) for op in group):
            yield from group
        else:
            raise ValueError('Unsupported layered source patch: ' + source_patch)


def source_patch_value(asset, pointer, source_dir, cache):
    """Return the last FU source write to a translated string, if any."""
    source_patch = asset + '.patch'
    path = source_dir / source_patch
    if not path.is_file():
        return False, None
    if source_patch not in cache:
        cache[source_patch] = parse_jsonc(path.read_bytes().decode('utf-8-sig'))
    found = False
    value = None
    append_index = load_rule('AUDIT_PATCH_APPEND_INDEXES').get(asset)
    # Each append in a pool advances the index of that pool only. The
    # starting lengths are from the unmodified Starbound 1.4.4 assets.
    next_index = dict(_V121_MANIFEST['append_offsets'].get(asset, {}))
    target = tokens(pointer)
    for op in source_patch_operations(cache[source_patch], source_patch):
        if op.get('op') == 'test':
            continue
        parts = tokens(op.get('path', ''))
        parent = op.get('path', '').removesuffix('/-')
        if op.get('op') == 'add' and parts[-1:] == ['-'] and parent in next_index:
            parts[-1] = str(next_index[parent])
            next_index[parent] += 1
        elif '-' in parts and append_index is not None:
            parts = [str(append_index) if part == '-' else part for part in parts]
        if target[:len(parts)] != parts:
            continue
        found = True  # A later parent write invalidates an earlier value.
        value = None
        if op.get('op') in ('add', 'replace') and 'value' in op:
            try:
                value = op['value']
                for part in target[len(parts):]:
                    value = value[int(part)] if isinstance(value, list) else value[part]
            except (KeyError, IndexError, TypeError, ValueError):
                value = None
    return found, value


def verify_layered_row(row, source_dir, cache):
    """Check FU-owned post-patch values, including nested patch batches."""
    asset, pointer = row['asset'], row['pointer']
    source_patch = row.get('qa', {}).get('source_patch')
    if source_patch != asset + '.patch':
        raise ValueError('Invalid layered source patch: ' + asset + pointer)
    found, value = source_patch_value(asset, pointer, source_dir, cache)
    if not found or not isinstance(value, str) or value.replace('\r\n','\n') != row['en']:
        raise ValueError('Layered source mismatch: ' + asset + pointer)
    return value

def parse_jsonc(text):
    out=[];i=0;q=False;esc=False
    while i<len(text):
        c=text[i]
        if q:
            out.append(c)
            if esc:esc=False
            elif c=='\\':esc=True
            elif c=='"':q=False
            i+=1;continue
        if c=='"':q=True;out.append(c);i+=1;continue
        if text.startswith('//',i):
            j=text.find('\n',i+2)
            if j<0:break
            out.append('\n');i=j+1;continue
        if text.startswith('/*',i):
            j=text.find('*/',i+2)
            if j<0:raise ValueError('Kapanmamış JSON yorumu')
            out.append(' ');i=j+2;continue
        out.append(c);i+=1
    clean=''.join(out);out=[];i=0;q=False;esc=False
    while i<len(clean):
        c=clean[i]
        if q:
            out.append(c)
            if esc:esc=False
            elif c=='\\':esc=True
            elif c=='"':q=False
            i+=1;continue
        if c=='"':q=True;out.append(c);i+=1;continue
        if c==',':
            j=i+1
            while j<len(clean) and clean[j].isspace():j+=1
            if j<len(clean) and clean[j] in ']}':i+=1;continue
        out.append(c);i+=1
    # Starbound bazı assetlerde alıntılı metinlerin içinde ham satır sonlarına
    # izin veriyor; strict=False bu motor-tarafı biçimi kaynak kilidiyle okur.
    return json.loads(''.join(out),strict=False)

def nums(s):
    return Counter(x.replace(',','.') for x in NUMBER.findall(COLOR.sub('',s)))

def signed_nums(s):
    return Counter(x.replace(' ','').replace('%','').replace(',','.') for x in SIGNED_NUMBER.findall(COLOR.sub('',s)))

_V0651_UI_LQA = json.loads(Path(__file__).with_name('v0651_translations.json').read_text(encoding='utf-8'))
V0651_UI_LQA_FIELDS = {(r['asset'], r['pointer']) for r in _V0651_UI_LQA['translations']}
if len(V0651_UI_LQA_FIELDS) != 11:
    raise ValueError('v0.65.1 UI LQA field inventory drift')

_V0652_SHIP_DIALOG = json.loads(Path(__file__).with_name('v0652_translations.json').read_text(encoding='utf-8'))
V0652_SHIP_DIALOG_FIELDS = {(r['asset'], r['pointer']) for r in _V0652_SHIP_DIALOG['translations']}
if len(V0652_SHIP_DIALOG_FIELDS) != 23:
    raise ValueError('v0.65.2 ship dialogue field inventory drift')

_V115_MANIFEST = json.loads(Path(__file__).with_name('v115_translations.json').read_text(encoding='utf-8'))
V115_SHA256 = '7883b35ad919b89ee6a217314c392081732e52c11667cb7f3f8f52d9c368a535'
if hashlib.sha256(json.dumps(_V115_MANIFEST['translations'], ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V115_SHA256:
    raise ValueError('v0.115 manifest changed')
V115_FIELDS = {(r['asset'], r['pointer']) for r in _V115_MANIFEST['translations']}
if len(V115_FIELDS) != 7555 or len(_V115_MANIFEST['translations']) != len(V115_FIELDS):
    raise ValueError('v0.115 inventory drift')


_V116_MANIFEST = json.loads(Path(__file__).with_name('v116_translations.json').read_text(encoding='utf-8'))
V116_SHA256 = '26cf575180a6f086c9ddb6c1bf920e24ee4c2fb4847e3fb2951a7485f835e74d'
if hashlib.sha256(json.dumps(_V116_MANIFEST['translations'], ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V116_SHA256:
    raise ValueError('v0.116 manifest changed')
V116_FIELDS = {(r['asset'], r['pointer']) for r in _V116_MANIFEST['translations']}
if len(V116_FIELDS) != 4111 or len(_V116_MANIFEST['translations']) != len(V116_FIELDS):
    raise ValueError('v0.116 inventory drift')


_V117_MANIFEST = json.loads(Path(__file__).with_name('v117_translations.json').read_text(encoding='utf-8'))
V117_SHA256 = '7273e092db7770fde6bcb918b906a851b296b94c25af3da2a61817497a5fdc22'
if hashlib.sha256(json.dumps(_V117_MANIFEST['translations'], ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V117_SHA256:
    raise ValueError('v0.117 manifest changed')
V117_FIELDS = {(r['asset'], r['pointer']) for r in _V117_MANIFEST['translations']}
if len(V117_FIELDS) != 2794 or len(_V117_MANIFEST['translations']) != len(V117_FIELDS):
    raise ValueError('v0.117 inventory drift')


_V122_MANIFEST = json.loads(Path(__file__).with_name('v122_translations.json').read_text(encoding='utf-8'))
V122_SHA256 = '1538cd4bca7774ca43c419df5b73d5c85ad2eac84cde63b7db3d50079f808367'
if hashlib.sha256(json.dumps(_V122_MANIFEST, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V122_SHA256:
    raise ValueError('v0.122 inventory drift')
V122_FIELDS = {(r['asset'], r['pointer']) for r in _V122_MANIFEST['translations']}

_V123_MANIFEST = json.loads(Path(__file__).with_name('v123_translations.json').read_text(encoding='utf-8'))
V123_SHA256 = '8945100a3a913ce32e1911ee4b55543e426f8c8841fef7bf54b01b9101273db8'
if hashlib.sha256(json.dumps(_V123_MANIFEST, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V123_SHA256:
    raise ValueError('v0.123 inventory drift')
V123_FIELDS = {(r['asset'], r['pointer']) for r in _V123_MANIFEST['translations']}

_V124_MANIFEST = json.loads(Path(__file__).with_name('v124_translations.json').read_text(encoding='utf-8'))
V124_SHA256 = 'aae48b0af5b312558f9ecea1681ae19908f2f4cb3ef0383bd1b0b4399d5ba365'
if hashlib.sha256(json.dumps(_V124_MANIFEST, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V124_SHA256:
    raise ValueError('v0.124 inventory drift')
V124_FIELDS = {(r['asset'], r['pointer']): r for r in _V124_MANIFEST['translations']}


def reviewed_legacy_text(row):
    # Old inventories can still contain these items. Only the pinned display text is allowed.
    return (row['asset'] in V019_DEAD_CRAFTING_ITEM_ASSETS
            and row['pointer'] in ('/description', '/shortdescription')
            and V124_FIELDS.get((row['asset'], row['pointer'])) == row)


_V121_MANIFEST = json.loads(Path(__file__).with_name('v121_translations.json').read_text(encoding='utf-8'))
V121_SHA256 = 'a87958409577b71d190c486eea61c127176344a1d5a39271014a8323ce776ed7'
if hashlib.sha256(json.dumps(_V121_MANIFEST, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V121_SHA256:
    raise ValueError('v0.121 inventory drift')
V121_FIELDS = {(r['asset'], r['pointer']) for r in _V121_MANIFEST['translations']}

_V120_MANIFEST = json.loads(Path(__file__).with_name('v120_translations.json').read_text(encoding='utf-8'))
V120_SHA256 = '4c042f5532a66d11c4a96a715041f3faa15c04bc5047576942908349e84c8dfe'
if hashlib.sha256(json.dumps(_V120_MANIFEST, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V120_SHA256:
    raise ValueError('v0.120 inventory drift')
V120_FIELDS = {(r['asset'], r['pointer']) for r in _V120_MANIFEST['translations']}

_V118_MANIFEST = json.loads(Path(__file__).with_name('v118_translations.json').read_text(encoding='utf-8'))
V118_SHA256 = '1f00dbb45c65eccbfe5ad0923e2b57ae1ea8ee2153f29c9d500f96a7f915fe67'
if hashlib.sha256(json.dumps(_V118_MANIFEST['translations'], ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != V118_SHA256:
    raise ValueError('v0.118 manifest changed')
V118_FIELDS = {(r['asset'], r['pointer']) for r in _V118_MANIFEST['translations']}
if len(V118_FIELDS) != 1340 or len(_V118_MANIFEST['translations']) != len(V118_FIELDS):
    raise ValueError('v0.118 inventory drift')


REQUIREMENT_INVENTORY = {
    'items/generic/crafting/titaniumore.item',
    'items/generic/crafting/polymer.item',
    'items/generic/crafting/uraniumrod.item',
    'items/generic/crafting/plutoniumore.item',
    'items/generic/crafting/durasteelore.item',
    'items/generic/crafting/feroziumore.item',
    'items/generic/crafting/prisiliteore.item',
    'items/generic/crafting/solariumore.item',
    'items/generic/crafting/moonstoneore.item',
    'items/generic/crafting/triangliumore.item',
    'items/generic/crafting/violiumore.item',
    'items/generic/crafting/biosample.item',
}


def allowed(a,p):
    if (a == 'interface/objectcrafting/fu_racializer/fu_racializer.config'
            and p in {'/gui/races1Label/value', '/gui/preview_lbl2/value', '/gui/lblCost/value'}):
        return True
    if (a, p) in COST_FIELDS:
        return True
    if p == '/shortdescription' and a in REQUIREMENT_INVENTORY:
        return True
    if a == 'objects/generic/fu_craftinfo/fu_craftinfo.object':
        return p in {'/shortdescription', '/description', '/category', '/ponexDescription'}
    if a == FURNACE and (p in ('/description', '/shortdescription') or re.fullmatch(
            r'/upgradeStages/[0-2]/(itemSpawnParameters/(shortdescription|description)|'
            r'interactData/paneLayoutOverride/windowtitle/(title|subtitle))', p)):
        return True
    if a.startswith('items/active/weapons/'):
        # FU copies the display names to the card. Ability types are IDs.
        if a.endswith('.activeitem') and p in ('/altAbility/name', '/primaryAbility/name'):
            return True
        if a.endswith('.weaponability') and p == '/ability/name':
            return True
    if (a,p) in V124_FIELDS:
        return True
    if (a,p) in V123_FIELDS or (a,p) in V122_FIELDS or (a,p) in V121_FIELDS or (a,p) in V120_FIELDS:
        return True
    if (a,p) in V118_FIELDS:
        return True
    if (a,p) in V117_FIELDS:
        return True
    if (a,p) in V116_FIELDS:
        return True
    if (a,p) in V115_FIELDS:
        return True
    if (a,p) in V114_ITEM_FIELDS:
        return True
    if (a,p) in V113_FURNITURE_FIELDS:
        return True
    if (a,p) in V112_AUTOMATION_KITCHEN_TRADE_FIELDS:
        return True
    if (a,p) in V111_OUTPOST_PROTECTORATE_TECH_FIELDS:
        return True
    if (a,p) in V110_OBJECT_FAMILIES_FIELDS:
        return True
    if (a,p) in V109_PRODUCE_ITEMS_FIELDS:
        return True
    if (a,p) in V108_PRODUCE_OBJECTS_FIELDS:
        return True
    if (a,p) in V107_SHROOMMERCHANT_FIELDS:
        return True
    if (a,p) in V106_FROGG_FIELDS:
        return True
    if (a,p) in V105_CULTISTMERCHANTS_FIELDS:
        return True
    if (a,p) in V104_CATVISITOR_FIELDS:
        return True
    if (a,p) in V103_PROTECTORATE_FIELDS:
        return True
    if (a,p) in V102_MICRODUNGEONS_FIELDS:
        return True
    if (a,p) in V101_ALIENJUNGLE_FIELDS:
        return True
    if (a,p) in V100_GRANDARENA_FIELDS:
        return True
    if (a,p) in V099_FORESTOFFAE_FIELDS:
        return True
    if (a,p) in V098_LETHEIA_FIELDS:
        return True
    if (a,p) in V097_PENGUINHIGHWAY_FIELDS:
        return True
    if (a,p) in V096_COLOURFUL_FIELDS:
        return True
    if (a,p) in V095_SKYTEMPLE_FIELDS:
        return True
    if (a,p) in V094_JAPANESE_RUINS_FIELDS:
        return True
    if (a,p) in V093_MAGICKA_FIELDS:
        return True
    if (a,p) in V092_PAVILLION_FIELDS:
        return True
    if (a,p) in V091_SUNSET_FIELDS:
        return True
    if (a,p) in V090_MERCHANT_FIELDS:
        return True
    if (a,p) in V089_INFILTRATION_FIELDS:
        return True
    if (a,p) in V088_ANCIENTTEMPLE_FIELDS:
        return True
    if (a,p) in V087_VOLCANOBASE_FIELDS:
        return True
    if (a,p) in V086_SNOWCRASH_FIELDS:
        return True
    if (a,p) in V085_NIGHTAR_FIELDS:
        return True
    if (a,p) in V084_DUNGEON_FIELDS:
        return True
    if (a,p) in V083_MOB_FIELDS:
        return True
    if (a,p) in V082_RADIO_FIELDS:
        return True
    if (a,p) in V081_RADIO_FIELDS:
        return True
    if (a,p) in V080_RADIO_FIELDS:
        return True
    if (a,p) in V079_OUTPOST_FIELDS:
        return True
    if (a,p) in V078_CREW_FIELDS:
        return True
    if (a,p) in V077_CREW_FIELDS:
        return True
    if (a,p) in V076_DIALOGUE_FIELDS:
        return True
    if (a,p) in V075_DIALOGUE_FIELDS:
        return True
    if (a,p) in V074_DIALOGUE_FIELDS:
        return True
    if (a,p) in V073_DIALOGUE_FIELDS:
        return True
    if (a,p) in V072_DIALOGUE_FIELDS:
        return True
    if (a,p) in V0711_OUTPOST_RADIO_FIELDS:
        return True
    if (a,p) in V071_DIALOGUE_FIELDS:
        return True
    if (a,p) in V070_DIALOGUE_FIELDS:
        return True
    if (a,p) in V069_DIALOGUE_FIELDS:
        return True
    if (a,p) in V068_DIALOGUE_FIELDS:
        return True
    if (a,p) in V067_DIALOGUE_FIELDS:
        return True
    if (a,p) in V066_P0_P1_FIELDS:
        return True
    if (a,p) in V0652_SHIP_DIALOG_FIELDS:
        return True
    if (a,p) in V0651_UI_LQA_FIELDS:
        return True
    if (a.startswith('objects/ship/') and 'techstation' in a.lower()
            and re.fullmatch(r'/dialog/(?:wakeUp/[0-4]|wakePlayer/[0-5])/0', p)):
        return True
    if (a,p) in V065_CODEX_FIELDS:
        return True
    if (a,p) in V064_FOOD_FIELDS:
        return True
    if (a,p) in V063_FOOD_FIELDS:
        return True
    if (a,p) in V062_MECH_PART_FIELDS:
        return True
    if (a,p) in V061_FOOD_SERVICE_FIELDS:
        return True
    if (a,p) in V060_MINIBIOME_FIELDS:
        return True
    if (a,p) in V059_MONSTER_FIELDS:
        return True
    if (a,p) in V058_CREATURE_FIELDS:
        return True
    if (a,p) in V057_MONSTER_FIELDS:
        return True
    if (a,p) in V056_TILES_FIELDS:
        return True
    if (a,p) in V055_STRUCTURE_FIELDS:
        return True
    if (a,p) in V054_HONEY_FIELDS:
        return True
    if (a,p) in V053_PEGLACI_FIELDS:
        return True
    if (a,p) in V052_MATERIAL_FIELDS:
        return True
    if (a,p) in V051_PLATFORM_FIELDS:
        return True
    if (a,p) in V050_BEEKEEPING_FIELDS:
        return True
    if (a,p) in V049_WOOD_MATERIAL_FIELDS:
        return True
    if (a,p) in V048_WOOD_TILE_FIELDS:
        return True
    if (a,p) in V047_PLANT_FIELDS:
        return True
    if (a,p) in V046_RACES_SAIL_FIELDS:
        return True
    if (a,p) in V045_QUEST_PATCH_FIELDS:
        return True
    if (a,p) in V044_FINAL_UI_FIELDS:
        return True
    if (a,p) in V043_LIVE_UI_FIELDS:
        return True
    if (a,p) in V042_FUNCTIONAL_UI_FIELDS:
        return True
    if (a,p) in V041_SPACE_STATION_FIELDS:
        return True
    if (a,p) in V040_CHAR_CREATION_FIELDS:
        return True
    if (a,p) in V039_STAT_WINDOW_FIELDS:
        return True
    if (a,p) in V038_EXTRA_STATS_FIELDS:
        return True
    if (a,p) in V037_KHEAA_ROUTER_FIELDS:
        return True
    if (a,p) in V036_SHIP_NAMEPLATE_FIELDS:
        return True
    if (a,p) in V035_MATMOD_UI_FIELDS:
        return True
    if (a,p) in V034_COCKPIT_DESCRIPTION_FIELDS:
        return True
    if (a,p) in V033_COCKPIT_UI_FIELDS:
        return True
    if (a,p) in V032_MACHINE_UI_FIELDS:
        return True
    if (a,p) in V0312_RESEARCH_UI_FIELDS:
        return True
    if (a,p) in V0311_QUEST_UI_FIELDS:
        return True
    if (a,p) in V031_SAIL_UI_FIELDS:
        return True
    if a in V030_RESEARCH_GEAR_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V029_TIER5_ARMOR_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V028_TIER5_COMBAT_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V027_TIER4_ARMOR_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V026_TIER3_ARMOR_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V025_EARLY_ARMOR_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V024_TIER4_REMAINING_COMBAT_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V023_TIER4_CORE_COMBAT_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V022_TIER3_COMBAT_ASSETS:
        return p in ('/shortdescription','/description')
    if a in V022_MASTER_MANIPULATOR_ASSETS:
        if a=='items/augments/quest/humanartifact.augment':
            return p in ('/shortdescription','/description','/augment/displayName')
        return p in ('/shortdescription','/description')
    if a in V021_EARLY_WEAPON_ASSETS:
        return v021_weapon_pointer(p)
    if a in V020_ACTIVE_QUEST_ASSETS:
        return v020_quest_pointer(p)
    if v019_crafting_item(a,p):
        return True
    if a in V018_OBJECT_ASSETS:
        return v018_object_pointer(a,p)
    if a in V017_CRAFTING_ASSETS:
        return v017_crafting_pointer(p)
    if a=='zb/researchTree/data.config':
        return bool(re.fullmatch(r'/strings/(info/[01]|currencies/(money|essence|fuscienceresource|fumadnessresource|fugeneticmaterial))',p))
    if a=='zb/researchTree/researchTree.config':
        return p in ('/gui/researchButton/caption','/gui/infoList/children/unlocksLabel/value','/gui/title/value','/gui/consumptionText/value')
    if a=='zb/questList/data.config':
        return p in ('/strings/questlines/fu_sciences/title','/strings/questlines/fu_sciences/description','/strings/questlines/fu_kevin_tasks/title','/strings/questlines/fu_kevin_tasks/description','/strings/sublines/fu_kevin','/strings/questlines/fu_battle/title','/strings/questlines/fu_battle/description','/strings/sublines/fu_monsters','/strings/sublines/fu_gear','/strings/questlines/fu_byos/title','/strings/questlines/fu_byos/description','/strings/sublines/fu_byosbasics') or bool(re.fullmatch(r'/strings/sublines/fu_(physics|chemistry|electronics|genetics|mechanical)',p))
    if a in ('zb/researchTree/fu_geology.config','zb/researchTree/fu_agriculture.config','zb/researchTree/fu_chemistry.config','zb/researchTree/fu_engineering.config','zb/researchTree/fu_power.config','zb/researchTree/fu_craftsmanship.config','zb/researchTree/fu_warcraft.config'):
        tree=PurePosixPath(a).stem
        return p==f'/strings/trees/{tree}' or bool(re.fullmatch(r'/strings/research/[A-Za-z0-9_]+/[01]',p))
    if a=='zb/researchTree/madness.config':
        return p=='/strings/trees/frackinuniversemadness' or bool(re.fullmatch(r'/strings/research/[A-Za-z0-9_]+/[01]',p))
    if a.startswith('quests/fu_questlines/tutorial/') and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if (a.startswith('quests/fu_questlines/science/') or a in SCIENCE_EXTERNAL_QUEST_ASSETS) and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if a.startswith('quests/fu_questlines/outpost/bees/') and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if a.startswith('quests/fu_questlines/outpost/booze/') and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if a in OUTPOST_SHOP_QUEST_ASSETS:
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if (a.startswith('quests/fu_questlines/outpost/kevin_tasks/') or a.startswith('quests/fu_questlines/outpost/khe_stuff/')) and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if a.startswith('quests/fu_questlines/battle/') and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription')
    if a.startswith('quests/fu_questlines/other/') and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText','/scriptConfig/turnInDescription')
    if a.startswith('quests/fu_questlines/byos/') and a.endswith('.questtemplate'):
        return p in ('/title','/text','/completionText') or bool(re.fullmatch(r'/scriptConfig/descriptions/[A-Za-z0-9_]+',p))
    if a=='radiomessages/fu_quests.radiomessages':
        return bool(re.fullmatch(r'/[A-Za-z0-9_-]+/text',p))
    if a in ('objects/crafting/matterassembler/prototyper.object','objects/crafting/designlab/designlab.object','objects/crafting/chemlab/chemlab.object'):
        return p in ('/shortdescription','/description') or bool(re.fullmatch(r'/upgradeStages/[012]/(itemSpawnParameters/(description|shortdescription)|interactData/paneLayoutOverride/lbl(Title|SubTitle)/value)',p))
    if a=='objects/crafting/powerstation/powerstation.object':
        return p in ('/shortdescription','/description') or bool(re.fullmatch(r'/upgradeStages/[01]/(itemSpawnParameters/(description|shortdescription)|interactData/paneLayoutOverride/lbl(Title|SubTitle)/value)',p))
    if a=='objects/crafting/sproutingtable/sproutingtable.object':
        return p in ('/description','/subtitle','/shortdescription','/apexDescription','/avianDescription','/floranDescription','/glitchDescription','/humanDescription','/hylotlDescription')
    if a=='objects/crafting/xenostation/xenolab.object':
        return p in ('/description','/subtitle','/shortdescription')
    if a in ('objects/crafting/xenostationadvnew/xenostationadvnew.object','objects/crafting/fu_growingtray/fu_growingtray.object','objects/power/irongrowingtray/irongrowingtray.object','objects/power/isn_hydroponicstray/isn_hydroponicstray.object','objects/bees/beestation/beestation.object','objects/bees/beerefuge/beerefuge.object','items/generic/crafting/precursor/precursorfluid.item','items/generic/crafting/chemlab/aliencompound.item','items/liquids/shadowgasliquid.liqitem','items/generic/crafting/ff_plastic.item','items/generic/crafting/cellmateria.item','items/generic/crafting/chemlab/cell_spliced.item','items/generic/crafting/chemlab/unstableparticles.item','items/generic/crafting/fu_hydrogenmetallic.item','items/generic/crafting/quietusore.item','items/generic/crafting/ammoniumsulfate.item'):
        return p in ('/description','/shortdescription')
    science_chemistry_assets=load_rule('science_chemistry_assets')
    if a in science_chemistry_assets:
        return p in ('/description','/shortdescription')
    science_electronics_assets=load_rule('science_electronics_assets')
    if a in science_electronics_assets:
        return p in ('/description','/shortdescription')
    science_genetics_assets=load_rule('science_genetics_assets')
    if a in science_genetics_assets:
        return p in ('/description','/shortdescription')
    if a=='objects/crafting/clonelab/clonelab.object':
        return p in ('/subtitle','/description','/shortdescription')
    if a=='items/generic/crafting/matterassembler/electromagnet.item':
        return p in ('/description','/shortdescription')
    if a=='items/augments/back/environment/acidimmunity.augment':
        return p in ('/description','/shortdescription','/augment/displayName')
    if a=='items/materials/blackglass.matitem':
        return p in ('/description','/shortdescription','/glitchdescription','/florandescription','/novakiddescription')
    if a in ('items/generic/crafting/fissionfurnace/protocitebar.item','items/generic/crafting/isotopes/tritium.item','items/generic/crafting/teleportercore.item'):
        return p in ('/description','/shortdescription')
    if a=='objects/crafting/handmill/handmill.object':
        return p in ('/category','/description','/shortdescription','/subtitle')
    if a=='interface/windowconfig/beerefuge.config':
        return p in ('/paneLayout/lblTitle/value','/paneLayout/lblSubTitle/value','/paneLayout/lblProduct/value','/paneLayout/btnCraft/caption','/paneLayout/btnStopCraft/caption','/paneLayout/filter/hint','/paneLayout/scrollArea/children/itemList/schema/listTemplate/itemName/value')
    if a in ('items/generic/crafting/matterassembler/ff_focusingarray.item','items/generic/crafting/matterassembler/powercore.item','items/generic/crafting/matterassembler/nuclearcore.item','items/generic/crafting/matterassembler/particlecore.item','objects/crafting/fu_shipcraftingtable/fu_shipcraftingtable.object'):
        return p in ('/description','/shortdescription')
    if a in ('objects/crafting/extractionlab/extractionlab.object','objects/crafting/extractionlabadv/extractionlabadv.object'):
        return p in ('/category','/description','/shortdescription','/subtitle')
    if a in ('objects/crafting/sciencelaptop/sciencelaptop0.object','objects/crafting/sciencelaptop/sciencelaptop1.object','objects/crafting/sciencelaptop/sciencelaptop2.object','objects/crafting/sciencelaptop/dataserver.object','objects/generic/labfurniture/fulargeterminal/fulargeterminal.object'):
        return p in ('/category','/description','/shortdescription')
    if a=='interface/windowconfig/fu_shipcraftingtable.config':
        return p in ('/paneLayout/windowtitle/title','/paneLayout/windowtitle/subtitle','/paneLayout/btnCraft/caption','/paneLayout/btnStopCraft/caption','/paneLayout/lblProduct/value','/paneLayout/filter/hint','/paneLayout/scrollArea/children/itemList/schema/listTemplate/itemName/value')
    if a=='objects/ship/fu_ftldrive/fu_stldrive.object':
        return p in ('/description','/shortdescription','/apexDescription','/avianDescription','/floranDescription','/glitchDescription','/humanDescription','/hylotlDescription','/novakidDescription')
    if a=='objects/ship/fu_ftldrive/fu_ftldrivesmall.object':
        return p in ('/description','/shortdescription','/apexDescription','/avianDescription','/floranDescription','/glitchDescription','/humanDescription','/hylotlDescription','/novakidDescription')
    if a=='items/tools/mmgravgun2.beamaxe':
        return p in ('/description','/shortdescription','/category')
    outpost_bee_assets=load_rule('outpost_bee_assets')
    if a in outpost_bee_assets:
        return p in ('/description','/shortdescription','/subtitle')
    outpost_shop_assets=load_rule('outpost_shop_assets')
    if a in outpost_shop_assets:
        return p in ('/description','/shortdescription')
    outpost_kevin_khe_assets=load_rule('outpost_kevin_khe_assets')
    if a in outpost_kevin_khe_assets:
        return p in ('/description','/shortdescription') or (a=='items/throwables/beebriefcase/fu_beebriefcasekevin.activeitem' and p=='/notOnPlanetMessage')
    battle_target_assets=load_rule('battle_target_assets')
    if a in battle_target_assets:
        return p in ('/description','/shortdescription') or (a=='items/augments/quest/warbotartifact.augment' and p=='/augment/displayName')
    remaining_quest_target_assets=load_rule('remaining_quest_target_assets')
    if a in remaining_quest_target_assets:
        return p in ('/description','/shortdescription')
    power_assets=load_rule('power_assets')
    if a in power_assets:
        if a=='objects/crafting/wiringstation/wiringstation.object' and p in ('/interactData/paneLayoutOverride/windowtitle/title','/interactData/paneLayoutOverride/windowtitle/subtitle'):
            return True
        return bool(re.fullmatch(r'/(description|shortdescription|subtitle|category|[A-Za-z]+Description)',p))
    layered_craftsmanship_assets=load_rule('layered_craftsmanship_assets')
    if a=='objects/crafting/upgradeablecraftingobjects/craftingfurniture/craftingfurniture.object':
        return p=='/shortdescription' or bool(re.fullmatch(r'/upgradeStages/[01]/itemSpawnParameters/shortdescription',p))
    if a=='objects/crafting/upgradeablecraftingobjects/inventorstable/inventorstable.object':
        return p=='/shortdescription' or bool(re.fullmatch(r'/upgradeStages/[012]/itemSpawnParameters/shortdescription',p))
    if a=='objects/crafting/woodencookingtable/woodencookingtable.object':
        return bool(re.fullmatch(r'/upgradeStages/[01]/(itemSpawnParameters/(description|shortdescription|[A-Za-z]+Description)|interactData/paneLayoutOverride/windowtitle/(title|subtitle))',p))
    if a=='objects/crafting/upgradeablecraftingobjects/craftingwheel/craftingwheel.object':
        return p=='/shortdescription' or bool(re.fullmatch(r'/upgradeStages/[01]/itemSpawnParameters/shortdescription',p)) or bool(re.fullmatch(r'/upgradeStages/2/(itemSpawnParameters/(description|shortdescription|[A-Za-z]+Description)|interactData/paneLayoutOverride/lbl(Title|SubTitle)/value)',p))
    if a=='objects/crafting/upgradeablecraftingobject/slimecentrifuge/slimecentrifuge.object':
        return p in ('/description','/shortdescription') or bool(re.fullmatch(r'/upgradeStages/[012]/(itemSpawnParameters/(description|shortdescription|[A-Za-z]+Description)|interactData/paneLayoutOverride/windowtitle/(title|subtitle))',p))
    madness_simple_assets=load_rule('madness_simple_assets')
    if a in madness_simple_assets:
        return p in ('/description','/shortdescription')
    if a in ('objects/minibiome/elder/embalmingtable/embalmingtable.object','objects/power/psioniclab/psioniclab.object'):
        return p in ('/description','/shortdescription','/category')
    if a=='objects/crafting/psionicloader/psionicloader.object':
        return p in ('/description','/shortdescription','/subtitle')
    if a=='interface/windowconfig/psionicbench.config':
        return p in ('/paneLayout/lblProduct/value','/paneLayout/btnCraft/caption','/paneLayout/btnStopCraft/caption','/paneLayout/filter/hint','/paneLayout/scrollArea/children/itemList/schema/listTemplate/itemName/value')
    tutorial_target_simple_assets=load_rule('tutorial_target_simple_assets')
    if a in tutorial_target_simple_assets:
        return p in ('/description','/shortdescription')
    if a in ('objects/power/fu_rockbreaker/fu_rockbreaker.object','objects/bees/woodencentrifuge/woodencentrifuge.object','objects/crafting/fu_woodensifter/fu_woodensifter.object'):
        return p in ('/description','/shortdescription','/category')
    if a=='objects/bees/ironcentrifuge/ironcentrifuge.object':
        return p in ('/description','/shortdescription','/subtitle','/category')
    if a=='objects/crafting/armory/armory.object':
        return p in ('/description','/shortdescription') or bool(re.fullmatch(r'/upgradeStages/[012]/(itemSpawnParameters/(description|shortdescription)|interactData/paneLayoutOverride/lbl(Title|SubTitle)/value)',p))
    if a=='objects/crafting/upgradeablecraftingobjects/craftinganvil/craftinganvil.object':
        return p=='/shortdescription' or bool(re.fullmatch(r'/upgradeStages/[012]/itemSpawnParameters/shortdescription',p))
    if a=='items/armors/backitems/breathprotection/breathprotection.back':
        return p in ('/description','/shortdescription')
    craftsmanship_assets=load_rule('craftsmanship_assets')
    if a in craftsmanship_assets:
        if a=='objects/colonysystem2/colonystation/colonystation.object' and p in ('/interactData/paneLayoutOverride/windowtitle/title','/interactData/paneLayoutOverride/windowtitle/subtitle'):
            return True
        return bool(re.fullmatch(r'/(description|shortdescription|[A-Za-z]+Description)',p))
    booze_machine_assets=load_rule('booze_machine_assets')
    if a in booze_machine_assets:
        return p in ('/description','/shortdescription') or (a=='objects/crafting/starbooze/rainbarrel/rainbarrel.object' and p=='/subtitle')
    booze_item_assets=load_rule('booze_item_assets')
    if a in booze_item_assets:
        return p in ('/description','/shortdescription')
    return False

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--catalog',type=Path,default=Path(__file__).with_name('ceviriler.json'))
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--source-dir',type=Path)
    args=ap.parse_args()
    if args.output.exists():ap.error('Çıktı klasörü zaten var.')

    ledger=json.loads(args.catalog.read_text(encoding='utf-8'))
    tm_policy=json.loads(Path(__file__).with_name('translation_memory_exceptions.json').read_text(encoding='utf-8'))
    tm_exceptions={x['en'] for x in tm_policy.get('exceptions',[])}
    locked_policy=json.loads(Path(__file__).with_name('locked_terms.json').read_text(encoding='utf-8'))
    locked_exact=locked_policy.get('exact_source_rules',{})
    locked_forbidden=locked_policy.get('forbidden_regexes',[])
    source_validation=verify_source(args.source_dir)
    integrity=validate_project(ledger['translations'])
    from generate_v133 import reviewed_catalog
    rows, revision = reviewed_catalog(ledger)
    tm_exceptions.update(e['en'] for e in revision['memory_reviews'])
    integrity['editorial_changes'] = len(revision['edits']) + len(revision['shared']) + len(revision['display'])
    integrity['inventory_links'] = len(revision['references'])
    groups=defaultdict(list);seen=set();colorfix=0;translation_memory=defaultdict(set)
    for r in rows:
        a,p=r['asset'],r['pointer']
        if PurePosixPath(a).is_absolute() or '..' in PurePosixPath(a).parts or '\\' in a:raise ValueError('Güvensiz asset yolu: '+a)
        if (a,p) in seen:raise ValueError('Yinelenen alan: '+a+p)
        seen.add((a,p))
        if a in V018_DEAD_OBJECT_ASSETS:raise ValueError('Runtime bağlantısı olmayan v0.18 nesnesi: '+a)
        if a in V019_DEAD_CRAFTING_ITEM_ASSETS and not reviewed_legacy_text(r):raise ValueError('Runtime bağlantısı olmayan/deprecated v0.19 üretim eşyası: '+a)
        if a in V020_INACTIVE_QUEST_ASSETS:raise ValueError('Oyuncuya görünmeyen/erişilemeyen v0.20 görevi: '+a)
        if not allowed(a,p):raise ValueError('Oyuncu metni olmayan alan: '+a+p)
        if nonvisible_research_pointer(a,p):raise ValueError('Aktif araştırma düğümüne bağlı olmayan metin: '+a+p)
        if a in NONVISIBLE_QUEST_ASSETS:raise ValueError('Aktif görev zincirine bağlı olmayan/kırık görev: '+a)
        if 'İngilizce adı:' in r['tr']:raise ValueError('İngilizce fallback/gloss: '+a+p)
        if r['en'].strip()=='Replace Me':raise ValueError('Runtime listTemplate dummy metni kataloğa alınamaz: '+a+p)
        if any(x in r['tr'] for x in BAD_TR_PATTERNS):raise ValueError('Bilinen Türkçe LQA hatası: '+a+p)
        plain_en=COLOR.sub('',r['en']).strip();plain_tr=COLOR.sub('',r['tr']).strip()
        if plain_en in locked_exact and plain_tr!=locked_exact[plain_en]:raise ValueError('LOCKED terminoloji ihlali: '+a+p+' -> '+locked_exact[plain_en])
        for rule in locked_forbidden:
            flags=re.IGNORECASE if rule.get('ignore_case') else 0
            if re.search(rule['pattern'],r['tr'],flags):raise ValueError(rule.get('message','Terminoloji ihlali')+' '+a+p)
        if 'kraliçe arı' in r['tr'].casefold():raise ValueError('Kilitli arıcılık terimi ihlali (Ana Arı): '+a+p)
        if LOWERCASE_MECH.search(r['tr']):raise ValueError('Kilitli Mech yazımı ihlali (Mech büyük harfle): '+a+p)
        if p=='/shortdescription' and re.search(r'\bGreaves\b', r['en']) and not re.search(r'Baldırl(?:ık|ığı)(?: Mk\. 2)?$', r['tr']):raise ValueError('Kilitli Greaves -> Baldırlık terminolojisi ihlali: '+a+p)
        if a=='items/armors/biome/garden/quiver/air/airback.back' and p=='/shortdescription' and r['tr']!='Beceri Sadağı':raise ValueError('Kilitli Skill Quiver -> Beceri Sadağı terminolojisi ihlali: '+a+p)
        if a=='items/active/weapons/ranged/unique/science/irradiator/isn_irradiator.activeitem' and p=='/shortdescription' and r['tr']!='Radyasyon Yayıcı':raise ValueError('Kilitli Irradiator -> Radyasyon Yayıcı terminolojisi ihlali: '+a+p)
        if a=='objects/crafting/pethealingstation/pethealingstationauto.object' and p=='/subtitle' and r['tr']!='Yaralı evcil hayvanlar için':raise ValueError('Pet Healing Station kaynak-anlam düzeltmesi korunmalı: '+a+p)
        if a=='interface/windowconfig/beerefuge.config' and p=='/paneLayout/btnCraft/caption' and r['tr']!='Takas Et':raise ValueError('Arı Barınağı karma eylem etiketi Takas Et olmalı: '+a+p)
        if Counter(COLOR.findall(r['en']))!=Counter(COLOR.findall(r['tr'])):
            if not r.get('qa',{}).get('allow_color_fix'):raise ValueError('Renk kodu uyuşmazlığı: '+a+p)
            colorfix+=1
        if Counter(CONTROL.findall(r['en']))!=Counter(CONTROL.findall(r['tr'])):
            if not r.get('qa',{}).get('allow_control_fix'):raise ValueError('Kontrol kodu uyuşmazlığı: '+a+p)
        if Counter(PRINTF.findall(r['en']))!=Counter(PRINTF.findall(r['tr'])):
            raise ValueError('Printf yer tutucusu uyuşmazlığı: '+a+p)
        if Counter(ICON.findall(r['en']))!=Counter(ICON.findall(r['tr'])):
            raise ValueError('Tooltip ikon uyuşmazlığı: '+a+p)
        if r['en'].count('\t')!=r['tr'].count('\t') and not r.get('qa',{}).get('allow_tab_fix'):
            raise ValueError('Sekme uyuşmazlığı: '+a+p)
        if signed_nums(numeric_source(r))!=signed_nums(r['tr']):
            raise ValueError('İşaretli sayı uyuşmazlığı: '+a+p)
        if numeric_source(r).count('%')!=r['tr'].count('%'):
            raise ValueError('Yüzde işareti uyuşmazlığı: '+a+p)
        if Counter(BRACE_PLACEHOLDER.findall(r['en']))!=Counter(BRACE_PLACEHOLDER.findall(r['tr'])):
            raise ValueError('Süslü parantez yer tutucusu uyuşmazlığı: '+a+p)
        if Counter(DOLLAR_PLACEHOLDER.findall(r['en']))!=Counter(DOLLAR_PLACEHOLDER.findall(r['tr'])):
            raise ValueError('Değişken yer tutucusu uyuşmazlığı: '+a+p)
        if r['en'].count('\n')!=r['tr'].count('\n'):
            raise ValueError('Satır sonu uyuşmazlığı: '+a+p)
        if nums(numeric_source(r))!=nums(r['tr']) and not r.get('qa',{}).get('allow_number_fix'):raise ValueError('Sayı uyuşmazlığı: '+a+p)
        translation_memory[r['en']].add(r['tr'])
        groups[a].append(r)

    for source_text,translations in translation_memory.items():
        if len(translations)>1 and source_text not in tm_exceptions:
            raise ValueError('Çeviri belleği tutarsızlığı: '+source_text+' -> '+repr(sorted(translations)))

    if args.source_dir:
        config = args.source_dir / 'scripts/kheAA/transferconfig.config'
        if set(parse_jsonc(config.read_text(encoding='utf-8-sig'))['categories']) != load_rule('FU_TRANSFER_CATEGORY_KEYS'):
            raise ValueError('Transfer category rules differ from pinned FU')
    # Keep validating historical translations against their pinned source, but
    # never substitute an identifier consumed by FU's sorting and selling code.
    patches={}
    emitted = []
    for a,rs in sorted(groups.items()):
        emitted.extend(r for r in rs if not protected_category(r['pointer'], r['en']))
        patch=translation_patch(a,rs)
        fixture={'__qa_sentinel__':{'id':'unchanged_internal_id','cost':12345,'script':'/unchanged.lua'}}
        for r in rs:seed(fixture,r['pointer'],r['en'])
        result=simulate(fixture,patch)
        for r in rs:
            if read_at(result,r['pointer']) != runtime_text(r):raise AssertionError(a+r['pointer'])
        if args.source_dir:
            source=args.source_dir/a
            direct_rows = [r for r in rs if not r.get('qa',{}).get('layered_source')]
            if direct_rows:
                if not source.is_file():
                    raise FileNotFoundError(source)
                # read_text() folds CRLF into LF on Windows, including literal
                # newlines inside JSON strings. Decode bytes to preserve the
                # values that Starbound will actually test at runtime.
                data = parse_jsonc(source.read_bytes().decode('utf-8-sig'))
                for row in direct_rows:
                    actual = read_at(data, row['pointer'])
                    if actual != row['en'] and not (isinstance(actual,str)
                            and actual.replace('\r\n','\n') == row['en']):
                        raise ValueError('Direct source mismatch: ' + a + row['pointer'])
                applied = simulate(data, patch)
                for row in direct_rows:
                    if read_at(applied, row['pointer']) != runtime_text(row):
                        raise ValueError('Runtime source patch did not translate: ' + a + row['pointer'])
            patch_cache = {}
            if (args.source_dir/(a+'.patch')).is_file():
                for row in rs:
                    touched, overlay_value = source_patch_value(a, row['pointer'], args.source_dir, patch_cache)
                    if (touched and (not isinstance(overlay_value, str)
                            or overlay_value.replace('\r\n','\n') != row['en'])
                            and row.get('qa', {}).get('source_patch') != a+'.patch'):
                        raise ValueError('Unreviewed FU overlay mismatch: ' + a + row['pointer'])
            for row in rs:
                qa = row.get('qa', {})
                if not qa.get('layered_source'):
                    continue
                if qa.get('source_patch'):
                    actual = verify_layered_row(row, args.source_dir, patch_cache)
                    layered_fixture = {}
                    if a == 'quests/generated/locations.config':
                        # Location IDs such as "1" and "entrance" are siblings
                        # in a JSON object, not entries of a numeric array.
                        layered_fixture[tokens(row['pointer'])[0]] = {}
                    seed(layered_fixture, row['pointer'], actual)
                    if read_at(simulate(layered_fixture, patch), row['pointer']) != runtime_text(row):
                        raise ValueError('Runtime layered patch did not translate: ' + a + row['pointer'])
                elif not qa.get('external_base_verified'):
                    raise ValueError('Missing external source provenance: ' + a + row['pointer'])
        if patch:
            patches[a] = patch + layout_batches(a, patch)

    # Lua gibi JSON Patch uygulanamayan görünür metinler için kaynak-kilitli ham override.
    raw_assets={};raw_string_count=0
    raw_manifest_path=Path(__file__).with_name('raw_text_translations.json')
    if raw_manifest_path.is_file():
        raw_manifest=json.loads(raw_manifest_path.read_text(encoding='utf-8'))
        validate_manifest_pin(raw_manifest, Path(__file__).parent)
        for spec in raw_manifest.get('assets',[]):
            a=spec['asset']
            if PurePosixPath(a).is_absolute() or '..' in PurePosixPath(a).parts or '\\' in a:raise ValueError('Güvensiz ham asset yolu: '+a)
            replacements=spec.get('replacements',[])
            if args.source_dir:
                source=args.source_dir/a
                if not source.is_file():raise FileNotFoundError(source)
                verify_source_blob(spec, source)
                content=source.read_text(encoding='utf-8-sig')
                for r in replacements:
                    expected=int(r.get('expected_count',1))
                    if content.count(r['old'])!=expected:raise ValueError('Ham kaynak uyuşmazlığı: '+a+' | '+r.get('display_en',r['old']))
                    content=content.replace(r['old'],r['new'])
                    raw_string_count+=expected
            else:
                template=Path(__file__).parent/'raw_overrides'/a
                if not template.is_file():raise FileNotFoundError(template)
                content=template.read_text(encoding='utf-8-sig')
                for r in replacements:
                    expected=int(r.get('expected_count',1))
                    if content.count(r['old'])!=0 or content.count(r['new'])!=expected:raise ValueError('Ham override doğrulaması başarısız: '+a+' | '+r.get('display_tr',r['new']))
                    raw_string_count+=expected
            raw_assets[a]=content

    # Kaynak-kilitli Lua davranış düzeltmeleri. Bunlar çeviri birimi sayılmaz,
    # fakat pinned FU kodunda exact-match doğrulaması olmadan pakete giremez.
    runtime_manifest_path=Path(__file__).with_name('raw_runtime_overrides.json')
    if runtime_manifest_path.is_file():
        runtime_manifest=json.loads(runtime_manifest_path.read_text(encoding='utf-8'))
        validate_manifest_pin(runtime_manifest, Path(__file__).parent)
        for spec in runtime_manifest.get('assets',[]):
            a=spec['asset']
            if PurePosixPath(a).is_absolute() or '..' in PurePosixPath(a).parts or '\\' in a:
                raise ValueError('Güvensiz runtime override yolu: '+a)
            if args.source_dir:
                source=args.source_dir/a
                if not source.is_file():raise FileNotFoundError(source)
                verify_source_blob(spec, source)
                content=raw_assets.get(a, source.read_text(encoding='utf-8-sig'))
                for r in spec.get('replacements',[]):
                    expected=int(r.get('expected_count',1))
                    if content.count(r['old'])!=expected:
                        raise ValueError('Runtime override kaynak uyuşmazlığı: '+a)
                    content=content.replace(r['old'],r['new'])
            else:
                template=Path(__file__).parent/'raw_overrides'/a
                if not template.is_file():raise FileNotFoundError(template)
                content=raw_assets.get(a, template.read_text(encoding='utf-8-sig'))
                for r in spec.get('replacements',[]):
                    expected=int(r.get('expected_count',1))
                    if content.count(r['old'])!=0 or content.count(r['new'])!=expected:
                        raise ValueError('Runtime override şablon doğrulaması başarısız: '+a)
            raw_assets[a]=content

    if args.source_dir:
        for asset, content in raw_assets.items():
            template = Path(__file__).parent / 'raw_overrides' / asset
            if not template.is_file() or template.read_text(encoding='utf-8-sig') != content:
                raise ValueError('Raw template/pinned build drift: ' + asset)

    custom_assets = load_custom_assets(Path(__file__).parent)
    from item_tooltips import equipment_patches
    gear_labels = equipment_patches(Path(__file__).parent)
    from crafting_cards import CATEGORY_NAMES, category_batches, crafting_patches, validate_card_sources
    cards = crafting_patches(Path(__file__).parent)
    if args.source_dir and cards:
        validate_card_sources(Path(__file__).parent, args.source_dir)
    for asset in list(custom_assets):
        if asset in raw_assets or (asset.endswith('.patch') and asset[:-6] in patches
                                   and asset != 'items/categories.config.patch'):
            raise ValueError('Custom asset collides with a translated asset: ' + asset)
        # Only approved category display strings may be added or updated.
        if asset == 'items/categories.config.patch':
            label = '/labels/Console'
            if json.loads(custom_assets[asset]) != [
                [{'op': 'test', 'path': label, 'inverse': True},
                 {'op': 'add', 'path': label, 'value': 'Konsol'}],
                [{'op': 'test', 'path': label, 'value': 'Console'},
                 {'op': 'replace', 'path': label, 'value': 'Konsol'}],
            ] + category_batches():
                raise ValueError('Unexpected category label patch')
            paths = {label} | {'/labels/' + name for name in CATEGORY_NAMES}
            if args.source_dir:
                source_text = (args.source_dir / asset).read_text(encoding='utf-8-sig')
                if any(json.dumps(path) in source_text for path in paths):
                    raise ValueError('FU already supplies a custom category label')
            # Both sets of guarded operations must live in one .patch file.
            batches = patches[asset[:-6]]
            if any(op['path'] in paths for batch in batches for op in batch):
                raise ValueError('Duplicate category label')
            batches.extend(json.loads(custom_assets.pop(asset)))
            continue
        if asset in cards:
            # FU extends some vanilla previews with its own .patch.
            # The source and layout were pinned above. Keep both patches.
            if custom_assets[asset] != cards[asset]:
                raise ValueError('Unexpected crafting preview: ' + asset)
            continue
        if asset in gear_labels:
            # Base-game labels have no FU write. Their exact source is guarded
            # in the patch, and the independent manifest is hash-pinned.
            if args.source_dir:
                target = asset[:-6]
                base = args.source_dir / target
                doc = parse_jsonc(base.read_text(encoding='utf-8-sig')) if base.is_file() else None
                cache = {}
                seen = set()
                for check, _ in json.loads(gear_labels[asset]):
                    pointer = check['path']
                    if pointer in seen:  # Known companion spelling, not a FU source.
                        continue
                    seen.add(pointer)
                    touched, value = source_patch_value(target, pointer, args.source_dir, cache)
                    if doc is not None and not touched:
                        touched, value = True, read_at(doc, pointer)
                    if touched and value != check['value']:
                        raise ValueError('Tooltip source mismatch: ' + target + pointer)
            continue
        if args.source_dir and asset != 'player.config.patch' and (args.source_dir / asset).exists():
            raise ValueError('Custom asset collides with pinned FU source: ' + asset)

    from production_cards import encoded, reviewed_production_patches
    production = reviewed_production_patches(Path(__file__).parent)
    for asset, extension in production.items():
        if asset[:-6] in patches:
            patches[asset[:-6]].extend(extension)
        elif asset in custom_assets:
            custom_assets[asset] = encoded(json.loads(custom_assets[asset]) + extension)
        else:
            custom_assets[asset] = encoded(extension)
    paths = [a + '.patch' for a in patches] + list(raw_assets) + list(custom_assets)
    if len(paths) != len({a.casefold() for a in paths}):
        raise ValueError('Case-insensitive collision in the output tree')

    args.output.mkdir(parents=True)
    mod=args.output/'FU_Turkce';mod.mkdir()
    metadata={'name':'FU_Turkce','friendlyName':'FU Türkçe (Beta)',
      'author':'FU Türkçe',
      'version':ledger['translation_version'],
      'description':"Frackin' Universe için Türkçe yerelleştirme. Araştırma, görevler, üretim, makineler ve ekipman metinlerini içerir.",
      'requires':['FrackinUniverse'],'priority':9000}
    (mod/'_metadata').write_bytes((json.dumps(metadata,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    for a,p in patches.items():
        d=mod/(a+'.patch');d.parent.mkdir(parents=True,exist_ok=True)
        d.write_bytes((json.dumps(p,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    for a,content in raw_assets.items():
        d=mod/a;d.parent.mkdir(parents=True,exist_ok=True)
        d.write_bytes(content.encode('utf-8'))
    for asset, content in custom_assets.items():
        target=mod/asset;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
    stats={'fields':len(emitted),'preserved_transfer_keys':len(rows)-len(emitted),'patch_assets':len(patches),'raw_assets':len(raw_assets),
           'custom_assets':len(custom_assets),'assets':len(patches)+len(raw_assets)+len(custom_assets),
           'raw_strings':raw_string_count,'color_fixes':colorfix,'static_qa':'PASS',
           'in_game_lqa':'NOT TESTED',**integrity}
    if args.source_dir:
        stats['source_field_coverage'] = {
            'direct': sum(not r.get('qa', {}).get('layered_source') for r in emitted),
            'fu_patch': sum(bool(r.get('qa', {}).get('source_patch')) for r in emitted),
            'external_ledger_only': sum(bool(r.get('qa', {}).get('layered_source'))
                                        and not r.get('qa', {}).get('source_patch') for r in emitted),
        }
    result=record_validation(args.output,stats,args.catalog,source_validation)
    print(json.dumps(result,ensure_ascii=False))
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,KeyError,TypeError,IndexError,OSError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr);raise SystemExit(1)
