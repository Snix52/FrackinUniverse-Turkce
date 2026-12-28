
function init()
	widget.setText("textScrollBox.text", "Güncelleme bilgileri yüklenemedi. Lütfen hatayı günlük dosyasıyla birlikte şu modun ekibine bildir:\n"..tostring(status.statusProperty("zb_updatewindow_error", "ztarbound")))
end
