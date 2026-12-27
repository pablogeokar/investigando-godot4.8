class_name PrivacyCurtain
extends ColorRect

const U = preload("res://scripts/ui/case_ui.gd")


func cover(player: PlayerState, reveal: Callable) -> void:
	color = Color("#101926")
	U.fill(self)
	var body := U.modal(self, "", 590, Color.TRANSPARENT)
	U.label(body, "◆     INFORMAÇÃO PRIVADA     ◆", 16, U.GOLD, true)
	U.portrait(body, player.suspect_id, 153)
	U.label(body, "Passe o dispositivo para", 21)
	U.label(body, player.name, 34, U.GOLD, true)
	U.label(body, "Apenas essa pessoa deve ver a próxima tela.", 17)
	var button := U.button(body, "Sou %s — Revelar" % player.name, reveal, U.GOLD)
	button.disabled = true
	button.create_tween().tween_property(button, "disabled", false, 0.01).set_delay(0.28)
