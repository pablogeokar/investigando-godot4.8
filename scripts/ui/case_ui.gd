class_name CaseUI
extends RefCounted

const THEME = preload("res://data/themes/investigando_theme.tres")
const PORTRAIT_SHADER = preload("res://assets/shaders/portrait_circle.gdshader")
const UI_SPRITE_DIR := "res://assets/images/ui/"
const PORTRAIT_DIR := "res://assets/images/suspeitos/retratos/"

# Core palette derived from ui_conceitual.jpeg, ui.png, bloco_de_notas.png, and fazer_acusacao.png.
const GOLD := Color("#f0c96d")
const BRASS := Color("#c69d52")
const BRASS_LIGHT := Color("#e8c87a")
const BRASS_DARK := Color("#6e5126")
const CREAM := Color("#f3e8d0")
const PAPER := Color("#eadaba")
const PARCHMENT := Color("#f0e2c4")
const PARCHMENT_DARK := Color("#d7c39c")
const INK := Color("#2a1b10")
const SEPIA := Color("#5a3e28")
const WALNUT := Color("#2f1e13")
const WALNUT_LIGHT := Color("#4b301d")
const WALNUT_DARK := Color("#1c110a")
const MARBLE := Color("#1e2226")
const BLUE := Color("#162030")
const RED := Color("#8b1d23")
const RED_LIGHT := Color("#ad2930")
const RED_DARK := Color("#531015")
const JADE := Color("#246f55")
const TEAL := Color("#2eb8a6")

# Fontes embutidas: o navegador não expõe fontes do sistema, e Georgia/Open Sans não têm ✓ ✗ ◆ ★ →.
const SERIF_FILE := preload("res://assets/fonts/DejaVuSerif.ttf")
const SERIF_BOLD_FILE := preload("res://assets/fonts/DejaVuSerif-Bold.ttf")
# DejaVu Serif não tem ✓ ✗ ★: a DejaVu Sans completa os símbolos.
const SYMBOLS_FILE := preload("res://assets/fonts/DejaVuSans.ttf")
static var _serif: Font
static var _serif_regular: Font
static var _sprites: Dictionary = {}
static var _portraits: Dictionary = {}


static func portrait_texture(id: StringName) -> Texture2D:
	if _portraits.has(id):
		return _portraits[id]
	var path := PORTRAIT_DIR + String(id) + ".png"
	var tex: Texture2D
	if ResourceLoader.exists(path):
		tex = load(path)
	else:
		var atlas := AtlasTexture.new()
		atlas.atlas = AssetRegistry.cards[id].texture
		var w := float(atlas.atlas.get_width())
		atlas.region = Rect2(w * 0.237, w * 0.336, w * 0.535, w * 0.535)
		tex = atlas
	_portraits[id] = tex
	return tex


static func sprite(name: String) -> Texture2D:
	if _sprites.has(name):
		return _sprites[name]
	var tex: Texture2D = load(UI_SPRITE_DIR + name + ".png")
	_sprites[name] = tex
	return tex


static func serif_font(bold := true) -> Font:
	if bold:
		if not _serif:
			_serif = _make_serif(700, SERIF_BOLD_FILE)
		return _serif
	if not _serif_regular:
		_serif_regular = _make_serif(400, SERIF_FILE)
	return _serif_regular
static func _make_serif(weight: int, embedded: FontFile) -> Font:
	if OS.has_feature("web"):
		var web := embedded.duplicate() as FontFile
		web.fallbacks = [SYMBOLS_FILE]
		return web
	var font := SystemFont.new()
	font.font_names = PackedStringArray(["Georgia", "Palatino", "Liberation Serif", "DejaVu Serif"])
	font.font_weight = weight
	font.fallbacks = [embedded, SYMBOLS_FILE]
	return font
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


static func style_box(bg: Color, border: Color, border_w := 2, radius := 8,
		shadow_color := Color(0, 0, 0, 0.48), shadow_size := 8, pad_h := 16, pad_v := 10) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(border_w)
	s.set_corner_radius_all(radius)
	s.shadow_color = shadow_color
	s.shadow_size = shadow_size
	s.shadow_offset = Vector2(0, 2) if shadow_size > 0 else Vector2.ZERO
	s.content_margin_left = pad_h
	s.content_margin_right = pad_h
	s.content_margin_top = pad_v
	s.content_margin_bottom = pad_v
	return s


static func panel(parent: Node, padding := 20, color := Color("#2c1c12f6")) -> PanelContainer:
	var node := PanelContainer.new()
	var style: StyleBoxFlat = THEME.get_stylebox("panel", "PanelContainer").duplicate()
	style.bg_color = color
	style.border_color = BRASS
	style.set_border_width_all(2)
	style.set_content_margin_all(padding)
	node.add_theme_stylebox_override("panel", style)
	parent.add_child(node)
	return node


