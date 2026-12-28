require "/bees/beeBuilder.lua"
require "/scripts/fu_tr_equipment.lua"

-- FU recreates tooltipFields as it generates each bee's traits.
local buildBee = build
function build(directory, config, parameters, level, seed)
  local item, instance = buildBee(directory, config, parameters, level, seed)
  fuTrEquipmentLabels(item, instance)
  return item, instance
end
