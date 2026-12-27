class_name PreviewControls
extends CanvasLayer

const VIEWS := ["Diorama", "Isométrica", "Superior"]
const ACCENT := Color("#e6c27f")
const PAPER := Color("#f9edd4")
var _world: BoardWorld
var _play: Button
var _view: Button
var _status: Label
var _tips: Label


func _ready() -> void:
	_world = get_parent()
	var tools := VBoxContainer.new()
	tools.position = Vector2(24, 24)
	tools.add_theme_constant_override("separation", 8)
	add_child(tools)
	_play = _button(tools, "Simular partida", _world.toggle_preview)
	_view = _button(tools, "Diorama", _next_view)
	_status = Label.new()
	_status.add_theme_color_override("font_color", ACCENT)
	_status.add_theme_color_override("font_shadow_color", Color.BLACK)
	_status.add_theme_font_size_override("font_size", 15)
	tools.add_child(_status)
	var help := VBoxContainer.new()
	add_child(help)
	help.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	help.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	help.offset_right = -24
	help.offset_top = 24
	var button := _button(help, "Controles   ?", _toggle_help)
	button.size_flags_horizontal = Control.SIZE_SHRINK_END
	_tips = Label.new()
	_tips.text = "Seta ou porta   ·   Inspecionar\nBotão direito   ·   Girar\nRoda   ·   Aproximar\nWASD   ·   Deslocar\nTab   ·   Alternar vista\nR   ·   Restaurar câmera\nEspaço   ·   Simular ou pausar"
	_tips.add_theme_stylebox_override("normal", _style(false))
	_tips.add_theme_color_override("font_color", PAPER)
	_tips.add_theme_constant_override("line_spacing", 7)
	help.add_child(_tips)
	_tips.hide()


func _button(parent: Control, title: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = title
	button.focus_mode = Control.FOCUS_NONE
	button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	button.add_theme_color_override("font_color", PAPER)
	button.add_theme_color_override("font_hover_color", ACCENT)
	button.add_theme_stylebox_override("normal", _style(false))
	button.add_theme_stylebox_override("hover", _style(true))
	button.add_theme_stylebox_override("pressed", _style(true))
	button.pressed.connect(action)
	parent.add_child(button)
	return button


func _style(hover: bool) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color("#392c2a") if hover else Color("#121624ef")
	style.set_border_width_all(1)
	style.border_color = ACCENT if hover else Color("#886941")
	style.set_corner_radius_all(6)
	style.content_margin_left = 16
	style.content_margin_right = 16
	style.content_margin_top = 9
	style.content_margin_bottom = 9
	return style


func _toggle_help() -> void:
	_tips.visible = not _tips.visible


func _next_view() -> void:
	_world.reset_inspection()
	_world.rig.select_view(((_world.rig.preset + 1) % 3) as CameraRig3D.View)


func _process(_delta: float) -> void:
	_view.text = "Vista   ·   " + VIEWS[_world.rig.preset]
	_play.text = "Pausar partida" if _world.running else "Simular partida"
	var state := _world.game.state
	if state.phase == GameController.TurnPhase.GAME_OVER:
		_play.text = "Nova simulação"
		_status.text = "Fim da partida" if state.winner_index < 0 else "Vitória\n" + state.players[state.winner_index].name
	elif _world.running or state.turn_number > 1:
		_status.text = "Turno %d\n%s" % [state.turn_number, state.active().name]
		if not _world.running:
			_play.text = "Continuar partida"
	else:
		_status.text = ""
