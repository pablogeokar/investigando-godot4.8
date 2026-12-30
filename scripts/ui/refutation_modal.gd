class_name RefutationModal
extends Control

const U = preload("res://scripts/ui/case_ui.gd")


func choose(record: SuggestionRecord, cards: Array[StringName], submit: Callable) -> void:
	U.fill(self)
	var compact := U.is_compact(self)
	var body := U.modal(self, "Contestar palpite", 740, Color("#0a111ed8"))
	var names: PackedStringArray = []
	for id: StringName in record.ids():
		names.append(AssetRegistry.cards[id].display_name)
	var plaque := U.panel(body, 8 if compact else 10, U.PARCHMENT)
	var summary := U.label(plaque, "   •   ".join(names), 15 if compact else 19, U.INK, true)
	summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var hint := U.label(body, "Escolha uma carta para mostrar em segredo.", 14 if compact else 17, U.CREAM)
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var row := U.flow(body, 8, 8)
	var choices: Array[TextureButton] = []
	for id: StringName in cards:
		var well := U.ornate_panel(row, 6 if compact else 8, Color("#21160f"), 12.0 if compact else 14.0, U.BRASS)
		var button := TextureButton.new()
		button.texture_normal = AssetRegistry.cards[id].texture
		button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
		choices.append(button)
		button.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		button.pressed.connect(submit.bind(id))
		well.add_child(button)
	var fit_cards := func() -> void:
		var count := maxi(1, choices.size())
		var width := (body.size.x - (count - 1) * 8) / count - (12 if compact else 16)
		var card_w := clampf(minf(width, (U.safe_rect(self).size.y - 198.0) * 0.75), 82.0, 182.0)
		for choice in choices:
			choice.custom_minimum_size = Vector2(card_w, card_w * 4.0 / 3.0)
	body.resized.connect(fit_cards)
	fit_cards.call()


func reveal(record: SuggestionRecord, owner: String, close: Callable) -> void:
	U.fill(self)
	var compact := U.is_compact(self)
	var body := U.modal(self, "Prova revelada", 530, Color("#0a111ed8"))
	var head := U.box(body, true, 8 if compact else 10)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(head, U.sprite("icon_wax_seal"), Vector2(24, 24) if compact else Vector2(28, 28))
	U.paragraph(head, owner + " mostrou esta carta em segredo.", 15 if compact else 17)
	var frame := SubViewportContainer.new()
	frame.stretch = true
	frame.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(frame)
	var view := SubViewport.new()
	view.own_world_3d = true
	view.transparent_bg = true
	frame.add_child(view)
	var fit_card := func() -> void:
		var area := U.safe_rect(self)
		var height := clampf(minf(area.size.y - (198.0 if compact else 254.0), (area.size.x - 80.0) * 1.32), 138.0, 420.0)
		frame.custom_minimum_size = Vector2(height * 0.76, height)
	resized.connect(fit_card)
	fit_card.call()
	var camera := Camera3D.new()
	camera.position.z = 4.5
	camera.fov = 51
	view.add_child(camera)
	var sprite := Sprite3D.new()
	sprite.texture = AssetRegistry.cards[record.shown_card_id].texture
	sprite.pixel_size = 4.0 / sprite.texture.get_height()
	sprite.rotation.y = PI / 2
	view.add_child(sprite)
	sprite.create_tween().set_trans(Tween.TRANS_SINE).tween_property(sprite, "rotation:y", 0.0, 0.46)
	AudioManager.play("flip", 0.45)
	U.button(U.footer(body), "Registrar e fechar", close, U.GOLD,
			CaseIcons.texture(CaseIcons.Kind.CHECK, 32, U.INK), 20)
