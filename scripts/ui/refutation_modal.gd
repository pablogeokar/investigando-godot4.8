class_name RefutationModal
extends Control

const U = preload("res://scripts/ui/case_ui.gd")


func choose(record: SuggestionRecord, cards: Array[StringName], submit: Callable) -> void:
	U.fill(self)
	var body := U.modal(self, "Contestar palpite", 740, Color("#0a111ed8"))
	var names: PackedStringArray = []
	for id: StringName in record.ids():
		names.append(AssetRegistry.cards[id].display_name)
	var plaque := U.panel(body, 10, U.PARCHMENT)
	U.label(plaque, "   •   ".join(names), 19, U.INK, true)
	U.label(body, "Escolha uma carta para mostrar em segredo.", 17, U.CREAM)
	var row := U.box(body, true, 16)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	for id: StringName in cards:
		var well := U.ornate_panel(row, 8, Color("#21160f"), 14.0, U.BRASS)
		var button := TextureButton.new()
		button.texture_normal = AssetRegistry.cards[id].texture
		button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
		button.custom_minimum_size = Vector2(182, 242)
		button.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		button.pressed.connect(submit.bind(id))
		well.add_child(button)


func reveal(record: SuggestionRecord, owner: String, close: Callable) -> void:
	U.fill(self)
	var body := U.modal(self, "Prova revelada", 530, Color("#0a111ed8"))
	var head := U.box(body, true, 10)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(head, U.sprite("icon_wax_seal"), Vector2(28, 28))
	U.label(head, owner + " mostrou esta carta em segredo.", 17, U.CREAM)
	var frame := SubViewportContainer.new()
	frame.custom_minimum_size = Vector2(320, 420)
	frame.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(frame)
	var view := SubViewport.new()
	view.own_world_3d = true
	view.transparent_bg = true
	view.size = Vector2i(320, 420)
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
