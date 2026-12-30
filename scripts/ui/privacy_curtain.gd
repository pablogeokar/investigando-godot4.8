class_name PrivacyCurtain
extends ColorRect

const U = preload("res://scripts/ui/case_ui.gd")


func cover(player: PlayerState, reveal: Callable) -> void:
	color = Color("#0f1724")
	U.fill(self)
	var compact := U.is_compact(self)
	var body := U.modal(self, "", 600, Color.TRANSPARENT)
	var seal_plaque := U.brass_plaque(body, "◆   INFORMAÇÃO PRIVADA   ◆", 12 if compact else 15, 16 if compact else 24, 5 if compact else 6)
	seal_plaque.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var portrait := U.round_portrait(body, player.suspect_id, (64.0 if U.viewport_size(self).y < 450 else 98.0) if compact else 152.0, AssetRegistry.cards[player.suspect_id].accent_color)
	portrait.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	U.label(body, "Passe o dispositivo para", 16 if compact else 20, U.CREAM)
	var name_lbl := U.label(body, player.name, 25 if compact else 34, U.BRASS_LIGHT, true)
	name_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	U.divider(body, false, 160.0 if compact else 220.0, 14.0 if compact else 18.0)
	var warn := U.label(body, "Apenas essa pessoa deve ver a próxima tela.", 14 if compact else 16, Color("#ccbba0"))
	warn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var button := U.button(U.footer(body), "Sou %s — Revelar" % player.name, reveal, U.GOLD,
			CaseIcons.texture(CaseIcons.Kind.EYE, 32, U.INK), 22)
	button.clip_text = true
	button.custom_minimum_size.x = minf(420.0, U.safe_rect(self).size.x - 60.0)
	resized.connect(func() -> void: button.custom_minimum_size.x = minf(420.0, U.safe_rect(self).size.x - 60.0))
	button.disabled = true
	button.create_tween().tween_property(button, "disabled", false, 0.01).set_delay(0.28)