static func attach_corners(frame: Control, corner_size := 24.0, inset := 3.0, tint := Color.WHITE) -> void:
	# Draw corner flourishes directly inside the panel's draw pass so Container layout is never disturbed.
	var tl := sprite("corner_tl")
	var tr := sprite("corner_tr")
	var bl := sprite("corner_bl")
	var br := sprite("corner_br")
	frame.draw.connect(func() -> void:
		var sz := Vector2.ONE * corner_size
		var w := frame.size.x
		var h := frame.size.y
		frame.draw_texture_rect(tl, Rect2(Vector2(inset, inset), sz), false, tint)
		frame.draw_texture_rect(tr, Rect2(Vector2(w - inset - corner_size, inset), sz), false, tint)
		frame.draw_texture_rect(bl, Rect2(Vector2(inset, h - inset - corner_size), sz), false, tint)
		frame.draw_texture_rect(br, Rect2(Vector2(w - inset - corner_size, h - inset - corner_size), sz), false, tint))


static func ornate_panel(parent: Node, padding := 22, color := Color("#2b1b11f8"),
		corner_size := 26.0, border_color := BRASS) -> PanelContainer:
	var node := panel(parent, padding, color)
	var style: StyleBoxFlat = node.get_theme_stylebox("panel").duplicate()
	style.border_color = border_color
	style.set_border_width_all(2)
	style.shadow_color = Color(0, 0, 0, 0.58)
	style.shadow_size = 14
	style.shadow_offset = Vector2(0, 5)
	node.add_theme_stylebox_override("panel", style)
	# Inner dark-brass trim hairline drawn behind children.
	node.draw.connect(func() -> void:
		var r := Rect2(Vector2(5, 5), node.size - Vector2(10, 10))
		node.draw_rect(r, Color(BRASS_LIGHT.r, BRASS_LIGHT.g, BRASS_LIGHT.b, 0.34), false, 1.0)
		var r2 := Rect2(Vector2(2, 2), node.size - Vector2(4, 4))
		node.draw_rect(r2, Color(BRASS_DARK.r, BRASS_DARK.g, BRASS_DARK.b, 0.72), false, 1.0))
	if corner_size > 0:
		attach_corners(node, corner_size, 4.0)
	return node


static func divider(parent: Node, top_orientation := false, width := 240.0, height := 26.0) -> TextureRect:
	var rect := TextureRect.new()
	rect.texture = sprite("divider_top" if top_orientation else "divider_bottom")
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	rect.custom_minimum_size = Vector2(width, height)
	rect.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(rect)
	return rect


static func brass_plaque(parent: Node, title: String, font_size := 24, pad_h := 28, pad_v := 8) -> PanelContainer:
	var plaque := PanelContainer.new()
	var s := style_box(Color("#b58c44"), BRASS_LIGHT, 2, 6, Color(0, 0, 0, 0.52), 8, pad_h, pad_v)
	s.border_width_bottom = 3
	s.border_color = BRASS_DARK
	plaque.add_theme_stylebox_override("panel", s)
	plaque.draw.connect(func() -> void:
		var r := Rect2(Vector2(3, 3), plaque.size - Vector2(6, 6))
		plaque.draw_rect(r, Color(BRASS_LIGHT.r, BRASS_LIGHT.g, BRASS_LIGHT.b, 0.55), false, 1.2)
		# Brass rivets on left and right sides.
		var cy := plaque.size.y * 0.5
		for rx: float in [11.0, plaque.size.x - 11.0]:
			plaque.draw_circle(Vector2(rx, cy + 1), 3.0, Color("#4a3316"))
			plaque.draw_circle(Vector2(rx, cy), 2.8, Color("#e9cf89"))
			plaque.draw_circle(Vector2(rx - 0.8, cy - 0.8), 1.0, Color("#fff3c9")))
	parent.add_child(plaque)
	var lbl := label(plaque, title, font_size, INK, true)
	lbl.add_theme_color_override("font_shadow_color", Color(1, 0.94, 0.72, 0.35))
	lbl.add_theme_constant_override("shadow_offset_x", 0)
	lbl.add_theme_constant_override("shadow_offset_y", 1)
	return plaque


static func modal(parent: Node, title: String, width := 540, color := Color("#080b13c4")) -> BoxContainer:
	var layer := shade(parent, color)
	var frame := ornate_panel(layer, 28, Color("#291a10f9"), 28.0)
	frame.custom_minimum_size.x = width
	anchor(frame, Control.PRESET_CENTER)
	var body := box(frame, false, 14)
	if not title.is_empty():
		var head := box(body, false, 4)
		var lbl := label(head, title, 30, BRASS_LIGHT, true)
		lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.65))
		lbl.add_theme_constant_override("shadow_offset_y", 2)
		divider(head, false, minf(width * 0.58, 280.0), 22.0)
	return body


