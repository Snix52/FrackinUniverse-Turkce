-- Translate engine-generated display strings only. Do not change item stats.
local rarities = {
  common = "Yaygın", uncommon = "Sıra Dışı", rare = "Nadir",
  legendary = "Efsanevi", essential = "Temel"
}

function fuTrEquipmentLabels(config, parameters)
  local labels = config.tooltipFields
  if type(labels) ~= "table" then return end
  local rarity = parameters.rarity or config.rarity
  if type(rarity) == "string" and not labels.rarityLabel then
    labels.rarityLabel = rarities[string.lower(rarity)]
  end
  local both = parameters.twoHanded
  if both == nil then both = config.twoHanded end
  if type(both) == "boolean" and not labels.handednessLabel then
    labels.handednessLabel = both and "Çift Elli" or "Tek Elli"
  end
end
