class_name GameHud
extends Control

signal menu_requested
signal restart_requested
const U = preload("res://scripts/ui/case_ui.gd")
const Phase = GameController.TurnPhase
const SAVE_PATH := "user://investigando.res"
const PHASES := ["", "Preparação", "Ordem", "Início do turno", "Dados", "Movimento",
		"Movimento", "Palpite", "Contestação", "Fim do turno", "Fim do turno", "Fim do caso"]
var save_path := SAVE_PATH
var world: BoardWorld
var game: GameController
var settings: InvestigationSettings
var tray := DiceTray3D.new()
var highlights := TileHighlighter3D.new()
var hud := Control.new()
var drawer := Control.new()
var overlay := Control.new()
var viewer := -1
var locked := false
var waiting := false
var _shared := false
var _refresh := true
var _delay := 0.0
var _close := Callable()
var _shown: SuggestionRecord
var _eliminated := -1
var _notice := ""
var _suggestion := ""
var _hand := false
var _distance: Label
var _finished := false
var _notes_visible := false
var _human_count := 0


func _ready() -> void:
	theme = U.THEME
	game = world.game
	for player: PlayerState in game.state.players:
		if not player.is_ai:
			_human_count += 1
	_shared = _human_count > 1
	for layer: Control in [hud, drawer, overlay]:
		add_child(layer)
		U.fill(layer)
		layer.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(tray)
	U.anchor(tray, PRESET_CENTER)
	world.board.add_child(highlights)
	game.physical_roll_requested.connect(_roll)
	tray.settled.connect(_settled)
	tray.impact.connect(func(force: float) -> void: AudioManager.play("dice", force / 6))
	game.no_moves_available.connect(func(_i: int) -> void: _notice = "Sem movimentos disponíveis")
	game.player_eliminated.connect(func(index: int, _guess: Dictionary) -> void: _eliminated = index)
	game.suggestion_announced.connect(_announce)
	game.refutation_completed.connect(_on_refuted)
	game.turn_started.connect(_turn)
	_delay = 0.65


func _turn(_index: int, _actions: Dictionary) -> void:
	_hide_private()
	_notice = ""
	_suggestion = ""


func _hide_private() -> void:
	viewer = -1
	_hand = false
	_notes_visible = false
	U.clear(hud)
	U.clear(drawer)
	U.clear(overlay)
	_close = Callable()
	locked = false


func _announce(record: SuggestionRecord) -> void:
	var names: PackedStringArray = []
	for id: StringName in record.ids():
		names.append(AssetRegistry.cards[id].display_name)
	_suggestion = "Palpite de %s   •   %s" % [game.state.active().name, " + ".join(names)]


func _on_refuted(record: SuggestionRecord, _redacted: StringName) -> void:
	if record.refuter_index == -1:
		_notice = "Ninguém contestou o palpite!"
		AudioManager.play("sting", 0.52)
	elif game.state.active().is_ai:
		_notice = game.state.players[record.refuter_index].name + " contestou o palpite."
	else:
		_shown = game.suggestion_for(game.state.history.size() - 1, record.suggester_index)


func _roll(count: int) -> void:
	waiting = true
	_hand = false
	tray.roll(count)


func _settled(values: Array[int]) -> void:
	var total := GameRules.total(values)
	var badge := U.panel(hud, 13)
	U.anchor(badge, PRESET_CENTER, Vector2(0, 190))
	U.label(badge, "%s   •   %d %s" % [" + ".join(values), total, "passo" if total == 1 else "passos"], 23, U.GOLD, true)
	await get_tree().create_timer(0.71).timeout
	tray.hide()
	U.clear(hud)
	game.finish_roll(values)
	if game.state.phase == Phase.SELECTING_MOVE and world.transitions.active:
		await world.transitions.leave(world.animation_speed)
	waiting = false
	_refresh = true


func _process(delta: float) -> void:
	world.rig.input_enabled = not (locked or waiting or world.busy or _finished or world.transitions.active)
	if locked or waiting or world.busy or _finished:
		return
	if _refresh:
		_refresh = false
		_dispatch()
		return
	if _is_ai():
		_delay -= delta
		if _delay <= 0:
			_execute(game.step_ai)


func _is_ai() -> bool:
	var state := game.state
	if state.phase == Phase.REFUTATION_WAITING:
		return state.players[state.pending.refuter_index].is_ai
	return state.active().is_ai


func _execute(action: Callable) -> void:
	if waiting or world.busy or _finished:
		return
	U.clear(overlay)
	U.clear(drawer)
	U.clear(hud)
	_notes_visible = false
	locked = false
	_close = Callable()
	highlights.clear()
	_hand = false
	if not action.call():
		_notice = "Ação indisponível neste momento."
	_refresh = true


