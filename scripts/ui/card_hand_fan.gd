class_name CardHandFan
extends Control

signal selected(id: StringName)
const U = preload("res://scripts/ui/case_ui.gd")


func deal(ids: Array[StringName]) -> void:
	var span := 78.0
	custom_minimum_size = Vector2(112 + span * (ids.size() - 1), 157)
	for i: int in range(ids.size()):
		var id := ids[i]
		var button := TextureButton.new()
		button.texture_normal = AssetRegistry.cards[id].texture
		button.ignore_texture_size = true
		button.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
		button.size = Vector2(112, 149)
		button.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		button.focus_mode = FOCUS_NONE
		button.tooltip_text = AssetRegistry.cards[id].display_name
		var offset := i - (ids.size() - 1) * 0.5
		button.pivot_offset = Vector2(56, 149)
		button.rotation = offset * 0.054
		var pos := Vector2(span * i, 2.1 * offset * offset)
		button.position = Vector2(size.x / 2, 174)
		button.pressed.connect(selected.emit.bind(id))
		button.mouse_entered.connect(func() -> void:
			button.position = pos - Vector2(0, 28)
			button.z_index = 1)
		button.mouse_exited.connect(func() -> void:
			button.position = pos
			button.z_index = 0)
		add_child(button)
		button.create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT).tween_property(
				button, "position", pos, 0.28).set_delay(i * 0.034)
	AudioManager.play("paper")
