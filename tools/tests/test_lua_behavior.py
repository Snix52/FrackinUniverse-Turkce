"""Run actual shipped Lua with minimal host stubs; this is NOT in-game LQA."""
import ctypes
import ctypes.util
import os
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_assets import load_custom_assets

TOOLS=Path(__file__).resolve().parents[1]
MOD=Path(os.environ.get('FU_TEST_MOD_DIR', str(TOOLS/'raw_overrides')))
FIXTURES=Path(__file__).parent/'lua'


class LuaBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        library=ctypes.util.find_library('lua5.4')
        if not library:
            try:
                from lupa.lua54 import LuaRuntime, LuaError
            except ImportError as exc:
                raise RuntimeError('Lua QA requires liblua5.4 or pip install lupa==2.8.') from exc
            cls.runtime_class, cls.lua_error = LuaRuntime, LuaError
            return
        cls.lua=ctypes.CDLL(library)
        lua=cls.lua
        lua.luaL_newstate.restype=ctypes.c_void_p
        lua.luaL_openlibs.argtypes=[ctypes.c_void_p]
        lua.luaL_loadbufferx.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_char_p]
        lua.luaL_loadbufferx.restype=ctypes.c_int
        lua.lua_pcallk.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ssize_t,ctypes.c_void_p]
        lua.lua_pcallk.restype=ctypes.c_int
        lua.lua_tolstring.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.POINTER(ctypes.c_size_t)]
        lua.lua_tolstring.restype=ctypes.c_void_p
        lua.lua_getglobal.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
        lua.lua_getglobal.restype=ctypes.c_int
        lua.lua_close.argtypes=[ctypes.c_void_p]

    def string_at(self,state,index):
        size=ctypes.c_size_t()
        ptr=self.lua.lua_tolstring(state,index,ctypes.byref(size))
        return ctypes.string_at(ptr,size.value).decode('utf-8','replace') if ptr else ''

    def execute(self,program,run=True):
        if hasattr(self, 'runtime_class'):
            runtime = self.runtime_class()
            try:
                if run:
                    runtime.execute(program, name='@fu_lua_qa')
                    return runtime.globals().AUDIT_OUTPUT or ''
                runtime.compile(program, name='@fu_lua_qa')
                return ''
            except self.lua_error as exc:
                self.fail(str(exc))
        lua=self.lua;state=lua.luaL_newstate()
        self.assertTrue(state, 'Lua state allocation failed')
        try:
            lua.luaL_openlibs(state)
            code=program.encode('utf-8')
            status=lua.luaL_loadbufferx(state,code,len(code),b'@fu_lua_qa',None)
            if not status and run:status=lua.lua_pcallk(state,0,0,0,0,None)
            self.assertEqual(status,0,self.string_at(state,-1))
            if run:
                lua.lua_getglobal(state,b'AUDIT_OUTPUT')
                return self.string_at(state,-1)
            return ''
        finally:lua.lua_close(state)

    def scenarios(self,asset,fixture,expected):
        program='require = function(...) end\n'+(MOD/asset).read_text(encoding='utf-8')+'\n'+(FIXTURES/fixture).read_text(encoding='utf-8')
        rows=self.execute(program).splitlines()
        self.assertEqual(len(rows),expected)
        for line in rows:
            name,status,detail=line.split('\t',2)
            with self.subTest(name=name):self.assertEqual(status,'PASS',detail)

    def test_typewriter_14_scenarios(self):
        self.scenarios('zb/zb_textTyper.lua','typewriter.lua',14)

    def test_mech_fuel_8_scenarios(self):
        self.scenarios('interface/mechfuel/mechfuel.lua','mechfuel.lua',8)

    def test_ebrar_ship_12_scenarios(self):
        asset = 'scripts/fu_tr_ebrar_ship.lua'
        source = MOD / asset
        if not source.is_file():
            source = TOOLS / 'custom_assets' / asset
        fixture = (FIXTURES / 'ebrar_ship.lua').read_text(encoding='utf-8')
        before, after = fixture.split('-- SCRIPT UNDER TEST', 1)
        rows = self.execute(before + source.read_text(encoding='utf-8') + after).splitlines()
        self.assertEqual(len(rows), 12)
        for line in rows:
            name, status, detail = line.split('\t', 2)
            with self.subTest(name=name):
                self.assertEqual(status, 'PASS', detail)

    def test_generated_equipment_labels_only_affect_display(self):
        helper = TOOLS / 'custom_assets/scripts/fu_tr_equipment.lua'
        self.execute(helper.read_text(encoding='utf8') + """
            local labels = {speedLabel = 2.3}
            local item = {rarity = "Common", twoHanded = true, tooltipFields = labels}
            fuTrEquipmentLabels(item, {})
            assert(labels.rarityLabel == "Yaygın" and labels.handednessLabel == "Çift Elli")
            assert(labels.speedLabel == 2.3 and item.twoHanded and item.rarity == "Common")
            item.tooltipFields = {}
            fuTrEquipmentLabels(item, {twoHanded=false, rarity="rare"})
            assert(item.tooltipFields.handednessLabel == "Tek Elli")
            assert(item.tooltipFields.rarityLabel == "Nadir")
            item.tooltipFields = {rarityLabel="existing", handednessLabel="custom"}
            fuTrEquipmentLabels(item, {})
            assert(item.tooltipFields.rarityLabel == "existing")
            assert(item.tooltipFields.handednessLabel == "custom")
        """)

    def test_equipment_builder_delegates(self):
        scripts = TOOLS / 'custom_assets/scripts'
        self.execute((scripts / 'fu_tr_equipment.lua').read_text(encoding='utf8') + """
            function require() end
            function build(dir, item, params, level, seed)
              assert(level == 8 and seed == 42 and dir == "shields")
              item.tooltipFields = {healthLabel=50, cooldownLabel=0.9}
              return item, params
            end
        """ + (scripts / 'fu_tr_shield.lua').read_text(encoding='utf8') + """
            local x, y = {rarity="Uncommon"}, {}
            local a, b = build("shields", x, y, 8, 42)
            assert(a == x and b == y and a.tooltipFields.rarityLabel == "Sıra Dışı")
            assert(a.tooltipFields.healthLabel == 50 and a.tooltipFields.cooldownLabel == 0.9)
            local labels = {altAbilityLabel="Frost Aura", primaryAbilityLabel="other"}
            local item = {itemName="quietuspistol", tooltipFields=labels}
            fuTrEquipmentLabels(item, {})
            assert(labels.handednessLabel == "Tek Elli" and item.twoHanded == nil)
            assert(labels.altAbilityLabel == "Ayaz Halesi" and labels.primaryAbilityLabel == "other")
        """)

    def test_sapling_names_preserve_the_generated_tree(self):
        helper = TOOLS / 'custom_assets/scripts/fu_tr_sapling.lua'
        self.execute("""
            function require(path) assert(path == '/items/buildscripts/buildsapling.lua') end
            function build(dir, cfg, p, level, seed)
                cfg.inventoryIcon = "tree-icon"
                p.seed = seed
                return cfg, p
            end
        """ + helper.read_text(encoding='utf8') + """
            for fruit, tr in pairs({Apple="Elma", Peach="Şeftali", Pear="Armut"}) do
                local name = string.lower(fruit)
                local p = {stemName=name.."wood", foliageName=name, foliageHueShift=-15, stemHueShift=10}
                p.shortdescription = fruit.." Sapling"
                p.description = "^green;Foliage^reset;: "..name.." (Hue:15)\\n^orange;Stem^reset;: "..name.."wood (Hue:10)"
                local cfg, o = build("/", {}, p, 1, 208)
                assert(cfg.inventoryIcon == "tree-icon" and o.seed == 208)
                assert(o.foliageName == name and o.stemName == name.."wood")
                assert(o.shortdescription == tr.." Fidanı" and o.foliageHueShift == -15)
                assert(o.description:find("Ton: 15",1,true) and o.description:find("Ton: 10",1,true))
                o.shortdescription = "Mod"
                local _, other = build("/", {}, o, 1, 208)
                assert(other.shortdescription == "Mod")
            end
        """)

    def test_particle_codepoints_and_reverse_text(self):
        self.execute("""require=function()end
            local text="açığİş\\nüöÇ"
            local parts={}
            world={sendEntityMessage=function(_,_,p)
                assert(utf8.len(p.text)==1)
                parts[#parts+1]=p.text
            end}
            entity={id=function() return 1 end}
        """ + (MOD/'stats/typer_particle.lua').read_text(encoding='utf8') + """
            local t=typerParticle
            t.spawnCooldown=1000
            t.controllerChain={}
            t.cfg={particle={},writeInterval=0,spacing={1,2}}
            t.instances={{position={0,0},origin={0,0},lastTime=0,text=text,index=1}}
            for i=1,utf8.len(text) do t.update(0.1) end
            assert(#t.instances==0 and table.concat(parts)=="açığİşüöÇ")
        """)
        self.execute("""require=function() end
            effectUtil={say=function(s) output=s end}
        """ + (MOD/'stats/effects/fu_weaponeffects/Skittles/timefreezeSkittles.lua').read_text(encoding='utf8') + """
            isGreg=true
            skittleSay("İğne!")
            assert(output=="!enğİ")
            isGreg=false
            skittleSay("İğne!")
            assert(output=="İğne!")
        """)

    def test_crew_deed_displays_names_without_changing_tags(self):
        self.execute("""require=function() end
            self={grumbleText={tagCriteria="<tagAmount> <tagName>"}}
            storage={grumbles={{"tagCriteria","bed",1},{"tagCriteria","light",2},
                               {"tagCriteria","door",3},{"tagCriteria","addonTag",4}}}
        """ + (MOD/'objects/ship/fu_crewdeed/fu_crewdeed.lua').read_text(encoding='utf8') + """
            local text=displayGrumbles()
            for _,label in ipairs({"1 yatak","2 ışık kaynağı","3 kapı","4 addonTag"}) do
                assert(text:find(label,1,true),text)
            end
            assert(storage.grumbles[1][2]=="bed")
        """)

    def test_localized_machine_range_keeps_actual_counts(self):
        for asset, label in [('scripts/fuwell.lua', 'Menzildeki kuyular:'),
                             ('scripts/fupesttrap.lua', 'Menzildeki benzer tuzaklar:')]:
            with self.subTest(asset=asset):
                self.execute("""require=function()end
                    self={range=20}
                    storage={wellPos={}}
                    object={setConfigParameter=function(k,v) self[k]=v end}
                """ + (MOD/asset).read_text(encoding='utf8') + """
                    wellRange=20
                    wellsDrawing=4
                    setDesc()
                    assert(self.description:find("Menzil:^gray; 20",1,true))
                    assert(self.description:find('""" + label + """^gray; 3',1,true))
                """)

    def test_mech_fuel_identifiers_and_localized_names(self):
        self.execute("""require=function()end
            widget={setText=function(k,v) if k=="lblFuelType" then text=v end end}
        """ + (MOD/'interface/mechfuel/mechfuel.lua').read_text(encoding='utf8') + """
            self={fuelTypes={Oil={textColor="gray"},Mod={textColor="red"},
                            Bio={textColor="cyan",displayName="Özel"}},currentFuelType="Oil"}
            setFuelTypeText("Oil")
            assert(text=="YAKIT: ^gray;Yağ" and self.currentFuelType=="Oil")
            setFuelTypeText("Mod")
            assert(text=="YAKIT: ^red;Mod")
            setFuelTypeText("Bio")
            assert(text=="YAKIT: ^cyan;Özel")
        """)


    def test_every_raw_override_is_valid_lua(self):
        files=sorted(MOD.rglob('*.lua'))
        expected={s['asset'] for name in ('raw_text_translations.json','raw_runtime_overrides.json')
                  for s in json.loads((TOOLS/name).read_text(encoding='utf-8'))['assets'] if s['asset'].endswith('.lua')}
        if MOD.resolve() != (TOOLS/'raw_overrides').resolve():
            expected.update(name for name in load_custom_assets(TOOLS) if name.endswith('.lua'))
        self.assertEqual({p.relative_to(MOD).as_posix() for p in files},expected)
        for file in files:
            with self.subTest(file=str(file)):self.execute(file.read_text(encoding='utf-8'),run=False)

if __name__=='__main__':unittest.main()
