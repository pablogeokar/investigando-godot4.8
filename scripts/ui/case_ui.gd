class_name CaseUI
extends RefCounted

const THEME = preload("res://data/themes/investigando_theme.tres")
const GOLD := Color("#f0c96d")
const CREAM := Color("#efe5ce")
const INK := Color("#241710")
const BLUE := Color("#162030")
const RED := Color("#8f232c")
const JADE := Color("#2d8a68")
const TEAL := Color("#2eb8a6")
const PAPER := Color("#e3d4b3")
static var _serif: SystemFont


static func clear(parent: Node) -> void:
	for child: Node in parent.get_children():
		parent.remove_child(child)
		child.queue_free()


static func fill(node: Control) -> void:
	node.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


static func anchor(node: Control, preset: Control.LayoutPreset, offset := Vector2.ZERO) -> void:
	node.set_anchors_and_offsets_preset(preset)
	node.position += offset
	if preset in [Control.PRESET_TOP_RIGHT, Control.PRESET_BOTTOM_RIGHT, Control.PRESET_CENTER_RIGHT]:
		node.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	elif preset in [Control.PRESET_CENTER, Control.PRESET_CENTER_TOP, Control.PRESET_CENTER_BOTTOM]:
		node.grow_horizontal = Control.GROW_DIRECTION_BOTH
	if preset in [Control.PRESET_BOTTOM_LEFT, Control.PRESET_BOTTOM_RIGHT, Control.PRESET_CENTER_BOTTOM]:
		node.grow_vertical = Control.GROW_DIRECTION_BEGIN
	elif preset in [Control.PRESET_CENTER, Control.PRESET_CENTER_LEFT, Control.PRESET_CENTER_RIGHT]:
		node.grow_vertical = Control.GROW_DIRECTION_BOTH


static func shade(parent: Node, color := Color("#080b13bc")) -> ColorRect:
	var rect := ColorRect.new()
	rect.color = color
	parent.add_child(rect)
	fill(rect)
	return rect


static func box(parent: Node, horizontal := false, gap := 12) -> BoxContainer:
	var node: BoxContainer = HBoxContainer.new() if horizontal else VBoxContainer.new()
	node.add_theme_constant_override("separation", gap)
	parent.add_child(node)
	return node


static func panel(parent: Node, padding := 20, color := Color("#241710f5")) -> PanelContainer:
	var node := PanelContainer.new()
	var style: StyleBoxFlat = THEME.get_stylebox("panel", "PanelContainer").duplicate()
	style.bg_color = color
	style.set_content_margin_all(padding)
	node.add_theme_stylebox_override("panel", style)
	parent.add_child(node)
	return node


static func modal(parent: Node, title: String, width := 520, color := Color("#080b13be")) -> BoxContainer:
	var layer := shade(parent, color)
	var frame := panel(layer, 30)
	frame.custom_minimum_size.x = width
	anchor(frame, Control.PRESET_CENTER)
	var body := box(frame, false, 16)
	if not title.is_empty():
		label(body, title, 33, GOLD, true)
	return body


static func label(parent: Node, value: String, size := 18, color := CREAM, serif := false) -> Label:
	var text := Label.new()
	text.text = value
	text.add_theme_font_size_override("font_size", size)
	text.add_theme_color_override("font_color", color)
	if serif:
		if not _serif:
			_serif = SystemFont.new()
			_serif.font_names = PackedStringArray(["Georgia", "Liberation Serif", "DejaVu Serif"])
			_serif.font_weight = 700
		text.add_theme_font_override("font", _serif)
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	parent.add_child(text)
	return text


static func button(parent: Node, title: String, action: Callable, color := BLUE) -> Button:
	var node := Button.new()
	node.text = title
	node.focus_mode = Control.FOCUS_NONE
	node.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	if color != BLUE:
		var style: StyleBoxFlat = THEME.get_stylebox("normal", "Button").duplicate()
		style.bg_color = color
		node.add_theme_stylebox_override("normal", style)
		if color == GOLD or color == TEAL:
			node.add_theme_color_override("font_color", INK)
	node.pressed.connect(action)
	parent.add_child(node)
	return node


static func picture(parent: Node, texture: Texture2D, size: Vector2) -> TextureRect:
	var rect := TextureRect.new()
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	rect.texture = texture
	rect.custom_minimum_size = size
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(rect)
	return rect


static func card(parent: Node, id: StringName, width: float) -> TextureRect:
	return picture(parent, AssetRegistry.cards[id].texture, Vector2(width, width * 4.0 / 3.0))


static func portrait(parent: Node, id: StringName, size: float) -> TextureRect:
	var atlas := AtlasTexture.new()
	atlas.atlas = AssetRegistry.cards[id].texture
	var w := float(atlas.atlas.get_width())
	atlas.region = Rect2(w * 0.237, w * 0.336, w * 0.535, w * 0.535)
	return picture(parent, atlas, Vector2.ONE * size)


static func option(parent: Node, names: Array, index: int = 0) -> OptionButton:
	var field := OptionButton.new()
	for title: String in names:
		field.add_item(title)
	field.select(index)
	field.focus_mode = Control.FOCUS_NONE
	parent.add_child(field)
	return field


static func toggle(parent: Node, title: String, enabled: bool) -> CheckButton:
	var check := CheckButton.new()
	check.text = title
	check.button_pressed = enabled
	check.focus_mode = Control.FOCUS_NONE
	parent.add_child(check)
	return check
