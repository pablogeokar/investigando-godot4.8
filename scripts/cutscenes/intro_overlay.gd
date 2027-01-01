extends Control

signal skip_requested

const U = preload("res://scripts/ui/case_ui.gd")
const BRASS := Color("#C5A059")
const DARK := Color("#0F0704")
const GOLD := Color("#F7CB59")
const IVORY := Color("#EAE4D7")
const CUES := {
	32.3: "E agora?",
	33.5: "Quem matou o Sr. Rico?",
	34.8: "Em qual cômodo da mansão o crime ocorreu?",
	36.3: "Qual foi a arma do crime?",
	37.8: "Comece agora investigando este assassinato.",
}

var _shade: ColorRect
var _plate: PanelContainer
var _stack: BoxContainer
var _lines: Dictionary[float, Label] = {}
var _skip: Button


func _ready() -> void:
	theme = U.THEME
	U.fill(self)
	_shade = U.shade(self, DARK)
	_shade.material = ShaderMaterial.new()
	_shade.material.shader = preload("res://assets/shaders/intro_vignette.gdshader")
	_plate = U.ornate_panel(self, 20, DARK, 34, BRASS)
	_plate.name = "Placa"
	_plate.draw.connect(_draw_seals)
	_stack = U.box(_plate)
	for cue: float in CUES:
		if cue == 33.5 or cue == 37.8:
			U.divider(_stack, cue == 33.5)
		var tint := GOLD if cue == 32.3 or cue == 37.8 else IVORY
		var line := U.paragraph(_stack, CUES[cue], 18, tint)
		line.add_theme_font_override("font", U.serif_font(cue == 32.3))
		line.size_flags_horizontal = SIZE_SHRINK_CENTER
		_lines[cue] = line
	_skip = U.button(self, "Pular", skip_requested.emit, U.WALNUT,
			CaseIcons.texture(CaseIcons.Kind.ARROW_RIGHT, 16))
	_skip.icon_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_skip.expand_icon = false
	_skip.custom_minimum_size.y = 46
	_skip.add_theme_stylebox_override("normal", U.style_box(Color(DARK, 0.80), BRASS, 1, 6,
			Color.TRANSPARENT, 0, 12, 8))
	_skip.reset_size()
	resized.connect(_layout)
	_plate.minimum_size_changed.connect(_center_plate, CONNECT_DEFERRED)
	_layout()
	set_time(0.0)


# A apresentação depende apenas do relógio mestre, inclusive após uma busca na timeline.
func set_time(seconds: float) -> void:
	_plate.visible = seconds >= 32.0
	_shade.visible = _plate.visible
	if not _plate.visible:
		return
	_shade.modulate.a = smoothstep(32.0, 37.8, seconds)
	_plate.modulate.a = smoothstep(32.0, 32.7, seconds)
	for cue: float in _lines:
		_lines[cue].modulate.a = ease(clampf((seconds - cue) / 0.55, 0.0, 1.0), 0.3)


func _layout() -> void:
	var area := U.safe_rect(self)
	_skip.position = area.end - _skip.size
	var width := minf(area.size.x * (1.0 if area.size.x < 680 else 0.84), minf(area.size.y * 1.55, 1140.0))
	var body := roundi(maxf(18.0, width / 26.0))
	_stack.add_theme_constant_override("separation", roundi(body * 0.32))
	for cue: float in _lines:
		var line := _lines[cue]
		var font_size := roundi(body * 1.63) if cue == 32.3 else body
		line.add_theme_font_size_override("font_size", font_size)
		# Equilibre as quebras das frases longas no celular, sem mudar o texto.
		var span := line.get_theme_font("font").get_string_size(line.text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
		var room := width - 40
		line.custom_minimum_size.x = minf(room, span * 0.64) if span > room else room
	for divider: TextureRect in _stack.find_children("*", "TextureRect", false, false):
		divider.custom_minimum_size = Vector2(body * 8, body * 1.3)
	_plate.custom_minimum_size.x = width
	_center_plate()


func _center_plate() -> void:
	_plate.reset_size()
	var area := U.safe_rect(self)
	# Em telas baixas preserve o alvo de toque inteiro abaixo da moldura.
	var available := area.size.y - _skip.size.y - 20
	var fit := minf(1.0, maxf(1.0, available) / _plate.size.y)
	_plate.scale = Vector2.ONE * fit
	var extent := _plate.size * fit
	_plate.position = area.get_center() - extent * 0.5
	_plate.position.y = minf(_plate.position.y, _skip.position.y - 12 - extent.y)


func _draw_seals() -> void:
	for y: float in [1.0, _plate.size.y - 1]:
		var center := Vector2(_plate.size.x / 2, y)
		_plate.draw_circle(center, 11, DARK, true, -1, true)
		_plate.draw_circle(center, 11, BRASS, false, 2, true)
		_plate.draw_circle(center, 8, BRASS, false, 1, true)
		_plate.draw_colored_polygon(PackedVector2Array([center + Vector2.UP * 6, center + Vector2.RIGHT * 4,
				center + Vector2.DOWN * 6, center + Vector2.LEFT * 4]), GOLD)
