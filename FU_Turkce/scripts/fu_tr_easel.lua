-- EASEL çizim katmanı. Kalıcı tabela ve şablon verileri aynen korunur.
local render = drawSignCanvas
if type(render) ~= "function" then return end

local hints = {
  ["Cycle through possible frame colors"] = "Çerçeve renkleri arasında geçiş yap",
  ["Select next backing type"] = "Sonraki zemin türünü seç",
  ["Select previous backing type"] = "Önceki zemin türünü seç",
  ["Move to next animation frame"] = "Sonraki animasyon karesine geç",
  ["Move to previous animation frame"] = "Önceki animasyon karesine geç",
  ["Shift current animation frame right one pixel (bleed is lost)"] = "Kareyi sağa bir piksel kaydır (taşan kısım silinir)",
  ["Shift current animation frame left one pixel (bleed is lost)"] = "Kareyi sola bir piksel kaydır (taşan kısım silinir)",
  ["Shift current animation frame down one pixel (bleed is lost)"] = "Kareyi aşağı bir piksel kaydır (taşan kısım silinir)",
  ["Shift current animation frame up one pixel (bleed is lost)"] = "Kareyi yukarı bir piksel kaydır (taşan kısım silinir)",
  ["Clear current animation frame"] = "Geçerli animasyon karesini temizle",
  ["Toggle if this sign will be wired. Frame #1 will be used as an 'off' frame."] = "Kablo bağlantısını aç veya kapat. Kapalıyken #1 numaralı kare görünür.",
  ["Clear and remove all animation frames"] = "Tüm animasyon karelerini temizle ve kaldır",
  ["Add a new animation frame (copies current to end)"] = "Geçerli karenin kopyasını sona ekle",
  ["Remove current animation frame"] = "Geçerli animasyon karesini kaldır",
  ["Print a copy of this sign to the sign dispenser"] = "Tabelanın bir kopyasını çıktı yuvasına bas",
  ["Update the current inventory icon"] = "Envanter simgesini güncelle",
  ["Select a new paint color"] = "Yeni bir boya rengi seç",
  ["Close color selector window"] = "Renk seçme penceresini kapat",
  ["Select \"Color Selector\" mode. Turns off after use"] = "“Renk seçici” modunu aç. Kullandıktan sonra kapanır.",
  ["Toggle \"Fill\" mode"] = "“Doldur” modunu aç veya kapat",
  ["Bring up the color selection window"] = "Renk seçme penceresini aç",
  ["Enter new sign name"] = "Yeni tabela adını gir",
  ["Manually enter new paint color alpha"] = "Boyanın alfa değerini elle gir",
  ["Adjust paint color alpha"] = "Boyanın alfa değerini ayarla",
  ["Set the color of light this sign will give off"] = "Tabelanın yayacağı ışığın rengini ayarla",
  ["Undo previous actions (Cycle Selected Frame)"] = "Geri al (Seçili çerçeveyi değiştir)",
  ["Undo previous actions (Cycle Selected Backing)"] = "Geri al (Seçili zemini değiştir)",
  ["Undo previous actions (Reverse Changes to Frame)"] = "Geri al (Karedeki değişiklikleri geri al)",
  ["Undo previous actions (Reverse Dump)"] = "Geri al (Toplu silmeyi geri al)",
  ["Undo previous actions (Remove New Frame)"] = "Geri al (Yeni kareyi kaldır)",
  ["Undo previous actions (Restore Deleted Frame)"] = "Geri al (Silinen kareyi geri getir)",
  ["Undo previous actions (Reverse Icon Change)"] = "Geri al (Simge değişikliğini geri al)",
  ["Undo previous actions (Undo Stroke)"] = "Geri al (Fırça darbesini geri al)",
  ["Undo previous actions (Restore Color)"] = "Geri al (Önceki rengi geri getir)",
  ["Undo previous actions (Reverse Template Load)"] = "Geri al (Şablon yüklemeyi geri al)",
  ["Undo previous actions (MISSING)"] = "Geri al (EKSİK)",
  ["Scan the sign in the input slot of the sign dispenser"] = "Giriş yuvasındaki tabelayı tara",
  ["[Left Click] to take color"] = "[Sol tık] Renk al",
  ["[Left Click] to fill"] = "[Sol tık] Doldur",
  ["[Left Click] to draw, [Right Click] to erase"] = "[Sol tık] Çiz, [Sağ tık] Sil",
  ["*MISSING TOOLTIP*"] = "*İPUCU YOK*",
}

local function hint(text)
  if hints[text] then return hints[text] end
  if type(text) ~= "string" or text:sub(1, 6) ~= 'Save "' then return text end
  -- Tabela adı tırnak, desen karakteri veya "Sign" içerebilir.
  local name = storage and storage.signName
  local slot = text:match(" to Slot (%d)$")
  if slot and type(name) == "string" and text == 'Save "' .. name .. '" to Slot ' .. slot then
    return "Kaydet “" .. name .. "” / Yuva " .. slot
  end
  return text
end

local function warning(first, second)
  if first == "ERROR! INVALID ARGUMENT" and second == "OBEY GIVEN CRITERIA" then
    return "GEÇERSİZ DEĞER!", "KOŞULLARA UYUN"
  end
  if first == "   ERROR! NANO-PAPER JAM" and second == "     PLEASE CLEAR OUTPUT" then
    return "   NANO KÂĞIT SIKIŞTI!", "     ÇIKIŞI BOŞALTIN"
  end
  return first, second
end

function drawSignCanvas(...)
  local original = self.toolTip
  local translated = hint(original)
  self.toolTip = translated
  local alert = self.thrownError
  local first, second
  if type(alert) == "table" then
    first, second = alert[2], alert[3]
    alert[2], alert[3] = warning(first, second)
  end
  render(...)
  -- Süreyi ve uyarının kapanmasını oyunun kendi çizim kodu yönetir.
  if self.toolTip == translated then self.toolTip = original end
  if type(alert) == "table" and self.thrownError == alert then
    alert[2], alert[3] = first, second
  end
end
