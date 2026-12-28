"""Exact-source gate for the approved v0.111 content manifest."""
from __future__ import annotations

import argparse
from pathlib import Path

import build_validate as build
from plan_translation import digest, read
from write_build_evidence import verify_source
from revision_v119 import prior_rows

TOOLS = Path(__file__).resolve().parent
APPROVED_ROWS_SHA256 = 'c0a820037bc6cf0ff7e0c5045afd841814d9f9f480822a825c7ccaf468d685f2'

LAYERED_FIELDS = {
    ('objects/mission/bossdoor/bossdoor.object', '/slimepersonDescription'),
    ('objects/mission/graffiti-thewayisblocked/thewayisblocked.object', '/slimepersonDescription'),
    ('objects/mission/hangingguardian/hangingguardian.object', '/description'),
    ('objects/mission/hylotlmission/librarybookcaseHUGEdamage/librarybookcaseHUGEdamage.object', '/slimepersonDescription'),
    ('objects/mission/hylotlmission/librarybookcaseL2damage/librarybookcaseL2damage.object', '/slimepersonDescription'),
    ('objects/mission/lunarbasebunk/lunarbasebunk.object', '/slimepersonDescription'),
    ('objects/mission/lunarbaselaser/lunarbaselaser.object', '/slimepersonDescription'),
    ('objects/mission/mechplatform/mechplatform.object', '/slimepersonDescription'),
    ('objects/outpost/2stopteleshop/2stoptele.object', '/slimepersonDescription'),
    ('objects/outpost/bathroomsink/bathroomsink.object', '/slimepersonDescription'),
    ('objects/outpost/bathroomstall/bathroomstall.object', '/slimepersonDescription'),
    ('objects/outpost/bathroomurinal/bathroomurinal.object', '/slimepersonDescription'),
    ('objects/outpost/coffeemachine/coffeemachine.object', '/slimepersonDescription'),
    ('objects/outpost/floor/floor.object', '/slimepersonDescription'),
    ('objects/outpost/hangingbooster/hangingbooster.object', '/slimepersonDescription'),
    ('objects/outpost/infinityexpress/infinityexpress.object', '/slimepersonDescription'),
    ('objects/outpost/number0/number0.object', '/slimepersonDescription'),
    ('objects/outpost/number2/number2.object', '/slimepersonDescription'),
    ('objects/outpost/number4/number4.object', '/slimepersonDescription'),
    ('objects/outpost/outpostgenerator/outpostgenerator.object', '/slimepersonDescription'),
    ('objects/outpost/outpoststandingdesk/outpoststandingdesk.object', '/slimepersonDescription'),
    ('objects/outpost/penguinbay/penguinbay.object', '/interactData/paneLayoutOverride/windowtitle/subtitle'),
    ('objects/outpost/repairo/repairo.object', '/slimepersonDescription'),
    ('objects/outpost/shipyardcaptain/shipyardcaptain.object', '/interactData/paneLayoutOverride/windowtitle/title'),
    ('objects/outpost/shipyardwelding/shipyardwelding.object', '/interactData/paneLayoutOverride/windowtitle/subtitle'),
    ('objects/outpost/shipyardwelding/shipyardwelding.object', '/interactData/paneLayoutOverride/windowtitle/title'),
    ('objects/outpost/signstore/signdispenser.object', '/slimepersonDescription'),
    ('objects/outpost/signstore/signstore.object', '/slimepersonDescription'),
    ('objects/outpost/signstore/signstoreclosed.object', '/slimepersonDescription'),
    ('objects/outpost/ursaminer/ursaminer.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateamp/protectorateamp.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebeamaxe/protectoratebeamaxe.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebookcabinet/protectoratebookcabinet.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebooks/protectoratebooks.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebooks2/protectoratebooks2.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebrokendisplay1/protectoratebrokendisplay1.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebrokenportrait5/protectoratebrokenportrait5.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratebrokenvending/protectoratebrokenvending.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratecape/protectoratecape.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateclock/protectorateclock.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratedormbed/protectoratedormbed.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorategamesconsole/protectorategamesconsole.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorategardenbench/protectorategardenbench.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateguidelines/protectorateguidelines.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateguitar/protectorateguitar.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratehologlobe/protectoratehologlobe.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateincap1/protectorateincap1.object', '/description'),
    ('objects/protectorate/objects/protectorateincap1/protectorateincap1.object', '/feneroxDescription'),
    ('objects/protectorate/objects/protectorateincap1/protectorateincap1.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateincap1/protectorateincap1.object', '/thelusianDescription'),
    ('objects/protectorate/objects/protectorateincap2/protectorateincap2.object', '/description'),
    ('objects/protectorate/objects/protectorateincap2/protectorateincap2.object', '/feneroxDescription'),
    ('objects/protectorate/objects/protectorateincap2/protectorateincap2.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateincap2/protectorateincap2.object', '/thelusianDescription'),
    ('objects/protectorate/objects/protectorateincap3/protectorateincap3.object', '/description'),
    ('objects/protectorate/objects/protectorateincap3/protectorateincap3.object', '/feneroxDescription'),
    ('objects/protectorate/objects/protectorateincap3/protectorateincap3.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateincap3/protectorateincap3.object', '/thelusianDescription'),
    ('objects/protectorate/objects/protectorateincap4/protectorateincap4.object', '/description'),
    ('objects/protectorate/objects/protectorateincap4/protectorateincap4.object', '/feneroxDescription'),
    ('objects/protectorate/objects/protectorateincap4/protectorateincap4.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateincap4/protectorateincap4.object', '/thelusianDescription'),
    ('objects/protectorate/objects/protectorateincap5/protectorateincap5.object', '/description'),
    ('objects/protectorate/objects/protectorateincap5/protectorateincap5.object', '/feneroxDescription'),
    ('objects/protectorate/objects/protectorateincap5/protectorateincap5.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateincap5/protectorateincap5.object', '/thelusianDescription'),
    ('objects/protectorate/objects/protectorateincap6/protectorateincap6.object', '/description'),
    ('objects/protectorate/objects/protectorateincap6/protectorateincap6.object', '/feneroxDescription'),
    ('objects/protectorate/objects/protectorateincap6/protectorateincap6.object', '/thelusianDescription'),
    ('objects/protectorate/objects/protectorateinfobooth/protectorateinfobooth.object', '/chatOptions/0'),
    ('objects/protectorate/objects/protectorateinfobooth/protectorateinfobooth.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbychair/protectoratelobbychair.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbylockers/protectoratelobbylockers.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbylockers/protectoratelobbylockers2.object', '/description'),
    ('objects/protectorate/objects/protectoratelobbylockers2/protectoratelobbylockers2.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbyplant/protectoratelobbyplant.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbyracebanners/protectoratelobbyracebanners.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbytable/protectoratelobbytable.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbytv/protectoratelobbytv.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratelobbyvending/protectoratelobbyvending.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateportrait3/protectorateportrait3.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateposter1/protectorateposter1.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectorateship/protectorateship.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratestorage1/protectoratestorage1.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratestorage3/protectoratestorage3.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratestorage4/protectoratestorage4.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratestorage5/protectoratestorage5.object', '/slimepersonDescription'),
    ('objects/protectorate/objects/protectoratewaterdispenser/protectoratewaterdispenser.object', '/slimepersonDescription'),
}