func _dispatch() -> void:
	var state := game.state
	if _eliminated >= 0:
		var out := state.players[_eliminated]
		_eliminated = -1
		_dialog()
		var body := U.modal(overlay, "Acusação incorreta", 580)
		U.label(U.panel(body, 12, U.RED), "ELIMINADO   •   " + out.name, 24, U.CREAM, true)
		U.label(body, "Você continua contestando os palpites dos demais.")
		U.button(body, "Continuar", _resume, U.GOLD)
		AudioManager.play("stamp")
		return
	if state.phase == Phase.GAME_OVER:
		_ending()
		return
	if _shown:
		_curtain(state.current_index, _reveal)
		return
	if state.phase == Phase.REFUTATION_WAITING and not _is_ai():
		_curtain(state.pending.refuter_index, _choose_refutation)
		return
	if _is_ai():
		_hide_private()
		_delay = (0.98 if state.phase in [Phase.TURN_START, Phase.SUGGESTION_PHASE, Phase.ACCUSATION_PHASE] else 0.42) / settings.get_value("ai", 1.0)
	elif _shared and viewer != state.current_index:
		_curtain(state.current_index, _resume)
		return
	else:
		viewer = state.current_index
	if state.phase == Phase.SELECTING_MOVE:
		highlights.display(game.movement_targets(), world.rig.camera)
	_draw_hud()
	if state.phase == Phase.SUGGESTION_PHASE and not _is_ai():
		_guess(false)


func _dialog(close := Callable()) -> void:
	locked = true
	_close = close
	U.clear(overlay)
	U.clear(drawer)
	_notes_visible = false


func _resume() -> void:
	U.clear(overlay)
	locked = false
	_close = Callable()
	_refresh = true


func _dismiss() -> void:
	AudioManager.accusation(false)
	U.clear(overlay)
	locked = false
	_close = Callable()


func _curtain(index: int, next: Callable) -> void:
	_hide_private()
	_dialog()
	var curtain := PrivacyCurtain.new()
	overlay.add_child(curtain)
	curtain.cover(game.state.players[index], func() -> void:
		U.clear(overlay)
		viewer = index
		next.call())


func _choose_refutation() -> void:
	var dialog := RefutationModal.new()
	overlay.add_child(dialog)
	dialog.choose(game.state.pending.for_player(), game.matching_cards(viewer), _refute)


func _refute(id: StringName) -> void:
	var index := viewer
	_hide_private()
	_execute(game.refute.bind(index, id))


func _reveal() -> void:
	var dialog := RefutationModal.new()
	overlay.add_child(dialog)
	dialog.reveal(_shown, game.state.players[_shown.refuter_index].name, _resume)
	_shown = null