static func label(parent: Node, value: String, size := 18, color := CREAM, serif := false) -> Label:
	var text := Label.new()
	text.text = value
	text.add_theme_font_size_override("font_size", size)
	text.add_theme_color_override("font_color", color)
	if serif:
		text.add_theme_font_override("font", serif_font(true))
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	parent.add_child(text)
	return text


static func _apply_button_palette(node: Button, color: Color) -> void:
	var normal: StyleBoxFlat
	var hover: StyleBoxFlat
	var pressed: StyleBoxFlat
	var disabled := style_box(Color("#494035e6"), Color("#786d5c"), 2, 6, Color.TRANSPARENT, 0, 16, 9)
	var font_col := Color("#f5e3be")
	var font_hover := Color("#fff0be")
	var font_pressed := Color("#dbc08b")
	if color == GOLD:
		normal = style_box(Color("#9f7733"), Color("#e8c87a"), 2, 6, Color(0, 0, 0, 0.45), 6, 18, 10)
		normal.border_width_bottom = 3
		hover = style_box(Color("#bf9142"), Color("#ffdf8e"), 2, 6, Color(0.96, 0.76, 0.30, 0.52), 11, 18, 10)
		hover.border_width_bottom = 3
		pressed = style_box(Color("#7d5c24"), Color("#c69d52"), 2, 6, Color.TRANSPARENT, 0, 18, 10)
		pressed.border_width_top = 3
		pressed.border_width_bottom = 1
		font_col = Color("#1e1209")
		font_hover = Color("#160d05")
		font_pressed = Color("#24170c")
	elif color == RED:
		normal = style_box(Color("#7f1c22"), Color("#d2a656"), 2, 6, Color(0.45, 0.04, 0.06, 0.52), 7, 18, 10)
		normal.border_width_bottom = 3
		hover = style_box(Color("#a1252d"), Color("#f5d27b"), 2, 6, Color(0.92, 0.35, 0.25, 0.48), 11, 18, 10)
		hover.border_width_bottom = 3
		pressed = style_box(Color("#561015"), Color("#a88342"), 2, 6, Color.TRANSPARENT, 0, 18, 10)
		pressed.border_width_top = 3
		pressed.border_width_bottom = 1
		font_col = Color("#fae9c8")
		font_hover = Color("#fff4d8")
	elif color == JADE or color == TEAL:
		var base := Color("#1f644d") if color == JADE else Color("#1c6d63")
		normal = style_box(base, Color("#cfa759"), 2, 6, Color(0, 0, 0, 0.42), 6, 17, 9)
		normal.border_width_bottom = 3
		hover = style_box(base.lightened(0.18), Color("#f2d27d"), 2, 6, Color(0.32, 0.85, 0.72, 0.36), 9, 17, 9)
		hover.border_width_bottom = 3
		pressed = style_box(base.darkened(0.28), Color("#9d7b3d"), 2, 6, Color.TRANSPARENT, 0, 17, 9)
		pressed.border_width_top = 3
		pressed.border_width_bottom = 1
		font_col = Color("#f6ebd2")
		font_hover = Color("#fff7dc")
	else:
		normal = style_box(Color("#3a2517"), Color("#be9448"), 2, 6, Color(0, 0, 0, 0.42), 5, 16, 9)
		normal.border_width_bottom = 3
		hover = style_box(Color("#563820"), Color("#f2cf78"), 2, 6, Color(0.92, 0.69, 0.25, 0.42), 9, 16, 9)
		hover.border_width_bottom = 3
		pressed = style_box(Color("#24160d"), Color("#9a763a"), 2, 6, Color.TRANSPARENT, 0, 16, 9)
		pressed.border_width_top = 3
		pressed.border_width_bottom = 1
	node.add_theme_stylebox_override("normal", normal)
	node.add_theme_stylebox_override("hover", hover)
	node.add_theme_stylebox_override("pressed", pressed)
	node.add_theme_stylebox_override("disabled", disabled)
	node.add_theme_color_override("font_color", font_col)
	node.add_theme_color_override("font_hover_color", font_hover)
	node.add_theme_color_override("font_pressed_color", font_pressed)
	node.add_theme_color_override("font_disabled_color", Color("#9f9482"))


static func button(parent: Node, title: String, action: Callable, color := BLUE,
		icon_tex: Texture2D = null, icon_max_width := 24) -> Button:
	var node := Button.new()
	node.text = title
	node.focus_mode = Control.FOCUS_NONE
	node.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	node.add_theme_font_override("font", serif_font(true))
	node.add_theme_font_size_override("font_size", 16)
	_apply_button_palette(node, color)
	if icon_tex:
		node.icon = icon_tex
		node.expand_icon = true
		node.add_theme_constant_override("icon_max_width", icon_max_width)
		node.add_theme_constant_override("h_separation", 8)
	node.pressed.connect(action)
	parent.add_child(node)
	return node


