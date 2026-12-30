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
var _eliminated_self := -1
var _abandoned := false
var _notice := ""
var _suggestion := ""
var _hand := false
var _distance: Label
var _finished := false
var _notes_visible := false
var _human_count := 0
var _watch_hand: Node2D = null
var _watch_timer := 0.0


func _ready() -> void:
	theme = U.THEME
	game = world.game
	for player: PlayerState in game.state.players:
		if not player.is_ai:
			_human_count += 1
	_shared = _human_count > 1 and not game.is_remote()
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
	game.player_eliminated.connect(func(index: int, guess: Dictionary) -> void:
		_eliminated = index
		_abandoned = guess.get("abandoned", false))
	game.suggestion_announced.connect(_announce)
	game.refutation_completed.connect(_on_refuted)
	game.turn_started.connect(_turn)
	if game.is_remote():
		game.dice_rolled.connect(_remote_dice)
		game.remote_changed.connect(func() -> void: _refresh = true)
		game.remote_notice.connect(func(text: String) -> void:
			_notice = text
			_refresh = true)
		game.player_connection_changed.connect(_connection_changed)
		game.remote.gate = func() -> bool:
			return not (waiting or world.busy or _finished)
	_delay = 0.65


func _turn(_index: int, _actions: Dictionary) -> void:
	_hide_private()
	_notice = ""
	_suggestion = ""


func _hide_private() -> void:
	viewer = -1
	_hand = false
	_notes_visible = false
	_watch_hand = null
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
	elif game.is_remote():
		if record.suggester_index == game.remote.my_index:
			_shown = game.suggestion_for(game.state.history.size() - 1, record.suggester_index)
		else:
			_notice = game.state.players[record.refuter_index].name + " contestou o palpite."
	elif game.state.active().is_ai:
		_notice = game.state.players[record.refuter_index].name + " contestou o palpite."
	else:
		_shown = game.suggestion_for(game.state.history.size() - 1, record.suggester_index)


# Online, a interface só se redesenha quando a resposta do servidor e os eventos dela já foram aplicados.
# Sem isso o HUD lia a fase antiga (ex.: SUGGESTION_PHASE) e reabria a janela de palpite já enviado.
func _remote_settling() -> bool:
	return game.is_remote() and (game.remote.awaiting or game.remote.pending_events() > 0)
func _my_turn() -> bool:
	return game.is_local_turn()
func _connection_changed(index: int, connected: bool) -> void:
	var who := game.state.players[index].name
	_notice = "%s voltou à partida." % who if connected else "%s perdeu a conexão." % who