func _draw_hud() -> void:
	U.clear(hud)
	var state := game.state
	var player := state.active()
	var plate := U.panel(hud, 12, Color("#141d2df5"))
	U.anchor(plate, PRESET_TOP_LEFT, Vector2(20, 19))
	var row := U.box(plate, true)
	var badge := U.panel(row, 3, AssetRegistry.cards[player.suspect_id].accent_color)
	U.portrait(badge, player.suspect_id, 65)
	var info := U.box(row, false, 3)
	U.label(info, player.name, 20, U.GOLD, true)
	U.label(info, "Turno %d  ·  %s  ·  %s" % [state.turn_number, "IA" if player.is_ai else "Humano", PHASES[state.phase]], 15)
	var nav := U.box(hud, true, 7)
	U.anchor(nav, PRESET_TOP_RIGHT, Vector2(-20, 19))
	if world.transitions.active:
		U.label(nav, AssetRegistry.cards[state.room()].display_name, 21, U.GOLD, true)
	else:
		U.button(nav, "Vista", _camera)
	U.button(nav, "Histórico", _history)
	if viewer == state.current_index and not player.is_ai:
		U.button(nav, "Bloco", _notes)
	U.button(nav, "Pausa", _pause)
	var lower := U.box(hud, false, 9)
	lower.alignment = BoxContainer.ALIGNMENT_CENTER
	U.anchor(lower, PRESET_CENTER_BOTTOM, Vector2(0, -16))
	if not _suggestion.is_empty():
		U.label(U.panel(lower, 9, U.BLUE), _suggestion, 19, U.CREAM)
	if not _notice.is_empty():
		var banner := U.panel(lower, 8, U.BLUE)
		U.label(banner, _notice, 18, U.GOLD)
	if state.phase == Phase.SELECTING_MOVE:
		var message := U.panel(lower, 9, U.BLUE)
		_distance = U.label(message, _move_hint(0), 18, U.GOLD)
		if not _is_ai():
			var entries: Dictionary = highlights.routes.room_entries
			if not entries.is_empty():
				var destinations := U.box(lower, true, 6)
				destinations.alignment = BoxContainer.ALIGNMENT_CENTER
				for id: StringName in entries:
					var button := U.button(destinations, "Entrar  ·  " + AssetRegistry.cards[id].display_name, _execute.bind(game.move_to.bind(id)), U.JADE)
					button.mouse_entered.connect(_room_path.bind(id))
	if state.phase == Phase.REFUTATION_WAITING:
		var who := state.players[state.pending.refuter_index]
		U.label(U.panel(lower, 8), who.name + " está contestando…", 18, U.GOLD)
	if _is_ai():
		if state.phase == Phase.SUGGESTION_PHASE:
			U.label(U.panel(lower, 9), "Investigando " + AssetRegistry.cards[state.room()].display_name, 18)
		return
	if _hand:
		var fan := CardHandFan.new()
		lower.add_child(fan)
		fan.size_flags_horizontal = SIZE_SHRINK_CENTER
		fan.selected.connect(_zoom)
		fan.deal(player.hand)
	var bar := U.box(U.panel(lower, 10), true, 8)
	bar.alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(bar, "Ocultar cartas" if _hand else "Ver minhas cartas", _toggle_hand)
	var actions := game.available_actions()
	if actions.can_roll:
		U.button(bar, "Jogar dados" if state.config.dice_count == 2 else "Jogar dado", _execute.bind(game.roll_dice), U.GOLD)
	if actions.can_secret_passage:
		var room := AssetRegistry.board.rooms[state.room()]
		U.button(bar, "Passagem  →  " + AssetRegistry.cards[actions.secret_target].display_name,
				_execute.bind(game.use_secret_passage), U.TEAL if room.passage_pair == &"B" else U.GOLD)
	if actions.can_stay_suggest:
		U.button(bar, "Palpitar aqui", _execute.bind(game.stay_if_summoned), U.JADE)
	if state.phase == Phase.SUGGESTION_PHASE:
		U.button(bar, "Palpitar aqui", _guess.bind(false), U.GOLD)
		U.button(bar, "Passar", _execute.bind(game.skip_suggestion))
	if actions.can_accuse:
		U.button(bar, "Acusar!", _guess.bind(true), U.RED)
	if state.phase == Phase.ACCUSATION_PHASE or (actions.doors_blocked and state.phase == Phase.TURN_START):
		U.button(bar, "Encerrar turno", _execute.bind(game.end_turn), U.JADE)


func _room_path(id: StringName) -> void:
	if highlights.visible and is_instance_valid(_distance):
		_distance.text = _move_hint(highlights.preview(id))


func _move_hint(length: int) -> String:
	var total := GameRules.total(game.state.dice)
	if length > 0:
		return "Caminho de %d passos   •   Limite de %d" % [length, total]
	var unit := "passo" if total == 1 else "passos"
	var hint := "Escolha uma casa dourada"
	if not highlights.routes.get("room_entries", {}).is_empty():
		hint += " ou entre em um local"
	return "%d %s   •   %s" % [total, unit, hint]


func _camera() -> void:
	world.rig.select_view(((world.rig.preset + 1) % 3) as CameraRig3D.View)


func _toggle_hand() -> void:
	_hand = not _hand
	_draw_hud()


func _zoom(id: StringName) -> void:
	_dialog(_dismiss)
	var body := U.modal(overlay, "", 480)
	U.card(body, id, 438)
	U.button(body, "Fechar", _dismiss)


func _guess(accuse: bool) -> void:
	AudioManager.accusation(accuse)
	_dialog(_dismiss)
	var modal := SuggestionModal.new()
	overlay.add_child(modal)
	modal.configure(game.state, accuse)
	modal.dismissed.connect(_dismiss)
	modal.submitted.connect(func(ids: Array[StringName]) -> void:
		if accuse:
			AudioManager.accusation(false)
			_execute(game.accuse.bind(ids[0], ids[1], ids[2]))
		else:
			_execute(game.suggest.bind(ids[0], ids[1])))


func _notes() -> void:
	if _notes_visible:
		_close_drawer()
		return
	if viewer != game.state.current_index or _is_ai():
		return
	_open_notes(game.state.active())


func _open_notes(player: PlayerState) -> void:
	_close_drawer()
	var panel := NotepadPanel.new()
	drawer.add_child(panel)
	panel.draw_notes(player, game.state.players, _close_drawer)
	U.anchor(panel, PRESET_CENTER_RIGHT, Vector2(-16, 0))
	_notes_visible = true


func _close_drawer() -> void:
	_notes_visible = false
	U.clear(drawer)