static func coin_button(parent: Node, sprite_name: String, tooltip: String,
		action: Callable, diameter := 56.0) -> Button:
	# Uses Button (not TextureButton) so self-tests counting TextureButtons for cards remain unaffected.
	var node := Button.new()
	node.focus_mode = Control.FOCUS_NONE
	node.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	node.tooltip_text = tooltip
	node.custom_minimum_size = Vector2.ONE * diameter
	node.size = Vector2.ONE * diameter
	var empty := StyleBoxEmpty.new()
	var hover_ring := style_box(Color(1, 0.88, 0.48, 0.14), Color(1, 0.86, 0.45, 0.78), 2,
			int(diameter * 0.5), Color(0.95, 0.72, 0.25, 0.46), 10, 0, 0)
	var pressed_ring := style_box(Color(0, 0, 0, 0.22), Color(0.75, 0.58, 0.28, 0.7), 1,
			int(diameter * 0.5), Color.TRANSPARENT, 0, 0, 0)
	node.add_theme_stylebox_override("normal", empty)
	node.add_theme_stylebox_override("hover", hover_ring)
	node.add_theme_stylebox_override("pressed", pressed_ring)
	node.add_theme_stylebox_override("disabled", empty)
	var pic := TextureRect.new()
	pic.texture = sprite(sprite_name)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	node.add_child(pic)
	fill(pic)
	node.mouse_entered.connect(func() -> void: pic.modulate = Color(1.12, 1.07, 0.94))
	node.mouse_exited.connect(func() -> void: pic.modulate = Color.WHITE)
	node.button_down.connect(func() -> void: pic.scale = Vector2(0.94, 0.94); pic.pivot_offset = pic.size * 0.5)
	node.button_up.connect(func() -> void: pic.scale = Vector2.ONE)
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
	var rect := picture(parent, AssetRegistry.cards[id].texture, Vector2(width, width * 4.0 / 3.0))
	rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return rect


static func portrait(parent: Node, id: StringName, size: float) -> TextureRect:
	var rect := picture(parent, portrait_texture(id), Vector2.ONE * size)
	rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return rect


static func round_portrait(parent: Node, id: StringName, diameter: float, accent := BRASS) -> Control:
	var holder := Control.new()
	holder.custom_minimum_size = Vector2.ONE * diameter
	holder.size = Vector2.ONE * diameter
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	holder.draw.connect(func() -> void:
		var c := holder.size * 0.5
		var r := minf(c.x, c.y)
		# Drop shadow + antique brass double bezel.
		holder.draw_circle(c + Vector2(0, 2), r, Color(0, 0, 0, 0.52), true, -1, true)
		holder.draw_circle(c, r, BRASS_DARK, true, -1, true)
		holder.draw_circle(c, r - 2.0, BRASS, true, -1, true)
		holder.draw_circle(c, r - 4.0, BRASS_LIGHT, true, -1, true)
		holder.draw_circle(c, r - 5.5, accent.darkened(0.25), true, -1, true))
	parent.add_child(holder)
	var pic := portrait(holder, id, diameter - 11.0)
	pic.position = Vector2(5.5, 5.5)
	pic.size = Vector2.ONE * (diameter - 11.0)
	var mat := ShaderMaterial.new()
	mat.shader = PORTRAIT_SHADER
	mat.set_shader_parameter("rim_color", BRASS_LIGHT)
	if pic.texture is AtlasTexture:
		var atlas := pic.texture as AtlasTexture
		var aw := maxf(float(atlas.atlas.get_width()), 1.0)
		var ah := maxf(float(atlas.atlas.get_height()), 1.0)
		mat.set_shader_parameter("uv_rect", Vector4(
				atlas.region.position.x / aw, atlas.region.position.y / ah,
				atlas.region.size.x / aw, atlas.region.size.y / ah))
	else:
		mat.set_shader_parameter("uv_rect", Vector4(0.0, 0.0, 1.0, 1.0))
	pic.material = mat
	return holder


static func option(parent: Node, names: Array, index: int = 0) -> OptionButton:
	var field := OptionButton.new()
	for title: String in names:
		field.add_item(title)
	field.select(index)
	field.focus_mode = Control.FOCUS_NONE
	field.add_theme_font_override("font", serif_font(true))
	field.add_theme_font_size_override("font_size", 15)
	parent.add_child(field)
	return field


static func toggle(parent: Node, title: String, enabled: bool) -> CheckButton:
	var check := CheckButton.new()
	check.text = title
	check.button_pressed = enabled
	check.focus_mode = Control.FOCUS_NONE
	parent.add_child(check)
	return check
