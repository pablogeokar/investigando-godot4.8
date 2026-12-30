class_name CardHandFan
extends Control

signal selected(id: StringName)
const U = preload("res://scripts/ui/case_ui.gd")


func deal(ids: Array[StringName]) -> void:
	if ids.is_empty():
		return
	var card_w := 126.0
	var card_h := 168.0
	var count := ids.size()
	var span := minf(98.0, 740.0 / maxf(float(count - 1), 1.0)) if count > 1 else 0.0
	var pad_x := 26.0
	var pad_top := 14.0
	var arch_max := 0.0
	for i: int in range(count):
		var off := i - (count - 1) * 0.5
		arch_max = maxf(arch_max, 1.35 * off * off)
	custom_minimum_size = Vector2(pad_x * 2.0 + card_w + span * maxf(float(count - 1), 0.0), pad_top + card_h + arch_max + 8.0)
	size = custom_minimum_size
	for i: int in range(count):
		var id := ids[i]
		var button := TextureButton.new()
		button.texture_normal = AssetRegistry.cards[id].texture
		button.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
		button.size = Vector2(card_w, card_h)
		button.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		button.focus_mode = FOCUS_NONE
		button.tooltip_text = AssetRegistry.cards[id].display_name
		var offset := i - (count - 1) * 0.5
		button.pivot_offset = Vector2(card_w * 0.5, card_h)
		var base_rot := offset * 0.026
		button.rotation = base_rot
		var pos := Vector2(pad_x + span * i, pad_top + 1.35 * offset * offset)
		button.position = Vector2((custom_minimum_size.x - card_w) * 0.5, custom_minimum_size.y + 12.0)
		button.pressed.connect(selected.emit.bind(id))
		var hover_tween := [null]
		button.mouse_entered.connect(func() -> void:
			if hover_tween[0] and hover_tween[0].is_valid():
				hover_tween[0].kill()
			var t := button.create_tween().set_parallel().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			hover_tween[0] = t
			t.tween_property(button, "position", pos - Vector2(0, 26), 0.14)
			t.tween_property(button, "rotation", 0.0, 0.14)
			t.tween_property(button, "scale", Vector2(1.06, 1.06), 0.14)
			button.z_index = 2)
		button.mouse_exited.connect(func() -> void:
			if hover_tween[0] and hover_tween[0].is_valid():
				hover_tween[0].kill()
			var t := button.create_tween().set_parallel().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			hover_tween[0] = t
			t.tween_property(button, "position", pos, 0.14)
			t.tween_property(button, "rotation", base_rot, 0.14)
			t.tween_property(button, "scale", Vector2.ONE, 0.14)
			button.z_index = 0)
		add_child(button)
		button.create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT).tween_property(
				button, "position", pos, 0.28).set_delay(i * 0.032)
	AudioManager.play("paper")
