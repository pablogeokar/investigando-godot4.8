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
var _back: Button
var _passage: Button
var _title: Label
var _suggestion: Label
var _choices: VBoxContainer
var _suspect: OptionButton
var _weapon: OptionButton
var _reject: Label
var _announcement: SuggestionRecord


func _ready() -> void:
	_world = get_parent()
	_world.game.suggestion_announced.connect(func(record: SuggestionRecord) -> void: _announcement = record)
	_world.game.turn_started.connect(func(_id: int, _actions: Dictionary) -> void: _announcement = null)
	var compact := get_viewport().get_visible_rect().size.x < 960.0 or get_viewport().get_visible_rect().size.y < 600.0
	var tools := VBoxContainer.new()
	tools.position = Vector2(12, 12) if compact else Vector2(24, 24)
	tools.add_theme_constant_override("separation", 6 if compact else 8)
	add_child(tools)
	_play = _button(tools, "Simular partida", _world.toggle_preview)
	_view = _button(tools, "Diorama", _next_view)
	_back = _button(tools, "Voltar ao tabuleiro", _world.return_to_board)
	_passage = _button(tools, "Passagem secreta", _world.visit_passage)
	_title = _caption(Control.PRESET_CENTER_TOP, 23, 24)
	_suggestion = _caption(Control.PRESET_CENTER_BOTTOM, 18, -64)
	_choices = VBoxContainer.new()
	tools.add_child(_choices)
	_suspect = _picker(CardData.Category.SUSPECT)
	_weapon = _picker(CardData.Category.WEAPON)
	_button(_choices, "Fazer palpite", _submit)
	_button(_choices, "Passar", _skip)
	_reject = Label.new()
	_reject.text = "Palpite repetido"
	_reject.hide()
	_choices.add_child(_reject)
	_status = Label.new()
	_status.add_theme_color_override("font_color", ACCENT)
	_status.add_theme_color_override("font_shadow_color", Color.BLACK)
	_status.add_theme_font_size_override("font_size", 15)
	tools.add_child(_status)
	var help := VBoxContainer.new()
	add_child(help)
	help.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	help.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	help.offset_right = -12 if compact else -24
	help.offset_top = 12 if compact else 24
	var button := _button(help, "?" if compact else "Controles   ?", _toggle_help)
	button.size_flags_horizontal = Control.SIZE_SHRINK_END
	_tips = Label.new()
	_tips.text = "Toque na porta · Visitar sala\nAlçapão · Passagem secreta\n1 dedo · Mover câmera\n2 dedos · Zoom e girar" if compact else \
			"Seta ou porta   ·   Visitar sala\nAlçapão   ·   Explorar passagem\nEsc   ·   Voltar ao tabuleiro\nBotão direito   ·   Girar\nRoda   ·   Aproximar\nWASD   ·   Deslocar\nTab   ·   Alternar vista\nR   ·   Restaurar câmera\nEspaço   ·   Simular ou pausar"
	_tips.add_theme_stylebox_override("normal", _style(false))
	_tips.add_theme_color_override("font_color", PAPER)
	_tips.add_theme_constant_override("line_spacing", 5 if compact else 7)
	help.add_child(_tips)
	_tips.hide()


func _picker(category: CardData.Category) -> OptionButton:
	var field := OptionButton.new()
	field.focus_mode = Control.FOCUS_NONE
	field.add_theme_stylebox_override("normal", _style(false))
	for card: CardData in AssetRegistry.get_deck(_world.game.state.config.use_eight_suspects):
		if card.category == category:
			field.add_item(card.display_name)
			field.set_item_metadata(field.item_count - 1, card.id)
	_choices.add_child(field)
	return field


func _submit() -> void:
	if not _world.busy and not _world.running:
		_reject.visible = not _world.game.suggest(_suspect.get_selected_metadata(), _weapon.get_selected_metadata())


func _skip() -> void:
	if not _world.busy and not _world.running:
		_world.game.skip_suggestion()


func _caption(anchor: Control.LayoutPreset, size: int, offset: float) -> Label:
	var title := Label.new()
	add_child(title)
	title.set_anchors_and_offsets_preset(anchor)
	title.offset_left = 0
	title.offset_right = 0
	title.grow_horizontal = Control.GROW_DIRECTION_BOTH
	title.offset_top = offset
	title.offset_bottom = offset
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title.add_theme_font_size_override("font_size", size)
	title.add_theme_color_override("font_color", ACCENT)
	title.add_theme_stylebox_override("normal", _style(false))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return title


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
	var room := _world.transitions.active
	_title.visible = room != null
	_view.visible = room == null
	_play.visible = not _world.visiting
	_back.visible = _world.visiting
	_back.disabled = _world.busy
	var state := _world.game.state
	var paused := not _world.visiting and not _world.running and not _world.busy
	_choices.visible = paused and room != null and state.phase == GameController.TurnPhase.SUGGESTION_PHASE
	if not _choices.visible:
		_reject.hide()
	_passage.visible = room != null and room.hatch != null and (
			_world.visiting or (paused and state.phase == GameController.TurnPhase.TURN_START))
	_passage.disabled = _world.busy
	_suggestion.hide()
	if room:
		var data := AssetRegistry.board.rooms[room.room_id]
		_title.text = data.display_name
		if _passage.visible:
			_passage.text = "⇄  " + AssetRegistry.board.rooms[data.secret_target].display_name
		if not _world.visiting:
			_show_suggestion()
	_view.text = "Vista   ·   " + VIEWS[_world.rig.preset]
	_play.text = "Pausar partida" if _world.running else "Simular partida"
	if _world.visiting:
		_status.text = "Visita livre"
	elif state.phase == GameController.TurnPhase.GAME_OVER:
		_play.text = "Nova simulação"
		_status.text = "Fim da partida" if state.winner_index < 0 else "Vitória\n" + state.players[state.winner_index].name
	elif _world.running or state.turn_number > 1:
		_status.text = "Turno %d\n%s" % [state.turn_number, state.active().name]
		if not _world.running:
			_play.text = "Continuar partida"
	else:
		_status.text = ""


func _show_suggestion() -> void:
	var state := _world.game.state
	if state.phase == GameController.TurnPhase.SUGGESTION_PHASE:
		_suggestion.text = "Palpite de " + state.active().name
		if _world.running:
			_suggestion.text += "   ·   Pause para escolher as cartas"
		_suggestion.show()
	elif _announcement:
		_suggestion.text = "Palpite de %s   ·   %s   ·   %s" % [state.active().name,
				AssetRegistry.cards[_announcement.suspect_id].display_name,
				AssetRegistry.cards[_announcement.weapon_id].display_name]
		_suggestion.show()
