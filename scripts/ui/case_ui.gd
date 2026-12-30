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
static var _web_css_size := Vector2.ZERO
static var _web_safe := Vector4.ZERO


static func _read_web_viewport() -> void:
	if not OS.has_feature("web") or not Engine.has_singleton("JavaScriptBridge"):
		return
	var raw: Variant = JavaScriptBridge.eval(
		"JSON.stringify([window.innerWidth||0,window.innerHeight||0,parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sat'))||0,parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sar'))||0,parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sab'))||0,parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sal'))||0])"
	)
	if raw is String:
		var parsed: Variant = JSON.parse_string(raw)
		if parsed is Array and parsed.size() >= 6:
			_web_css_size = Vector2(float(parsed[0]), float(parsed[1]))
			_web_safe = Vector4(float(parsed[2]), float(parsed[3]), float(parsed[4]), float(parsed[5]))


static func is_touch_device() -> bool:
	if OS.has_feature("mobile") or DisplayServer.is_touchscreen_available():
		return true
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		var raw: Variant = JavaScriptBridge.eval(
			"(('ontouchstart' in window) || (navigator.maxTouchPoints > 0) || (window.matchMedia && window.matchMedia('(pointer: coarse)').matches)) ? 1 : 0"
		)
		return int(raw) == 1
	return false


static func viewport_size(node: Node = null) -> Vector2:
	if node and node.is_inside_tree():
		var vp := node.get_viewport()
		if vp:
			var sz := vp.get_visible_rect().size
			if sz.x > 1.0 and sz.y > 1.0:
				return sz
	var loop := Engine.get_main_loop()
	if loop is SceneTree and (loop as SceneTree).root:
		var sz := (loop as SceneTree).root.get_visible_rect().size
		if sz.x > 1.0 and sz.y > 1.0:
			return sz
	return Vector2(1440.0, 900.0)


static func physical_ui_size(window: Window) -> Vector2:
	if OS.has_feature("web"):
		_read_web_viewport()
		if _web_css_size.x > 1.0 and _web_css_size.y > 1.0:
			return _web_css_size
	var scale := maxf(DisplayServer.screen_get_scale(), 1.0)
	if OS.has_feature("android"):
		scale = maxf(1.0, DisplayServer.screen_get_dpi() / 160.0)
	var win := Vector2(window.size)
	if win.x <= 1.0 or win.y <= 1.0:
		return Vector2(1440.0, 900.0)
	return win / scale


# Ajusta o content_scale_factor mantendo 1440x900 (f=1.0) no desktop e dando escala confortável no mobile.
static func sync_viewport_scale(window: Window) -> float:
	if not window or DisplayServer.get_name() == "headless":
		return 1.0
	var css := physical_ui_size(window)
	# O modo expand usa a dimensão mais restritiva da resolução de referência.
	var reference := Vector2(window.content_scale_size)
	var factor := maxf(reference.x / css.x, reference.y / css.y)
	var short_side := minf(css.x, css.y)
	# O limite inferior mantém espaço para os controles até nos menores telefones.
	factor *= minf(1.0, short_side / 375.0)
	factor = maxf(1.0, factor)
	if absf(window.content_scale_factor - factor) > 0.015:
		window.content_scale_factor = factor
	return factor


# Safe margins (left, top, right, bottom) em coordenadas lógicas do viewport.
static func safe_margins(node: Node = null) -> Vector4:
	var vp := viewport_size(node)
	var compact := vp.x < 920.0 or vp.y < 580.0
	var pad := 10.0 if compact else 18.0
	var top := pad
	var right := pad
	var bottom := pad
	var left := pad
	if OS.has_feature("web") and _web_css_size.x > 1.0 and _web_css_size.y > 1.0:
		var sx := vp.x / _web_css_size.x
		var sy := vp.y / _web_css_size.y
		top = maxf(top, _web_safe.x * sy + 4.0)
		right = maxf(right, _web_safe.y * sx + 4.0)
		bottom = maxf(bottom, _web_safe.z * sy + 4.0)
		left = maxf(left, _web_safe.w * sx + 4.0)
	elif OS.has_feature("mobile"):
		var area := Rect2(DisplayServer.get_display_safe_area())
		var win := Vector2(DisplayServer.window_get_size())
		if area.size.x > 0 and area.size.y > 0 and win.x > 0 and win.y > 0:
			var sx := vp.x / win.x
			var sy := vp.y / win.y
			left = maxf(left, area.position.x * sx + 4.0)
			top = maxf(top, area.position.y * sy + 4.0)
			right = maxf(right, (win.x - area.end.x) * sx + 4.0)
			bottom = maxf(bottom, (win.y - area.end.y) * sy + 4.0)
	return Vector4(left, top, right, bottom)


static func is_portrait(node: Node = null) -> bool:
	var vp := viewport_size(node)
	return vp.y > vp.x


static func is_compact(node: Node = null) -> bool:
	var vp := viewport_size(node)
	return vp.x < 1120.0 or vp.y < 730.0


static func is_narrow(node: Node = null) -> bool:
	return viewport_size(node).x < 680.0


static func modal_width(parent: Node, desired: float, margin := 24.0) -> float:
	var vp := viewport_size(parent)
	return minf(desired, maxf(vp.x - margin * 2.0, 280.0))


static func flow(parent: Node, h_gap := 8, v_gap := 8) -> HFlowContainer:
	var node := HFlowContainer.new()
	node.add_theme_constant_override("h_separation", h_gap)
	node.add_theme_constant_override("v_separation", v_gap)
	node.alignment = FlowContainer.ALIGNMENT_CENTER
	parent.add_child(node)
	return node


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


