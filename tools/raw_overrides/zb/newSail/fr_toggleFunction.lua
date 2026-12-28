function FR_toggleEffects()
	local fr_enabled = status.statusProperty("fr_enabled")

	if fr_enabled then
		text = "^cyan;FR ırk etkileri kapatıldı.^reset;\n\nBeslenme dâhil, ırkından gelen ^yellow;hiçbir bonus veya ceza yok^reset;."
	else
		text = "^cyan;FR ırk etkileri yeniden açıldı.^reset;\n\nBiyolojik özelliklerin sana pek çok ^green;üstünlük^reset; sağlıyor ama beraberinde doğuştan gelen ^red;zayıflıklar^reset; da getiriyor."
	end
	status.setStatusProperty("fr_enabled", not fr_enabled)

	resetGUI()
	textTyper.init(cfg.TextData, text)
end