
local statusLabels = {
  ["^yellow;Waiting for subject..."] = "^yellow;Numune bekleniyor...",
  ["^green;Queen identified"] = "^green;Ana Arı tanımlandı",
  ["^green;Larva identified"] = "^green;Larva tanımlandı",
  ["^green;Drone identified"] = "^green;Erkek Arı tanımlandı",
  ["^green;Fossil identified"] = "^green;Fosil tanımlandı",
  ["^green;Artifact identified"] = "^green;Kalıntı tanımlandı",
  ["^red;Invalid sample detected"] = "^red;Geçersiz numune"
}
local function showStatus(value)
  return statusLabels[value]
end

function init()
	world.sendEntityMessage(pane.containerEntityId(), "paneOpened")
	statusPromise = world.sendEntityMessage(pane.containerEntityId(), "getStatus")
end

function update()
	if statusPromise ~= nil and statusPromise:finished() then
		if statusPromise:succeeded() then
			local label = showStatus(statusPromise:result())
			if label then
				widget.setText("status", label)
			else
				widget.setText("status", statusPromise:result() or "<^red;METİN EKSİK^reset;>")
			end
			statusPromise = world.sendEntityMessage(pane.containerEntityId(), "getStatus")
		else
			print(statusPromise:error())
			widget.setText("status", "^red;HATA")
		end
	end
end

function uninit()
	world.sendEntityMessage(pane.containerEntityId(), "paneClosed")
end