def validate_manifest(manifest, catalog, review):
    rows = manifest['translations']
    keys = {(r['asset'], r['pointer']) for r in rows}
    if (manifest['translation_version'] != '0.111.0-beta' or len(rows) != 597
            or len(keys) != 597 or len({r['asset'] for r in rows}) != 214):
        raise ValueError('v0.111 scope/count drift')
    core = sorted([{k: r[k] for k in ('asset', 'pointer', 'en', 'tr')} for r in rows],
                  key=lambda r: (r['asset'], r['pointer']))
    core = prior_rows('v111_translations.json', core)
    # Verify the exact Floran revision, then recover the previously
    # reviewed packet and check its original digest without changing it.
    revision = read(TOOLS.parent / 'docs/reviews/v115-floran-111.json')
    if digest(core) == revision['rows_sha256'] == 'a4db974bd9f3ee85924d38793f624809c7236dbb6ff300e46f7e78bd02e16219':
        lookup = {(r['asset'], r['pointer']): r for r in core}
        for asset, pointer, before, after in revision['changes']:
            current = lookup[(asset, pointer)]
            if current['tr'] != after:
                raise ValueError('Unexpected Floran revision')
            current['tr'] = before
    if digest(core) != APPROVED_ROWS_SHA256:
        raise ValueError('v0.111 approved translation membership/content drift')
    if (review['status'] != 'APPROVED_LANGUAGE_AND_SOURCE_PREFLIGHT'
            or manifest['approved_packet_sha256'] != review['approved_packet_sha256']
            or review['approved_rows_sha256'] != APPROVED_ROWS_SHA256):
        raise ValueError('v0.111 language approval mismatch')
    version = tuple(map(int, catalog['translation_version'].split('-')[0].split('.')))
    if version < (0, 111, 0):
        raise ValueError('Catalog version behind v0.111')
    index = {(r['asset'], r['pointer']): r for r in catalog['translations']}
    for row in rows:
        key = (row['asset'], row['pointer'])
        expected_qa = (dict(layered_source=True, source_patch=row['asset'] + '.patch')
                       if key in LAYERED_FIELDS else None)
        if row.get('qa') != expected_qa:
            raise ValueError('v0.111 source provenance mismatch: ' + repr(key))
        current = index.get(key)
        if not current or any(current.get(k) != row.get(k) for k in ('en', 'tr', 'qa')):
            raise ValueError('v0.111 catalog mismatch: ' + repr(key))


def validate_source(rows, source):
    cache, assets = {}, {}
    for row in rows:
        if row.get('qa', {}).get('layered_source'):
            build.verify_layered_row(row, source, cache)
            continue
        asset = row['asset']
        if asset not in assets:
            assets[asset] = build.parse_jsonc((source / asset).read_bytes().decode('utf-8-sig'))
        actual = build.read_at(assets[asset], row['pointer'])
        if not isinstance(actual, str) or actual.replace('\r\n', '\n') != row['en']:
            raise ValueError('v0.111 pinned source mismatch: ' + asset + row['pointer'])
        touched, value = build.source_patch_value(asset, row['pointer'], source, cache)
        if touched and value != row['en']:
            raise ValueError('v0.111 unreviewed FU overlay: ' + asset + row['pointer'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    verify_source(args.source.resolve())
    manifest = read(TOOLS / 'v111_translations.json')
    pin = read(TOOLS / 'kaynaklar.json')
    if (manifest['source_commit'] != pin['commit']
            or manifest['source_repository'] != pin['repository']
            or manifest['source_declared_version'] != pin['declared_version']):
        raise ValueError('v0.111 manifest source pin drift')
    validate_manifest(manifest, read(TOOLS / 'ceviriler.json'),
                      read(TOOLS.parent / 'docs/reviews/outpost-protectorate-tech-20261128.json'))
    validate_source(manifest['translations'], args.source)
    print('v0.111 source gate PASS: 597 fields, 214 assets, 88 FU patch fields')


if __name__ == '__main__':
    main()