func _history() -> void:
	if drawer.get_child_count() and not _notes_visible:
		_close_drawer()
		return
	_close_drawer()
	var panel := U.panel(drawer, 18, Color("#162030fa"))
	U.anchor(panel, PRESET_TOP_RIGHT, Vector2(-20, 83))
	var body := U.box(panel)
	U.label(body, "Registro de investigação", 22, U.GOLD, true)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(393, 505)
	body.add_child(scroll)
	var entries := U.box(scroll)
	entries.custom_minimum_size.x = 363
	if game.state.history.is_empty():
		U.label(entries, "Nenhum palpite registrado.")
	for i: int in range(game.state.history.size() - 1, -1, -1):
		var record := game.suggestion_for(i)
		var names: PackedStringArray = []
		for id: StringName in record.ids():
			names.append(AssetRegistry.cards[id].display_name)
		U.label(entries, "%d   ·   %s" % [record.turn_number, game.state.players[record.suggester_index].name], 17, U.GOLD)
		U.label(entries, "  •  ".join(names), 16).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		for index: int in record.passed_player_indices:
			U.label(entries, game.state.players[index].name + " passou", 15)
		var result := "Ninguém contestou" if record.refuter_index < 0 else game.state.players[record.refuter_index].name + " contestou"
		U.label(entries, result, 16, U.TEAL)
		entries.add_child(HSeparator.new())
	U.button(body, "Fechar", _close_drawer)


func _pause() -> void:
	_dialog(_dismiss)
	var body := U.modal(overlay, "Investigação pausada", 474)
	U.button(body, "Retomar", _dismiss, U.GOLD)
	U.button(body, "Configurações", _preferences)
	U.button(body, "Salvar e voltar ao menu", _save)
	U.button(body, "Sair sem salvar", menu_requested.emit)


func _preferences() -> void:
	_dialog(_pause)
	settings.show_panel(overlay, func() -> void:
		settings.apply(world)
		_pause())


func _save() -> void:
	if ResourceSaver.save(game.snapshot(), save_path) == OK:
		menu_requested.emit()
	else:
		_dialog(_pause)
		U.button(U.modal(overlay, "Falha ao salvar"), "Voltar", _pause)


func _ending() -> void:
	_finished = true
	_hide_private()
	AudioManager.ending(game.state.winner_index >= 0)
	await RevealEnding.present(world)
	var state := game.state
	var top := U.panel(hud, 14, U.BLUE)
	U.anchor(top, PRESET_CENTER_TOP, Vector2(0, 24))
	var result := "O crime ficou sem solução…" if state.winner_index < 0 else "Vitória de " + state.players[state.winner_index].name
	var turns := "1 turno" if state.turn_number == 1 else "%d turnos" % state.turn_number
	U.label(top, result + "   •   " + turns, 29, U.GOLD, true)
	var bottom := U.box(U.panel(hud, 15), false)
	U.anchor(bottom.get_parent(), PRESET_CENTER_BOTTOM, Vector2(0, -27))
	var truth := state.envelope
	U.label(bottom, "%s   •   %s   •   %s" % [AssetRegistry.cards[truth.suspect].display_name,
			AssetRegistry.cards[truth.weapon].display_name, AssetRegistry.cards[truth.room].display_name], 21)
	var row := U.box(bottom, true)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	if _human_count > 0:
		U.button(row, "Ver bloco final", _final_notes)
	U.button(row, "Nova partida", restart_requested.emit, U.GOLD)
	U.button(row, "Menu", menu_requested.emit)


func _final_notes() -> void:
	_close_drawer()
	U.clear(overlay)
	var body := U.modal(overlay, "Escolha seu bloco")
	for player: PlayerState in game.state.players:
		if not player.is_ai:
			U.button(body, player.name, _final_cover.bind(player))
	U.button(body, "Voltar", U.clear.bind(overlay))


func _final_cover(player: PlayerState) -> void:
	U.clear(overlay)
	var curtain := PrivacyCurtain.new()
	overlay.add_child(curtain)
	curtain.cover(player, func() -> void:
		U.clear(overlay)
		_open_notes(player))


func _unhandled_input(event: InputEvent) -> void:
	if waiting or world.busy or _finished:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if locked:
				if _close.is_valid():
					_close.call()
			elif drawer.get_child_count():
				_close_drawer()
			else:
				_pause()
		elif not locked and event.keycode == KEY_B:
			_notes()
		elif not locked and event.keycode == KEY_SPACE and not _is_ai() and game.available_actions().can_roll:
			_execute(game.roll_dice)
	if locked or _is_ai() or game.state.phase != Phase.SELECTING_MOVE:
		return
	if event is InputEventMouseMotion and is_instance_valid(_distance):
		_distance.text = _move_hint(highlights.hover(event.position))
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var target: Variant = highlights.pick(event.position)
		if target != null:
			_execute(game.move_to.bind(target))
