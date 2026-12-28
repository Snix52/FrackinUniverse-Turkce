
texts = {
	"Ah, evet bebeğim, bir kez daha!",
	"Hımm, evet, tam orası!",
	"Bir daha, BİR DAHA!",
	"Beni de valizlerinden biri gibi tara.",
	"Her yerimi tara bebeğim.",
	"Ah, evet, çok ateşli!",
	"Gördüklerin hoşuna gitti mi? ;)",
	"Kıyafetlerinin altını da tarayabilir miyim? ;)",
	"Taramakla kalma, AL BENİ! HEMEN AL!"
}

function init()
	message.setHandler('scanInteraction', scanInteraction)

	if storage.state == nil then
		output(config.getParameter("defaultSwitchState", false))
	else
		output(storage.state)
	end

	if storage.triggered == nil then
		storage.triggered = false
	end
end

function onInteraction()
	object.setInteractive(false)
	output(not storage.state)
end

function scanInteraction()
	object.say(texts[math.random(1, #texts)])
	object.setInteractive(true)

      if not self.scanned then
	      local pool = config.getParameter("treasure.pool")
	      local level = config.getParameter("treasure.level")
	      local seed = config.getParameter("treasure.seed")
	      world.spawnTreasure(object.position(), pool, level, seed)
	      self.scanned = 1
      end

end

function output(state)
	storage.state = state
	if state then
		object.setAllOutputNodes(true)
	else
		object.setAllOutputNodes(false)
	end
end
