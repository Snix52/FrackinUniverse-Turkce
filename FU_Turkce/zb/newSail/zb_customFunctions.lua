
function zb_sailInfo()
	resetGUI()
	local text = "Yeni SAIL ekranına hoş geldin! Yenilenen görünümle birlikte şu özellikler de eklendi:\n\n > Artık modların eklediği para birimlerini görebilirsin. Oyun bu birimlerin envanterde gösterilmesine izin vermiyor.\n\n > Ana görevler ve yan görevler ayrı sekmelerde. Tekrar oynanabilen görevler ayrıca işaretli.\n\n > Özel işlevler ekleyip bunları DİĞER menüsündeki bir düğmeyle çalıştırabilirsin. Ayrıntılar Ztarbound'un mod sayfasında.\n\n > Scripted SAIL ile tam uyumlu.\n\n Bazı mürettebat üyeleri veya görevler görünmüyorsa DİĞER menüsünden oyunun özgün SAIL ekranına dönebilirsin."
	textTyper.init(cfg.TextData, text)
end

function zb_skipStarterCrap()
	-- luacheck: ignore 511
	if false then--disabling this function until someone can make it not cause issues.
		local quests = {"gaterepair", "shiprepair", "human_mission1", "mechunlock", "outpostclue"}
		local str = "Quest IDs:"

		for _, quest in ipairs(quests) do
			if not player.hasCompletedQuest(quest) then
				player.startQuest(quest)
				str = str.."\n"..quest
			end
		end
	end
	resetGUI()
	textTyper.init(cfg.TextData, "[(instant)"..str.."]")
end
