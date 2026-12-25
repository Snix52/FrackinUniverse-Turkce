require "/items/buildscripts/buildunrandshield.lua"
require "/scripts/fu_tr_equipment.lua"

local buildVanillaShield = build
function build(directory, config, parameters, level, seed)
  local item, instance = buildVanillaShield(directory, config, parameters, level, seed)
  fuTrEquipmentLabels(item, instance)
  return item, instance
end
