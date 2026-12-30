class_name CardHandFan
extends Control

signal selected(id: StringName)
const U = preload("res://scripts/ui/case_ui.gd")


func deal(ids: Array[StringName], max_width := 960.0, compact := false) -> void:
	if ids.is_empty():
		return
	var count := ids.size()
	var card_w := 92.0 if compact else 126.0
	var pad_x := 10.0 if compact else 26.0
	var pad_top := 8.0 if compact else 14.0
	if compact and count > 0:
		# Redimensiona levemente as cartas se a mão for grande em telas estreitas.
		var ideal_w := clampf((max_width - pad_x * 2.0) * 0.42, 74.0, 108.0)
		card_w = ideal_w
	var card_h := card_w * (4.0 / 3.0)
	var span_limit := maxf(max_width - pad_x * 2.0 - card_w, 0.0)
	var span := minf(98.0 if not compact else card_w * 0.86, span_limit / maxf(float(count - 1), 1.0)) if count > 1 else 0.0
	if compact and count > 1:
		# Garante uma sobreposição mínima confortável para tocar na carta certa.
		span = maxf(span, minf(card_w * 0.48, span_limit / maxf(float(count - 1), 1.0)))
	var arch_max := 0.0
	var arch_k := 0.65 if compact else 1.35
	for i: int in range(count):
		var off := i - (count - 1) * 0.5
		arch_max = maxf(arch_max, arch_k * off * off)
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
		var base_rot := offset * (0.015 if compact else 0.026)
		button.rotation = base_rot
		var pos := Vector2(pad_x + span * i, pad_top + arch_k * offset * offset)
		button.position = Vector2((custom_minimum_size.x - card_w) * 0.5, custom_minimum_size.y + 12.0)
		button.pressed.connect(selected.emit.bind(id))
		var hover_tween := [null]
		var lift := 14.0 if compact else 26.0
		button.mouse_entered.connect(func() -> void:
			if hover_tween[0] and hover_tween[0].is_valid():
				hover_tween[0].kill()
			var t := button.create_tween().set_parallel().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			hover_tween[0] = t
			t.tween_property(button, "position", pos - Vector2(0, lift), 0.14)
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