# Ancora pelo tamanho mínimo final. Rótulos com quebra automática inflam o tamanho na primeira
# passada de layout (largura zero, uma palavra por linha) e o Control não encolhe sozinho.
static func fit(node: Control, preset: Control.LayoutPreset, offset := Vector2.ZERO) -> void:
	var refit := func() -> void:
		if is_instance_valid(node) and node.is_inside_tree():
			node.reset_size()
			anchor(node, preset, offset)
	anchor(node, preset, offset)
	refit.call_deferred()
	node.minimum_size_changed.connect(refit, CONNECT_DEFERRED)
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


static func safe_rect(node: Control, inset := 0.0) -> Rect2:
	var margins := safe_margins(node)
	var start := Vector2(margins.x, margins.y)
	var end := Vector2(margins.z, margins.w)
	return Rect2(start, (viewport_size(node) - start - end).max(Vector2.ONE)).grow(-inset)


# A moldura tem largura definida antes de medir a altura dos textos. Somente
# o conteúdo rola. O rodapé continua acessível inclusive com o teclado aberto.
static func modal(parent: Node, title: String, width := 540, color := Color("#080b13c4")) -> BoxContainer:
	var compact := is_compact(parent)
	var pad := 14 if compact else 26
	var layer := shade(parent, color)
	var frame := ornate_panel(layer, pad, Color("#291a10fc"), 18.0 if compact else 28.0)
	var stack := box(frame, false, 8 if compact else 12)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.follow_focus = true
	stack.add_child(scroll)
	var body := box(scroll, false, 9 if compact else 13)
	body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if not title.is_empty():
		var head := box(body, false, 3)
		var lbl := label(head, title, 21 if compact else 29, BRASS_LIGHT, true)
		lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.65))
		lbl.add_theme_constant_override("shadow_offset_y", 2)
		divider(head, false, 160.0 if compact else 252.0, 14.0 if compact else 20.0)
	var layout := func() -> void:
		if not is_instance_valid(frame) or not frame.is_inside_tree():
			return
		var area := safe_rect(layer, 4.0 if is_compact(layer) else 18.0)
		var desired_h := body.get_combined_minimum_size().y + pad * 2.0
		if stack.get_child_count() > 1:
			desired_h += stack.get_child(1).get_combined_minimum_size().y + stack.get_theme_constant("separation")
		frame.size = Vector2(minf(width, area.size.x), minf(desired_h, area.size.y))
		frame.position = (area.get_center() - frame.size * 0.5).round()
	layer.resized.connect(layout, CONNECT_DEFERRED)
	body.minimum_size_changed.connect(layout, CONNECT_DEFERRED)
	stack.minimum_size_changed.connect(layout, CONNECT_DEFERRED)
	layout.call()
	layout.call_deferred()
	return body


static func footer(body: BoxContainer) -> HFlowContainer:
	return flow(body.get_parent().get_parent(), 8, 6)


static func text_field(value: String, limit: int, placeholder := "") -> LineEdit:
	var field := LineEdit.new()
	field.max_length = limit
	field.text = value
	field.placeholder_text = placeholder
	field.select_all_on_focus = true
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		field.gui_input.connect(_sync_web_input.bind(field), CONNECT_DEFERRED)
	return field


static func _sync_web_input(event: InputEvent, field: LineEdit) -> void:
	if not (event is InputEventMouseButton or event is InputEventScreenTouch) or event.pressed:
		return
	if not is_instance_valid(field) or not field.has_focus():
		return
	# O Godot reutiliza o mesmo input HTML para todos os campos no teclado
	# virtual. Sem o limite, o Backspace apaga primeiro caracteres invisíveis.
	var element = JavaScriptBridge.get_interface("document").activeElement
	if element == null or element.tagName != "INPUT" or element.value != field.text:
		return
	if field.max_length > 0:
		element.maxLength = field.max_length
	else:
		element.removeAttribute("maxlength")
	element.setAttribute("autocorrect", "off")
	element.spellcheck = false


static func paragraph(parent: Node, value: String, size := 17, color := CREAM, serif := false) -> Label:
	var text := label(parent, value, size, color, serif)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return text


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
	var compact := is_compact(parent)
	node.add_theme_font_size_override("font_size", 15 if compact else 16)
	if compact:
		node.custom_minimum_size.y = 46.0
	_apply_button_palette(node, color)
	if compact:
		for state in ["normal", "hover", "pressed", "disabled"]:
			var style := node.get_theme_stylebox(state).duplicate() as StyleBoxFlat
			style.content_margin_left = 10
			style.content_margin_right = 10
			node.add_theme_stylebox_override(state, style)
	if icon_tex:
		node.icon = icon_tex
		node.expand_icon = true
		node.add_theme_constant_override("icon_max_width", mini(icon_max_width, 22) if compact else icon_max_width)
		node.add_theme_constant_override("h_separation", 6 if compact else 8)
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
	if is_compact(parent):
		field.custom_minimum_size.y = 44
		field.get_popup().add_theme_constant_override("v_separation", 22)
	field.select(index)
	field.focus_mode = Control.FOCUS_NONE
	field.add_theme_font_override("font", serif_font(true))
	field.add_theme_font_size_override("font_size", 15)
	parent.add_child(field)
	return field


static func toggle(parent: Node, title: String, enabled: bool) -> CheckButton:
	var check := CheckButton.new()
	if is_compact(parent):
		check.custom_minimum_size.y = 44
		check.add_theme_font_size_override("font_size", 14)
	check.text = title
	check.button_pressed = enabled
	check.focus_mode = Control.FOCUS_NONE
	parent.add_child(check)
	return check
