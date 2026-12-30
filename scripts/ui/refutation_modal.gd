class_name RefutationModal
extends Control

const U = preload("res://scripts/ui/case_ui.gd")


func choose(record: SuggestionRecord, cards: Array[StringName], submit: Callable) -> void:
	U.fill(self)
	var vp := U.viewport_size(self)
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
	var row: Container = U.flow(body, 10, 10) if compact else U.box(body, true, 16)
	if row is BoxContainer:
		(row as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	var card_w := clampf((vp.x - 108.0) / maxf(float(cards.size()), 1.0), 104.0, 162.0) if compact else 182.0
	if compact and cards.size() >= 3 and vp.x < 560.0:
		card_w = clampf((vp.x - 96.0) * 0.44, 108.0, 148.0)
	var card_h := card_w * (4.0 / 3.0)
	for id: StringName in cards:
		var well := U.ornate_panel(row, 6 if compact else 8, Color("#21160f"), 12.0 if compact else 14.0, U.BRASS)
		var button := TextureButton.new()
		button.texture_normal = AssetRegistry.cards[id].texture
		button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
		button.custom_minimum_size = Vector2(card_w, card_h)
		button.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		button.pressed.connect(submit.bind(id))
		well.add_child(button)


func reveal(record: SuggestionRecord, owner: String, close: Callable) -> void:
	U.fill(self)
	var vp := U.viewport_size(self)
	var compact := U.is_compact(self)
	var body := U.modal(self, "Prova revelada", 530, Color("#0a111ed8"))
	var head := U.box(body, true, 8 if compact else 10)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(head, U.sprite("icon_wax_seal"), Vector2(24, 24) if compact else Vector2(28, 28))
	var head_lbl := U.label(head, owner + " mostrou esta carta em segredo.", 14 if compact else 17, U.CREAM)
	head_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var max_h := clampf(vp.y - 230.0, 180.0, 420.0) if compact else 420.0
	var max_w := minf(320.0, vp.x - 84.0) if compact else 320.0
	var view_h := minf(max_h, max_w * (420.0 / 320.0))
	var view_w := view_h * (320.0 / 420.0)
	var frame := SubViewportContainer.new()
	frame.stretch = true
	frame.custom_minimum_size = Vector2(view_w, view_h)
	frame.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(frame)
	var view := SubViewport.new()
	view.own_world_3d = true
	view.transparent_bg = true
	view.size = Vector2i(int(view_w), int(view_h))
	frame.add_child(view)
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
	U.button(body, "Registrar e fechar", close, U.GOLD,
			CaseIcons.texture(CaseIcons.Kind.CHECK, 32, U.INK), 20)