func _remote_dice(index: int, values: Array[int], total: int) -> void:
	# O servidor já rolou os dados. Mostramos o resultado a todos os jogadores.
	waiting = true
	_hand = false
	U.clear(hud)
	var badge := U.ornate_panel(hud, 14, Color("#241710f7"), 20.0)
	U.anchor(badge, PRESET_CENTER, Vector2(0, 192))
	var row := U.box(badge, true, 12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(row, U.sprite("dice_pair"), Vector2(46, 36))
	var who := game.state.players[index].name
	U.label(row, "%s   •   %s   •   %d %s" % [who, " + ".join(values), total, "passo" if total == 1 else "passos"],
			24, U.BRASS_LIGHT, true)
	AudioManager.play("dice", 0.6)
	await get_tree().create_timer(1.6 if not world.reduce_motion else 0.8).timeout
	U.clear(hud)
	if game.state.phase == Phase.SELECTING_MOVE and _my_turn() and world.transitions.active:
		await world.transitions.leave(world.animation_speed)
	waiting = false
	_refresh = true
func _roll(count: int) -> void:
	waiting = true
	_hand = false
	tray.roll(count)


func _settled(values: Array[int]) -> void:
	var total := GameRules.total(values)
	var badge := U.ornate_panel(hud, 14, Color("#241710f7"), 20.0)
	U.anchor(badge, PRESET_CENTER, Vector2(0, 192))
	var row := U.box(badge, true, 12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(row, U.sprite("dice_pair"), Vector2(46, 36))
	U.label(row, "%s   •   %d %s" % [" + ".join(values), total, "passo" if total == 1 else "passos"], 24, U.BRASS_LIGHT, true)
	await get_tree().create_timer(0.71).timeout
	tray.hide()
	_watch_hand = null
	U.clear(hud)
	game.finish_roll(values)
	if game.state.phase == Phase.SELECTING_MOVE and world.transitions.active:
		await world.transitions.leave(world.animation_speed)
	waiting = false
	_refresh = true


func _process(delta: float) -> void:
	if is_instance_valid(_watch_hand):
		_watch_timer += delta
		_watch_hand.rotation = floorf(_watch_timer) * (TAU / 60.0)
	world.rig.input_enabled = not (locked or waiting or world.busy or _finished or world.transitions.active)
	if locked or waiting or world.busy or _finished or _remote_settling():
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
		return state.pending.refuter_index >= 0 and state.players[state.pending.refuter_index].is_ai
	return state.active().is_ai


func _execute(action: Callable) -> void:
	if waiting or world.busy or _finished:
		return
	U.clear(overlay)
	U.clear(drawer)
	U.clear(hud)
	_watch_hand = null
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
		_eliminated_self = _eliminated
		_eliminated = -1
		_dialog()
		var body := U.modal(overlay, "Jogador saiu da partida" if _abandoned else "Acusação incorreta", 590)
		var stamp_row := U.box(body, true, 12)
		stamp_row.alignment = BoxContainer.ALIGNMENT_CENTER
		U.picture(stamp_row, U.sprite("icon_wax_seal"), Vector2(46, 46))
		U.label(U.panel(stamp_row, 12, U.RED), "ELIMINADO   •   " + out.name, 22, U.CREAM, true)
		if game.is_remote() and _eliminated_self != game.remote.my_index:
			U.label(body, "%s não participa mais das acusações." % out.name)
		else:
			U.label(body, "Você continua contestando os palpites dos demais.")
		U.button(body, "Continuar", _resume, U.GOLD)
		AudioManager.play("stamp")
		return
	if state.phase == Phase.GAME_OVER:
		_ending()
		return
	if _shown:
		if game.is_remote():
			_hide_private()
			_dialog()
			viewer = game.remote.my_index
			_reveal()
		else:
			_curtain(state.current_index, _reveal)
		return
	if state.phase == Phase.REFUTATION_WAITING and not _is_ai():
		if not game.is_remote():
			_curtain(state.pending.refuter_index, _choose_refutation)
			return
		if state.pending.refuter_index == game.remote.my_index:
			_hide_private()
			_dialog()
			viewer = game.remote.my_index
			_choose_refutation()
			return
	if _is_ai():
		_hide_private()
		_delay = (0.98 if state.phase in [Phase.TURN_START, Phase.SUGGESTION_PHASE, Phase.ACCUSATION_PHASE] else 0.42) / settings.get_value("ai", 1.0)
	elif _shared and viewer != state.current_index:
		_curtain(state.current_index, _resume)
		return
	elif game.is_remote():
		viewer = game.remote.my_index
	else:
		viewer = state.current_index
	if state.phase == Phase.SELECTING_MOVE and _my_turn():
		highlights.display(game.movement_targets(), world.rig.camera)
	elif game.is_remote():
		highlights.clear()
	_draw_hud()
	if state.phase == Phase.SUGGESTION_PHASE and not _is_ai() and _my_turn():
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


func _build_turn_banner(state: MatchState, player: PlayerState) -> void:
	# Concept-matched top-left banner: circular brass portrait + parchment scroll + pocket watch.
	var banner := Control.new()
	banner.mouse_filter = MOUSE_FILTER_IGNORE
	hud.add_child(banner)
	U.anchor(banner, PRESET_TOP_LEFT, Vector2(18, 16))

	var scroll := PanelContainer.new()
	var s := U.style_box(U.PARCHMENT, U.BRASS, 2, 6, Color(0, 0, 0, 0.50), 8, 22, 8)
	s.content_margin_left = 48
	s.content_margin_right = 44
	s.border_width_top = 3
	s.border_width_bottom = 3
	scroll.add_theme_stylebox_override("panel", s)
	scroll.draw.connect(func() -> void:
		var r := Rect2(Vector2(3, 4), scroll.size - Vector2(6, 8))
		scroll.draw_rect(r, Color(U.BRASS_DARK.r, U.BRASS_DARK.g, U.BRASS_DARK.b, 0.55), false, 1.0)
		var r2 := Rect2(Vector2(6, 7), scroll.size - Vector2(12, 14))
		scroll.draw_rect(r2, Color(U.BRASS_DARK.r, U.BRASS_DARK.g, U.BRASS_DARK.b, 0.28), false, 1.0))
	banner.add_child(scroll)
	scroll.position = Vector2(46, 13)
	var info := U.box(scroll, false, 1)
	var title := U.label(info, "TURNO: %s" % player.name.to_upper(), 20, U.INK, true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var subtitle := U.label(info, "Turno %d  ·  %s  ·  %s" % [state.turn_number, "IA" if player.is_ai else "Humano", PHASES[state.phase]], 13, U.SEPIA)
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT

	var min_w := maxf(scroll.get_combined_minimum_size().x, 260.0)
	var min_h := maxf(scroll.get_combined_minimum_size().y, 60.0)
	scroll.size = Vector2(min_w, min_h)

	# Small top/bottom brass scroll accents along the parchment ribbon.
	var top_orn := U.picture(banner, U.sprite("divider_top"), Vector2(118, 20))
	top_orn.size = Vector2(118, 20)
	top_orn.position = Vector2(46 + (min_w - 118) * 0.5, -2)
	var bot_orn := U.picture(banner, U.sprite("divider_bottom"), Vector2(118, 20))
	bot_orn.size = Vector2(118, 20)
	bot_orn.position = Vector2(46 + (min_w - 118) * 0.5, 13 + min_h - 6)

	# Circular antique brass suspect portrait overlapping the left end.
	var portrait := U.round_portrait(banner, player.suspect_id, 84.0, AssetRegistry.cards[player.suspect_id].accent_color)
	portrait.position = Vector2(0, 1)

	# Brass pocket watch overlapping the right end with a subtly ticking second hand.
	var watch_size := Vector2(74, 94)
	var watch := U.picture(banner, U.sprite("pocket_watch"), watch_size)
	watch.size = watch_size
	watch.position = Vector2(46 + min_w - 30, -13)
	var hand := Node2D.new()
	hand.position = watch.position + Vector2(35, 56)
	hand.draw.connect(func() -> void:
		hand.draw_line(Vector2(0, 4), Vector2(0, -19), Color("#3b1e10"), 1.6, true)
		hand.draw_circle(Vector2.ZERO, 2.2, Color("#6e4c1e"), true, -1, true))
	banner.add_child(hand)
	_watch_hand = hand
	banner.custom_minimum_size = Vector2(46 + min_w + 48, 92)
	banner.size = banner.custom_minimum_size


func _build_map_coins(actions: Dictionary) -> void:
	# Circular brushed-brass camera & zoom medallions matching ui.png / ui_conceitual.jpeg.
	var cluster := U.box(hud, false, 8)
	U.anchor(cluster, PRESET_BOTTOM_RIGHT, Vector2(-18, -18))
	var zoom_row := U.box(cluster, true, 8)
	zoom_row.alignment = BoxContainer.ALIGNMENT_END
	U.coin_button(zoom_row, "coin_zoom_in", "Aproximar câmera", func() -> void: world.rig.zoom_step(0.84), 52.0)
	U.coin_button(zoom_row, "coin_zoom_out", "Afastar câmera", func() -> void: world.rig.zoom_step(1.18), 52.0)
	var extra_row := U.box(cluster, true, 8)
	extra_row.alignment = BoxContainer.ALIGNMENT_END
	if actions.get("can_secret_passage", false) and _my_turn():
		var target_name := AssetRegistry.cards[actions.secret_target].display_name
		U.coin_button(extra_row, "coin_passage", "Passagem secreta → " + target_name,
				_execute.bind(game.use_secret_passage), 56.0)
	if not world.transitions.active:
		U.coin_button(extra_row, "coin_camera", "Alternar vista da câmera", _camera, 52.0)


func _draw_hud() -> void:
	_watch_hand = null
	U.clear(hud)
	var state := game.state
	var player := state.active()
	var actions := game.available_actions()
	_build_turn_banner(state, player)

	# Top-right dark walnut & brass system buttons with matching icons.
	var nav := U.box(hud, true, 8)
	U.anchor(nav, PRESET_TOP_RIGHT, Vector2(-18, 22))
	if world.transitions.active:
		var room_badge := U.brass_plaque(nav, AssetRegistry.cards[state.room()].display_name, 18, 20, 7)
		room_badge.size_flags_vertical = SIZE_SHRINK_CENTER
	else:
		U.button(nav, "Vista", _camera, U.WALNUT, CaseIcons.texture(CaseIcons.Kind.EYE, 32, U.BRASS_LIGHT), 22)
	U.button(nav, "Histórico", _history, U.WALNUT, U.sprite("icon_dossier"), 22)
	if game.is_remote() or (viewer == state.current_index and not player.is_ai):
		U.button(nav, "Bloco", _notes, U.WALNUT, U.sprite("icon_notepad"), 22)
	U.button(nav, "Pausa", _pause, U.WALNUT, CaseIcons.texture(CaseIcons.Kind.PAUSE, 28, U.BRASS_LIGHT), 18)

	# Bottom-right circular brass map controls.
	_build_map_coins(actions)

	# Bottom-center notifications, hand tray, and primary action bar.
	var lower := U.box(hud, false, 8)
	lower.alignment = BoxContainer.ALIGNMENT_CENTER
	U.anchor(lower, PRESET_CENTER_BOTTOM, Vector2(0, -16))
	if not _suggestion.is_empty():
		var sug_panel := U.panel(lower, 9, Color("#1a2433f2"))
		sug_panel.size_flags_horizontal = SIZE_SHRINK_CENTER
		U.label(sug_panel, _suggestion, 17, U.CREAM)
	if not _notice.is_empty():
		var banner := U.panel(lower, 8, Color("#1f2836f2"))
		banner.size_flags_horizontal = SIZE_SHRINK_CENTER
		U.label(banner, _notice, 17, U.BRASS_LIGHT)
	if state.phase == Phase.SELECTING_MOVE:
		var message := U.panel(lower, 9, Color("#162130f4"))
		message.size_flags_horizontal = SIZE_SHRINK_CENTER
		_distance = U.label(message, _move_hint(0), 17, U.BRASS_LIGHT)
		if _my_turn():
			var entries: Dictionary = highlights.routes.room_entries
			if not entries.is_empty():
				var destinations := U.box(lower, true, 6)
				destinations.alignment = BoxContainer.ALIGNMENT_CENTER
				for id: StringName in entries:
					var btn := U.button(destinations, "Entrar  ·  " + AssetRegistry.cards[id].display_name,
							_execute.bind(game.move_to.bind(id)), U.JADE)
					btn.mouse_entered.connect(_room_path.bind(id))
	if state.phase == Phase.REFUTATION_WAITING and state.pending.refuter_index >= 0:
		var who := state.players[state.pending.refuter_index]
		var wait_panel := U.panel(lower, 8, Color("#1a2433f4"))
		wait_panel.size_flags_horizontal = SIZE_SHRINK_CENTER
		U.label(wait_panel, who.name + " está contestando…", 17, U.BRASS_LIGHT)
	if _is_ai():
		if state.phase == Phase.SUGGESTION_PHASE:
			var ai_panel := U.panel(lower, 9, Color("#1a2433f4"))
			ai_panel.size_flags_horizontal = SIZE_SHRINK_CENTER
			U.label(ai_panel, "Investigando " + AssetRegistry.cards[state.room()].display_name, 17)
		return
	if _hand:
		# Walnut-and-brass player card rack inspired by "HUD DE CARTAS DO JOGADOR".
		var tray_wrap := U.box(lower, false, 0)
		tray_wrap.size_flags_horizontal = SIZE_SHRINK_CENTER
		var rack := U.ornate_panel(tray_wrap, 14, Color("#2a1910eb"), 20.0, U.BRASS)
		var fan := CardHandFan.new()
		rack.add_child(fan)
		fan.size_flags_horizontal = SIZE_SHRINK_CENTER
		fan.selected.connect(_zoom)
		fan.deal(game.local_player().hand)
		var nameplate := U.brass_plaque(tray_wrap, "MINHAS CARTAS", 13, 18, 3)
		nameplate.size_flags_horizontal = SIZE_SHRINK_CENTER
	var bar_frame := U.ornate_panel(lower, 10, Color("#25170ef5"), 18.0, U.BRASS)
	bar_frame.size_flags_horizontal = SIZE_SHRINK_CENTER
	var bar := U.box(bar_frame, true, 10)
	bar.alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(bar, "Ocultar cartas" if _hand else "Ver minhas cartas", _toggle_hand,
			U.WALNUT, CaseIcons.texture(CaseIcons.Kind.CARDS, 36, U.BRASS_LIGHT), 26)
	if game.is_remote() and not _my_turn():
		return
	if actions.can_roll:
		U.button(bar, "Jogar dados" if state.config.dice_count == 2 else "Jogar dado",
				_execute.bind(game.roll_dice), U.GOLD, U.sprite("dice_pair"), 30)
	if actions.can_secret_passage:
		var room := AssetRegistry.board.rooms[state.room()]
		U.button(bar, "Passagem  →  " + AssetRegistry.cards[actions.secret_target].display_name,
				_execute.bind(game.use_secret_passage), U.TEAL if room.passage_pair == &"B" else U.JADE,
				U.sprite("coin_passage"), 24)
	if actions.can_stay_suggest:
		U.button(bar, "Palpitar aqui", _execute.bind(game.stay_if_summoned), U.JADE,
				U.sprite("icon_magnifier"), 22)
	if state.phase == Phase.SUGGESTION_PHASE:
		U.button(bar, "Palpitar aqui", _guess.bind(false), U.GOLD, U.sprite("icon_magnifier"), 22)
		U.button(bar, "Passar", _execute.bind(game.skip_suggestion), U.WALNUT)
	if actions.can_accuse:
		U.button(bar, "Acusar!", _guess.bind(true), U.RED,
				CaseIcons.texture(CaseIcons.Kind.GAVEL, 36, Color("#f2d07e")), 26)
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
	if game.is_remote():
		_open_notes(game.local_player())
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
	var panel := U.ornate_panel(drawer, 18, Color("#22160ff7"), 22.0)
	U.anchor(panel, PRESET_TOP_RIGHT, Vector2(-18, 86))
	var body := U.box(panel, false, 10)
	var head := U.box(body, true, 8)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(head, U.sprite("icon_dossier"), Vector2(28, 28))
	U.label(head, "Registro de investigação", 21, U.BRASS_LIGHT, true)
	U.divider(body, false, 260.0, 20.0)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(393, 490)
	body.add_child(scroll)
	var entries := U.box(scroll, false, 8)
	entries.custom_minimum_size.x = 363
	if game.state.history.is_empty():
		U.label(entries, "Nenhum palpite registrado.", 16, U.CREAM)
	for i: int in range(game.state.history.size() - 1, -1, -1):
		var record := game.suggestion_for(i)
		var names: PackedStringArray = []
		for id: StringName in record.ids():
			names.append(AssetRegistry.cards[id].display_name)
		U.label(entries, "%d   ·   %s" % [record.turn_number, game.state.players[record.suggester_index].name], 16, U.BRASS_LIGHT, true)
		var items := U.label(entries, "  •  ".join(names), 15, U.CREAM)
		items.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		for index: int in record.passed_player_indices:
			U.label(entries, game.state.players[index].name + " passou", 14, Color("#c9b99c"))
		var result := "Ninguém contestou" if record.refuter_index < 0 else game.state.players[record.refuter_index].name + " contestou"
		U.label(entries, result, 15, U.TEAL)
		entries.add_child(HSeparator.new())
	U.button(body, "Fechar", _close_drawer, U.WALNUT)


func _pause() -> void:
	_dialog(_dismiss)
	var body := U.modal(overlay, "Investigação pausada", 480)
	U.button(body, "Retomar", _dismiss, U.GOLD)
	U.button(body, "Configurações", _preferences, U.WALNUT)
	if game.is_remote():
		U.button(body, "Abandonar a partida", menu_requested.emit, U.RED)
		return
	U.button(body, "Salvar e voltar ao menu", _save, U.WALNUT)
	U.button(body, "Sair sem salvar", menu_requested.emit, U.RED)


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
	var top := U.ornate_panel(hud, 16, Color("#241710f5"), 22.0)
	U.anchor(top, PRESET_CENTER_TOP, Vector2(0, 24))
	var top_row := U.box(top, true, 12)
	top_row.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(top_row, U.sprite("icon_wax_seal" if state.winner_index >= 0 else "icon_skull"), Vector2(36, 36))
	var result := "O crime ficou sem solução…" if state.winner_index < 0 else "Vitória de " + state.players[state.winner_index].name
	var turns := "1 turno" if state.turn_number == 1 else "%d turnos" % state.turn_number
	U.label(top_row, result + "   •   " + turns, 27, U.BRASS_LIGHT, true)
	var bottom_frame := U.ornate_panel(hud, 18, Color("#241710f5"), 22.0)
	U.anchor(bottom_frame, PRESET_CENTER_BOTTOM, Vector2(0, -24))
	var bottom := U.box(bottom_frame, false, 10)
	var truth := state.envelope
	U.label(bottom, "%s   •   %s   •   %s" % [AssetRegistry.cards[truth.suspect].display_name,
			AssetRegistry.cards[truth.weapon].display_name, AssetRegistry.cards[truth.room].display_name], 20, U.CREAM, true)
	var row := U.box(bottom, true, 10)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	if _human_count > 0:
		U.button(row, "Ver bloco final", _final_notes, U.WALNUT, U.sprite("icon_notepad"), 22)
	U.button(row, "Voltar à sala" if game.is_remote() else "Nova partida", restart_requested.emit, U.GOLD)
	U.button(row, "Menu", menu_requested.emit, U.WALNUT)


func _final_notes() -> void:
	_close_drawer()
	U.clear(overlay)
	if game.is_remote():
		_open_notes(game.local_player())
		return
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
		elif not locked and event.keycode == KEY_SPACE and _my_turn() and game.available_actions().can_roll:
			_execute(game.roll_dice)
	if locked or not _my_turn() or game.state.phase != Phase.SELECTING_MOVE:
		return
	if event is InputEventMouseMotion and is_instance_valid(_distance):
		_distance.text = _move_hint(highlights.hover(event.position))
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var target: Variant = highlights.pick(event.position)
		if target != null:
			_execute(game.move_to.bind(target))
