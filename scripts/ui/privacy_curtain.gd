class_name PrivacyCurtain
extends ColorRect

const U = preload("res://scripts/ui/case_ui.gd")


func cover(player: PlayerState, reveal: Callable) -> void:
	color = Color("#0f1724")
	U.fill(self)
	var body := U.modal(self, "", 600, Color.TRANSPARENT)
	var seal_plaque := U.brass_plaque(body, "◆   INFORMAÇÃO PRIVADA   ◆", 15, 24, 6)
	seal_plaque.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var portrait := U.round_portrait(body, player.suspect_id, 152.0, AssetRegistry.cards[player.suspect_id].accent_color)
	portrait.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	U.label(body, "Passe o dispositivo para", 20, U.CREAM)
	U.label(body, player.name, 34, U.BRASS_LIGHT, true)
	U.divider(body, false, 220.0, 18.0)
	U.label(body, "Apenas essa pessoa deve ver a próxima tela.", 16, Color("#ccbba0"))
	var button := U.button(body, "Sou %s — Revelar" % player.name, reveal, U.GOLD,
			CaseIcons.texture(CaseIcons.Kind.EYE, 32, U.INK), 22)
	button.disabled = true
	button.create_tween().tween_property(button, "disabled", false, 0.01).set_delay(0.28)
