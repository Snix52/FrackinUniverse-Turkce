-- Translate engine-generated display strings only. Do not change item stats.
local rarities = {
  common = "Yaygın", uncommon = "Sıra Dışı", rare = "Nadir",
  legendary = "Efsanevi", essential = "Temel"
}

local abilityNames = {
  ["Aether Aura"] = "Eter Halesi",
  ["Back Dash"] = "Geri Atılma",
  ["Chaos Arrow"] = "Kaos Oku",
  ["Cosmic Absorbtion"] = "Kozmik Emilim",
  ["Cosmic Aura"] = "Kozmik Hale",
  ["Dash Kesimi"] = "Atılma Kesiği",
  ["Dash Slash"] = "Atılma Kesiği",
  ["Electric Aura"] = "Elektrik Halesi",
  ["Electric Resist"] = "Elektrik Direnci",
  ["Fire Aura"] = "Ateş Halesi",
  ["Force Field"] = "Kuvvet Alanı",
  ["Force Fist"] = "Kuvvet Yumruğu",
  ["Frost Aura"] = "Ayaz Halesi",
  ["Frost Resist"] = "Ayaz Direnci",
  ["Gravity Well"] = "Kütleçekim Kuyusu",
  ["Heal Arrow"] = "Şifa Oku",
  ["Hellfire Dash"] = "Cehennem Atılışı",
  ["Ice Aura"] = "Buz Halesi",
  ["Ice Slash"] = "Buz Kesiği",
  ["Love Punch"] = "Aşk Yumruğu",
  ["None"] = "Yok",
  ["Nova Rush"] = "Nova Hücumu",
  ["Poison Aura"] = "Zehir Halesi",
  ["Power Punch"] = "Güç Yumruğu",
  ["Power Uppercut"] = "Güçlü Aparkat",
  ["Regenerate"] = "Yenilenme",
  ["Reverse Gravity"] = "Ters Yerçekimi",
  ["Shadow Aura"] = "Gölge Halesi",
  ["Silverweapon Aura"] = "Gümüş Silah Halesi",
  ["Slimey Defense"] = "Balçık Savunması",
  ["Sonic Slash"] = "Sonik Kesik",
  ["Stricken Heart"] = "Yaralı Kalp",
  ["Yayılma Dash"] = "Yayılarak Atılma",
  ["Zen Shot"] = "Zen Atışı",
}

local defaultOneHanded = {
  aegisaltpistol = true, aegisaltpistol3 = true, quietuspistol = true,
  quietussmg = true, xithricitesmg = true, zenith = true
}

function fuTrEquipmentLabels(config, parameters)
  local labels = config.tooltipFields
  if type(labels) ~= "table" then return end
  for _, key in ipairs({"primaryAbilityLabel", "altAbilityLabel", "comboFinisherLabel", "shieldPowerLabel"}) do
    local name = labels[key]
    if abilityNames[name] then labels[key] = abilityNames[name] end
  end
  local rarity = parameters.rarity or config.rarity
  if type(rarity) == "string" and not labels.rarityLabel then
    labels.rarityLabel = rarities[string.lower(rarity)]
  end
  local both = parameters.twoHanded
  if both == nil then both = config.twoHanded end
  if both == nil and defaultOneHanded[config.itemName] then both = false end
  if type(both) == "boolean" and not labels.handednessLabel then
    labels.handednessLabel = both and "Çift Elli" or "Tek Elli"
  end
end
