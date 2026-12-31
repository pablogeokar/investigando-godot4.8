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
var _note_owner: PlayerState
var _tap_start := Vector2.INF
var _tap_id := -1
var _human_count := 0
var _watch_hand: Node2D = null
var _watch_timer := 0.0
var _pending_move: Variant = null
var _lower_bar: Control = null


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
	_fit_tray()
	world.board.add_child(highlights)
	highlights.exit_previewed.connect(world.preview_exit)
	get_viewport().size_changed.connect(_on_viewport_resized, CONNECT_DEFERRED)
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
		if game.state.pending:
			_announce(game.state.pending)
		elif game.state.phase == Phase.ACCUSATION_PHASE and not game.state.history.is_empty():
			# A carta pode ter chegado enquanto o aplicativo estava suspenso.
			var last: SuggestionRecord = game.state.history.back()
			if last.turn_number == game.state.turn_number and last.suggester_index == game.remote.my_index \
					and last.shown_card_id != &"":
				_shown = last.for_player(game.remote.my_index)
		game.dice_rolled.connect(_remote_dice)
		game.remote_changed.connect(func() -> void: _refresh = true)
		game.remote_notice.connect(func(text: String) -> void:
			_notice = text
			_refresh = true)
		game.player_connection_changed.connect(_connection_changed)
		game.remote.gate = func() -> bool:
			return not (waiting or world.busy or _finished)
	_delay = 0.65


func _on_viewport_resized() -> void:
	_fit_tray()
	if not is_inside_tree() or waiting or world.busy:
		return
	if _finished and hud.get_child_count() > 0:
		_draw_result()
	elif hud.get_child_count() > 0:
		_draw_hud()
	if _notes_visible and drawer.get_child_count() > 0:
		var notes := drawer.get_child(0) as NotepadPanel
		var highlight := notes.highlight_open.button_pressed
		_open_notes(_note_owner)
		notes = drawer.get_child(0) as NotepadPanel
		notes.highlight_open.button_pressed = highlight
	elif drawer.get_child_count() > 0:
		_close_drawer()
		_history()


func _fit_tray() -> void:
	if not is_instance_valid(tray):
		return
	var vp := U.viewport_size(self)
	var compact := U.is_compact(self)
	var w := 524.0
	var h := 358.0
	if compact:
		var max_w := vp.x * 0.90
		var max_h := vp.y * 0.56
		var scale := minf(max_w / w, max_h / h)
		w *= minf(scale, 1.0)
		h *= minf(scale, 1.0)
	tray.custom_minimum_size = Vector2(w, h)
	tray.size = Vector2(w, h)
	tray.set_anchors_preset(PRESET_CENTER)
	tray.offset_left = -w * 0.5
	tray.offset_right = w * 0.5
	tray.offset_top = -h * 0.5
	tray.offset_bottom = h * 0.5


func _turn(_index: int, _actions: Dictionary) -> void:
	_hide_private()
	highlights.clear()
	_tap_id = -1
	_notice = ""
	_suggestion = ""
	_pending_move = null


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
	# A contestação pode ter sido resolvida pelo servidor durante a suspensão.
	if game.is_remote() and record.refuter_index == game.remote.my_index and locked and viewer == record.refuter_index:
		_resume()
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
	return game.is_remote() and (game.remote.awaiting or game.remote.pending_events() > 0 \
			or NetClient.syncing() or NetClient.is_reconnecting())
func _my_turn() -> bool:
	return game.is_local_turn()
func _connection_changed(index: int, connected: bool) -> void:
	var who := game.state.players[index].name
	_notice = "%s voltou à partida." % who if connected else "%s perdeu a conexão." % who
func _remote_dice(index: int, values: Array[int], total: int) -> void:
	# O servidor já rolou os dados: a bandeja reproduz uma rolagem gravada que para nos valores recebidos.
	waiting = true
	_hand = false
	_watch_hand = null
	U.clear(hud)
	highlights.clear()
	if tray.play(values):
		await tray.settled
	_show_dice_badge(game.state.players[index].name, values, total)
	await get_tree().create_timer(0.71 if not world.reduce_motion else 0.4).timeout
	tray.hide()
	U.clear(hud)
	if game.state.phase == Phase.SELECTING_MOVE and _my_turn() and world.transitions.active:
		await world.transitions.leave(world.animation_speed)
	waiting = false
	_refresh = true
func _show_dice_badge(who: String, values: Array[int], total: int) -> void:
	var vp := U.viewport_size(self)
	var compact := U.is_compact(self)
	var badge := U.ornate_panel(hud, 10 if compact else 14, Color("#241710f7"), 14.0 if compact else 20.0)
	var max_w := vp.x - 24.0
	var row := U.box(badge, true, 8 if compact else 12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(row, U.sprite("dice_pair"), Vector2(34, 26) if compact else Vector2(46, 36))
	var prefix := "" if who.is_empty() else who + "   •   "
	var text := U.label(row, "%s%s   •   %d %s" % [prefix, " + ".join(values), total, "passo" if total == 1 else "passos"],
			17 if compact else 24, U.BRASS_LIGHT, true)
	if compact:
		badge.custom_minimum_size.x = minf(max_w, 320.0)
		text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		text.size_flags_horizontal = SIZE_EXPAND_FILL
	var y_off := minf(tray.size.y * 0.5 + 34.0, vp.y * 0.5 - U.safe_margins(self).w - 40.0) if compact else 192.0
	U.fit(badge, PRESET_CENTER, Vector2(0, y_off))
func _roll(count: int) -> void:
	waiting = true
	_hand = false
	_fit_tray()
	tray.roll(count)


func _settled(values: Array[int]) -> void:
	if game.is_remote():
		return
	var total := GameRules.total(values)
	_show_dice_badge("", values, total)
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
	_pending_move = null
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
		var stamp := U.panel(stamp_row, 10, U.RED)
		stamp.size_flags_horizontal = SIZE_EXPAND_FILL
		U.paragraph(stamp, "ELIMINADO   •   " + out.name, 17 if U.is_compact(self) else 22, U.CREAM, true)
		if game.is_remote() and _eliminated_self != game.remote.my_index:
			U.paragraph(body, "%s não participa mais das acusações." % out.name)
		else:
			U.paragraph(body, "Você continua contestando os palpites dos demais.")
		U.button(body, "Continuar", _resume, U.GOLD)
		AudioManager.play("stamp")
		return
	if state.phase == Phase.GAME_OVER:
		_ending()
		return
	if _shown:
		_private_for(_shown.suggester_index, _reveal)
		return
	if state.phase == Phase.REFUTATION_WAITING and not _is_ai():
		var refuter := state.pending.refuter_index
		if refuter >= 0 and (not game.is_remote() or refuter == game.remote.my_index):
			_private_for(refuter, _choose_refutation)
			return
	if _is_ai():
		_hide_private()
		_delay = (0.98 if state.phase in [Phase.TURN_START, Phase.SUGGESTION_PHASE, Phase.ACCUSATION_PHASE] else 0.42) / settings.get_value("ai", 1.0)
	elif _shared and viewer != state.current_index:
		_private_for(state.current_index, _resume)
		return
	elif game.is_remote():
		viewer = game.remote.my_index
	else:
		viewer = state.current_index
	if state.phase == Phase.SELECTING_MOVE and _my_turn():
		highlights.display(game.movement_targets(), world.rig.camera, world.board.pawns[state.active().suspect_id])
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


func _private_for(index: int, next: Callable) -> void:
	_hide_private()
	_dialog()
	if not _shared:
		viewer = index
		next.call()
		return
	var curtain := PrivacyCurtain.new()
	overlay.add_child(curtain)
	curtain.cover(game.state.players[index], func() -> void:
		U.clear(overlay)
		viewer = index
		next.call())


func _choose_refutation() -> void:
	var cards := game.matching_cards(viewer)
	if cards.is_empty() and game.is_remote():
		var body := U.modal(overlay, "Atualizar contestação", 480)
		U.paragraph(body, "As cartas desta contestação ainda não chegaram.")
		U.button(U.footer(body), "Sincronizar partida", NetClient.request_sync, U.GOLD)
		return
	var dialog := RefutationModal.new()
	overlay.add_child(dialog)
	dialog.choose(game.state.pending.for_player(), cards, _refute)


func _refute(id: StringName) -> void:
	var index := viewer
	_hide_private()
	_execute(game.refute.bind(index, id))


func _reveal() -> void:
	var dialog := RefutationModal.new()
	overlay.add_child(dialog)
	dialog.reveal(_shown, game.state.players[_shown.refuter_index].name, _resume)
	_shown = null


func _build_turn_banner(state: MatchState, player: PlayerState, nav_reserve := 0.0) -> void:
	var vp := U.viewport_size(self)
	var margins := U.safe_margins(self)
	var compact := U.is_compact(self)
	var narrow := vp.x - margins.x - margins.z < 770.0
	if compact:
		var banner := Control.new()
		banner.mouse_filter = MOUSE_FILTER_IGNORE
		hud.add_child(banner)
		U.anchor(banner, PRESET_TOP_LEFT, Vector2(margins.x, margins.y))
		var port_sz := 48.0 if narrow else 56.0
		var max_w := maxf(vp.x - margins.x - margins.z - nav_reserve - 8.0, 150.0)
		var scroll := PanelContainer.new()
		var s := U.style_box(U.PARCHMENT, U.BRASS, 2, 6, Color(0, 0, 0, 0.48), 6, 12, 5)
		s.content_margin_left = port_sz * 0.5 + 10.0
		s.content_margin_right = 12.0 if narrow else 18.0
		s.border_width_top = 2
		s.border_width_bottom = 2
		scroll.add_theme_stylebox_override("panel", s)
		banner.add_child(scroll)
		scroll.position = Vector2(port_sz * 0.5, 4)
		var info := U.box(scroll, false, 0)
		info.size_flags_horizontal = SIZE_EXPAND_FILL
		var name_text := player.name.to_upper() if not narrow else player.name
		var title := U.label(info, name_text if narrow else "TURNO: " + name_text, 14 if narrow else 16, U.INK, true)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		title.clip_text = true
		var phase: String = "Início" if state.phase == Phase.TURN_START else PHASES[state.phase]
		var sub := "T%d · %s" % [state.turn_number, phase] if narrow else \
				"Turno %d  ·  %s  ·  %s" % [state.turn_number, "IA" if player.is_ai else "Humano", PHASES[state.phase]]
		var subtitle := U.label(info, sub, 11 if narrow else 12, U.SEPIA)
		subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		subtitle.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		subtitle.clip_text = true
		var max_scroll_w := maxf(max_w - port_sz * 0.5, 96.0)
		# Com clip_text o tamanho mínimo dos rótulos é zero: mede o texto para a faixa abrir o necessário.
		var text_w := maxf(_text_width(title), _text_width(subtitle))
		var natural_w := text_w + s.content_margin_left + s.content_margin_right + 4.0
		var scroll_w := clampf(natural_w, minf(118.0, max_scroll_w), max_scroll_w)
		var scroll_h := maxf(scroll.get_combined_minimum_size().y, port_sz - 8.0)
		scroll.custom_minimum_size = Vector2(scroll_w, scroll_h)
		scroll.size = Vector2(scroll_w, scroll_h)
		var portrait := U.round_portrait(banner, player.suspect_id, port_sz, AssetRegistry.cards[player.suspect_id].accent_color)
		portrait.position = Vector2(0, 0)
		banner.custom_minimum_size = Vector2(port_sz * 0.5 + scroll_w, maxf(port_sz, scroll_h + 8.0))
		banner.size = banner.custom_minimum_size
		return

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

	var min_w := minf(maxf(scroll.get_combined_minimum_size().x, 260.0), vp.x - nav_reserve - 145.0)
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	subtitle.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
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


static func _text_width(label: Label) -> float:
	var font := label.get_theme_font("font")
	var size := label.get_theme_font_size("font_size")
	return font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x if font else 0.0
func _zoom_map(factor: float) -> void:
	if world.transitions.active:
		world.transitions.active.inspect(0, factor)
	else:
		world.rig.zoom_step(factor)


func _build_map_coins(actions: Dictionary, bottom_clear := 18.0) -> void:
	var margins := U.safe_margins(self)
	var compact := U.is_compact(self)
	if compact and _hand:
		return
	var portrait := U.is_portrait(self)
	var coin_sz := 46.0 if compact else 52.0
	var cluster := U.box(hud, false, 6 if compact else 8)
	var right_off := -margins.z if compact else -18.0
	var bot_off := -(margins.w + bottom_clear) if compact else -18.0
	if portrait:
		# No retrato empilha na lateral direita acima da barra de ações para não disputar largura.
		U.coin_button(cluster, "coin_zoom_in", "Aproximar câmera", _zoom_map.bind(0.84), coin_sz)
		U.coin_button(cluster, "coin_zoom_out", "Afastar câmera", _zoom_map.bind(1.18), coin_sz)
		if actions.get("can_secret_passage", false) and _my_turn():
			var target_name := AssetRegistry.cards[actions.secret_target].display_name
			U.coin_button(cluster, "coin_passage", "Passagem secreta → " + target_name,
					_execute.bind(game.use_secret_passage), coin_sz)
		if not world.transitions.active:
			U.coin_button(cluster, "coin_camera", "Alternar vista da câmera", _camera, coin_sz)
		U.anchor(cluster, PRESET_BOTTOM_RIGHT, Vector2(right_off, bot_off))
		if compact:
			_stack_above_lower.call_deferred(cluster)
		return
	var zoom_row := U.box(cluster, true, 6 if compact else 8)
	zoom_row.alignment = BoxContainer.ALIGNMENT_END
	U.coin_button(zoom_row, "coin_zoom_in", "Aproximar câmera", _zoom_map.bind(0.84), coin_sz)
	U.coin_button(zoom_row, "coin_zoom_out", "Afastar câmera", _zoom_map.bind(1.18), coin_sz)
	var extra_row := U.box(cluster, true, 6 if compact else 8)
	extra_row.alignment = BoxContainer.ALIGNMENT_END
	if actions.get("can_secret_passage", false) and _my_turn():
		var target_name := AssetRegistry.cards[actions.secret_target].display_name
		U.coin_button(extra_row, "coin_passage", "Passagem secreta → " + target_name,
				_execute.bind(game.use_secret_passage), coin_sz + (0.0 if compact else 4.0))
	if not world.transitions.active:
		U.coin_button(extra_row, "coin_camera", "Alternar vista da câmera", _camera, coin_sz)
	if compact:
		# Celular deitado: a barra inferior ocupa quase toda a largura; as moedas vão para o meio da lateral.
		U.anchor(cluster, PRESET_CENTER_RIGHT, Vector2(right_off, 0))
	else:
		U.anchor(cluster, PRESET_BOTTOM_RIGHT, Vector2(right_off, bot_off))
# Depois do layout, sobe a coluna de moedas para logo acima do conteúdo inferior (barra, mão, rotas).
func _stack_above_lower(cluster: Control) -> void:
	await get_tree().process_frame
	if not is_instance_valid(cluster) or not is_instance_valid(_lower_bar):
		return
	var margins := U.safe_margins(self)
	var limit := _lower_bar.get_global_rect().position.y - 8.0
	var top := maxf(limit - cluster.size.y, margins.y + 64.0)
	cluster.global_position.y = top


func _nav_button(parent: Node, title: String, action: Callable, icon_tex: Texture2D, icon_w: int, compact_icons: bool) -> Button:
	var btn := U.button(parent, "" if compact_icons else title, action, U.WALNUT, icon_tex, icon_w)
	btn.tooltip_text = title
	if compact_icons:
		btn.custom_minimum_size = Vector2(44, 44)
		btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var st := btn.get_theme_stylebox("normal").duplicate() as StyleBoxFlat
		st.content_margin_left = 8
		st.content_margin_right = 8
		st.content_margin_top = 8
		st.content_margin_bottom = 8
		btn.add_theme_stylebox_override("normal", st)
		for key: String in ["hover", "pressed", "disabled"]:
			var sk := btn.get_theme_stylebox(key).duplicate() as StyleBoxFlat
			sk.content_margin_left = 8
			sk.content_margin_right = 8
			sk.content_margin_top = 8
			sk.content_margin_bottom = 8
			btn.add_theme_stylebox_override(key, sk)
	return btn


func _draw_hud() -> void:
	_watch_hand = null
	U.clear(hud)
	var vp := U.viewport_size(self)
	var margins := U.safe_margins(self)
	var compact := U.is_compact(self)
	var narrow := vp.x - margins.x - margins.z < 770.0
	var state := game.state
	var player := state.active()
	var actions := game.available_actions()

	# Top-right dark walnut & brass system buttons with matching icons.
	var nav := U.box(hud, true, 4 if narrow else 8)
	var nav_reserve := 0.0
	if world.transitions.active:
		if not narrow:
			var room_badge := U.brass_plaque(nav, AssetRegistry.cards[state.room()].display_name, 14 if compact else 18, 12 if compact else 20, 5 if compact else 7)
			room_badge.size_flags_vertical = SIZE_SHRINK_CENTER
	else:
		_nav_button(nav, "Vista", _camera, CaseIcons.texture(CaseIcons.Kind.EYE, 32, U.BRASS_LIGHT), 20 if narrow else 22, narrow)
	_nav_button(nav, "Histórico", _history, U.sprite("icon_dossier"), 20 if narrow else 22, narrow)
	if game.is_remote() or (viewer == state.current_index and not player.is_ai):
		_nav_button(nav, "Bloco", _notes, U.sprite("icon_notepad"), 20 if narrow else 22, narrow)
	_nav_button(nav, "Pausa", _pause, CaseIcons.texture(CaseIcons.Kind.PAUSE, 28, U.BRASS_LIGHT), 18, narrow)
	nav_reserve = nav.get_combined_minimum_size().x + 8.0
	U.anchor(nav, PRESET_TOP_RIGHT, Vector2(-margins.z if compact else -18.0, margins.y if compact else 22.0))

	_build_turn_banner(state, player, nav_reserve)
	if compact and world.transitions.active and narrow:
		var room_tag := U.brass_plaque(hud, AssetRegistry.cards[state.room()].display_name, 12, 12, 4)
		U.anchor(room_tag, PRESET_CENTER_TOP, Vector2(0, margins.y + 56.0))

	# Bottom-center notifications, hand tray, and primary action bar.
	var max_lower_w := maxf(vp.x - margins.x - margins.z - (16.0 if compact else 160.0), 260.0)
	var lower := U.box(hud, false, 6 if compact else 8)
	lower.alignment = BoxContainer.ALIGNMENT_CENTER
	if compact:
		lower.custom_minimum_size.x = max_lower_w
	if not _suggestion.is_empty() and not (compact and _hand):
		var sug_panel := U.panel(lower, 7 if compact else 9, Color("#1a2433f2"))
		sug_panel.size_flags_horizontal = SIZE_SHRINK_CENTER
		var sug_lbl := U.label(sug_panel, _suggestion, 13 if compact else 17, U.CREAM)
		if compact:
			sug_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			sug_lbl.custom_minimum_size.x = minf(max_lower_w - 24.0, 520.0)
	if not _notice.is_empty() and not (compact and _hand):
		var banner := U.panel(lower, 6 if compact else 8, Color("#1f2836f2"))
		banner.size_flags_horizontal = SIZE_SHRINK_CENTER
		var note_lbl := U.label(banner, _notice, 13 if compact else 17, U.BRASS_LIGHT)
		if compact:
			note_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			note_lbl.custom_minimum_size.x = minf(max_lower_w - 24.0, 520.0)
	if state.phase == Phase.SELECTING_MOVE and not (compact and _hand):
		var message := U.panel(lower, 7 if compact else 9, Color("#162130f4"))
		message.size_flags_horizontal = SIZE_SHRINK_CENTER
		var hint_len := 0
		if _pending_move != null:
			hint_len = highlights.preview(_pending_move)
		_distance = U.label(message, _move_hint(hint_len), 13 if compact else 17, U.BRASS_LIGHT)
		if compact:
			_distance.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			_distance.custom_minimum_size.x = minf(max_lower_w - 24.0, 500.0)
		if _my_turn():
			var entries: Dictionary = highlights.routes.room_entries
			if not compact and (_pending_move != null or not entries.is_empty()):
				var destinations := U.flow(lower, 6, 6)
				destinations.custom_minimum_size.x = minf(max_lower_w, 928.0)
				if _pending_move != null and (_pending_move is Vector2i or _pending_move is StringName):
					var dest_label := "Confirmar movimento"
					if _pending_move is StringName:
						dest_label = "Entrar  ·  " + AssetRegistry.cards[_pending_move].display_name
					U.button(destinations, dest_label + " (%d)" % hint_len,
							_execute.bind(game.move_to.bind(_pending_move)), U.GOLD)
				for id: StringName in entries:
					var room_name: String = AssetRegistry.cards[id].display_name
					var btn := U.button(destinations, "Entrar  ·  " + room_name,
							_execute.bind(game.move_to.bind(id)), U.JADE)
					btn.mouse_entered.connect(_room_path.bind(id))
	if state.phase == Phase.REFUTATION_WAITING and state.pending.refuter_index >= 0:
		var who := state.players[state.pending.refuter_index]
		var wait_panel := U.panel(lower, 6 if compact else 8, Color("#1a2433f4"))
		wait_panel.size_flags_horizontal = SIZE_SHRINK_CENTER
		U.label(wait_panel, who.name + " está contestando…", 14 if compact else 17, U.BRASS_LIGHT)
	if _is_ai():
		if state.phase == Phase.SUGGESTION_PHASE:
			var ai_panel := U.panel(lower, 7 if compact else 9, Color("#1a2433f4"))
			ai_panel.size_flags_horizontal = SIZE_SHRINK_CENTER
			U.label(ai_panel, "Investigando " + AssetRegistry.cards[state.room()].display_name, 14 if compact else 17)
		_lower_bar = lower
		U.fit(lower, PRESET_CENTER_BOTTOM, Vector2(0, -margins.w if compact else -16.0))
		_build_map_coins(actions, (lower.get_combined_minimum_size().y + 10.0) if compact else 18.0)
		return
	if _hand:
		# Walnut-and-brass player card rack inspired by "HUD DE CARTAS DO JOGADOR".
		var tray_wrap := U.box(lower, false, 0)
		tray_wrap.size_flags_horizontal = SIZE_SHRINK_CENTER
		var rack := U.ornate_panel(tray_wrap, 8 if compact else 14, Color("#2a1910eb"), 14.0 if compact else 20.0, U.BRASS)
		var fan := CardHandFan.new()
		rack.add_child(fan)
		fan.size_flags_horizontal = SIZE_SHRINK_CENTER
		fan.selected.connect(_zoom)
		fan.deal(game.local_player().hand, max_lower_w - 28.0 if compact else 960.0, compact)
		var nameplate := U.brass_plaque(tray_wrap, "MINHAS CARTAS", 11 if compact else 13, 14 if compact else 18, 2 if compact else 3)
		nameplate.size_flags_horizontal = SIZE_SHRINK_CENTER
	var bar_frame := U.ornate_panel(lower, 7 if compact else 10, Color("#25170ef5"), 14.0 if compact else 18.0, U.BRASS)
	bar_frame.size_flags_horizontal = SIZE_SHRINK_CENTER
	var bar: Container = U.flow(bar_frame, 6, 6) if compact else U.box(bar_frame, true, 10)
	if bar is BoxContainer:
		(bar as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	if compact:
		bar.custom_minimum_size.x = minf(max_lower_w - 18.0, 720.0)
	U.button(bar, ("Ocultar" if _hand else "Cartas") if compact else ("Ocultar cartas" if _hand else "Ver minhas cartas"), _toggle_hand,
			U.WALNUT, CaseIcons.texture(CaseIcons.Kind.CARDS, 36, U.BRASS_LIGHT), 24 if narrow else 26)
	if not (game.is_remote() and not _my_turn()):
		if compact and not _hand and state.phase == Phase.SELECTING_MOVE:
			var entries: Dictionary = highlights.routes.room_entries
			if _pending_move != null:
				var label := "Confirmar movimento" if _pending_move is Vector2i else "Entrar na sala"
				U.button(bar, label, _execute.bind(game.move_to.bind(_pending_move)), U.GOLD)
			elif not entries.is_empty():
				U.button(bar, "Entrar em sala", _choose_room, U.JADE)
		if actions.can_roll:
			U.button(bar, "Jogar dados" if state.config.dice_count == 2 else "Jogar dado",
					_execute.bind(game.roll_dice), U.GOLD, U.sprite("dice_pair"), 26 if narrow else 30)
		if actions.can_secret_passage:
			var room := AssetRegistry.board.rooms[state.room()]
			var pass_lbl := "Passagem → " + AssetRegistry.cards[actions.secret_target].display_name if compact else \
					"Passagem  →  " + AssetRegistry.cards[actions.secret_target].display_name
			U.button(bar, pass_lbl,
					_execute.bind(game.use_secret_passage), U.TEAL if room.passage_pair == &"B" else U.JADE,
					U.sprite("coin_passage"), 22 if narrow else 24)
		if actions.can_stay_suggest:
			U.button(bar, "Palpitar aqui", _execute.bind(game.stay_if_summoned), U.JADE,
					U.sprite("icon_magnifier"), 20 if narrow else 22)
		if state.phase == Phase.SUGGESTION_PHASE:
			U.button(bar, "Palpitar aqui", _guess.bind(false), U.GOLD, U.sprite("icon_magnifier"), 20 if narrow else 22)
			U.button(bar, "Passar", _execute.bind(game.skip_suggestion), U.WALNUT)
		if actions.can_accuse:
			U.button(bar, "Acusar!", _guess.bind(true), U.RED,
					CaseIcons.texture(CaseIcons.Kind.GAVEL, 36, Color("#f2d07e")), 24 if narrow else 26)
		if state.phase == Phase.ACCUSATION_PHASE or (actions.doors_blocked and state.phase == Phase.TURN_START):
			U.button(bar, "Encerrar turno", _execute.bind(game.end_turn), U.JADE)
	_lower_bar = lower
	if compact:
		var width := 0.0
		for btn: Control in bar.get_children():
			width += btn.get_combined_minimum_size().x + 6
		bar.custom_minimum_size.x = minf(bar.custom_minimum_size.x, width)
	U.fit(lower, PRESET_CENTER_BOTTOM, Vector2(0, -margins.w if compact else -16.0))
	var clear_h := 18.0
	if compact:
		clear_h = minf(lower.get_combined_minimum_size().y + 10.0, vp.y * 0.42)
	_build_map_coins(actions, clear_h)


func _choose_room() -> void:
	_dialog(_dismiss)
	var body := U.modal(overlay, "Escolha uma sala", 460)
	for id: StringName in highlights.routes.room_entries:
		var count: int = highlights.routes.room_entries[id].size()
		var suffix := "passo" if count == 1 else "passos"
		U.button(body, "%s · %d %s" % [AssetRegistry.cards[id].display_name, count, suffix],
				_execute.bind(game.move_to.bind(id)), U.JADE)
	U.button(U.footer(body), "Cancelar", _dismiss)


func _room_path(id: StringName) -> void:
	if highlights.visible and is_instance_valid(_distance):
		_distance.text = _move_hint(highlights.preview(id))


func _move_hint(length: int) -> String:
	var total := GameRules.total(game.state.dice)
	if not _my_turn():
		return "%s está escolhendo o destino" % game.state.active().name
	if U.is_compact(self):
		if length > 0:
			return "Trajeto · %d de %d passos" % [length, total]
		return "%d %s · Toque em uma casa" % [total, "passo" if total == 1 else "passos"]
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
	var vp := U.viewport_size(self)
	var compact := U.is_compact(self)
	var max_card_h := maxf(vp.y - (180.0 if compact else 200.0), 180.0)
	var card_w := minf(438.0, minf(vp.x - (72.0 if compact else 100.0), max_card_h * 0.75))
	var body := U.modal(overlay, "", int(card_w + 56.0))
	var img := U.card(body, id, card_w)
	img.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.resized.connect(func() -> void:
		var w := minf(438.0, minf(U.safe_rect(self).size.x - 60.0, (U.safe_rect(self).size.y - 128.0) * 0.75))
		img.custom_minimum_size = Vector2(w, w * 4 / 3))
	U.button(U.footer(body), "Fechar", _dismiss)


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
	_note_owner = player
	var panel := NotepadPanel.new()
	drawer.add_child(panel)
	panel.draw_notes(player, game.state.players, _close_drawer)
	if U.is_compact(self):
		U.fit(panel, PRESET_CENTER)
	else:
		U.fit(panel, PRESET_CENTER_RIGHT, Vector2(-16, 0))
	_notes_visible = true


func _close_drawer() -> void:
	_notes_visible = false
	U.clear(drawer)


func _history() -> void:
	if drawer.get_child_count() and not _notes_visible:
		_close_drawer()
		return
	_close_drawer()
	var vp := U.viewport_size(self)
	var margins := U.safe_margins(self)
	var compact := U.is_compact(self)
	var panel_w := minf(429.0, vp.x - margins.x - margins.z - 12.0) if compact else 429.0
	var scroll_h := clampf(vp.y - margins.y - margins.w - (200.0 if compact else 282.0), 100.0, 490.0)
	var panel := U.ornate_panel(drawer, 14 if compact else 18, Color("#22160ff7"), 16.0 if compact else 22.0)
	if compact:
		U.fit(panel, PRESET_CENTER)
	else:
		U.anchor(panel, PRESET_TOP_RIGHT, Vector2(-18, 86))
	var body := U.box(panel, false, 8 if compact else 10)
	var head := U.box(body, true, 8)
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(head, U.sprite("icon_dossier"), Vector2(24, 24) if compact else Vector2(28, 28))
	U.paragraph(head, "Registro de investigação", 17 if compact else 21, U.BRASS_LIGHT, true)
	U.divider(body, false, minf(260.0, panel_w * 0.65), 16.0 if compact else 20.0)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(maxf(panel_w - 36.0, 220.0), scroll_h)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	var entries := U.box(scroll, false, 8)
	entries.size_flags_horizontal = SIZE_EXPAND_FILL
	entries.custom_minimum_size.x = maxf(panel_w - 58.0, 200.0)
	if game.state.history.is_empty():
		U.paragraph(entries, "Nenhum palpite registrado.", 15 if compact else 16, U.CREAM)
	for i: int in range(game.state.history.size() - 1, -1, -1):
		var record := game.suggestion_for(i)
		var names: PackedStringArray = []
		for id: StringName in record.ids():
			names.append(AssetRegistry.cards[id].display_name)
		U.paragraph(entries, "%d   ·   %s" % [record.turn_number, game.state.players[record.suggester_index].name], 15 if compact else 16, U.BRASS_LIGHT, true)
		var items := U.label(entries, "  •  ".join(names), 14 if compact else 15, U.CREAM)
		items.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		for index: int in record.passed_player_indices:
			U.paragraph(entries, game.state.players[index].name + " passou", 13 if compact else 14, Color("#c9b99c"))
		var result := "Ninguém contestou" if record.refuter_index < 0 else game.state.players[record.refuter_index].name + " contestou"
		U.paragraph(entries, result, 14 if compact else 15, U.TEAL)
		entries.add_child(HSeparator.new())
	U.button(body, "Fechar", _close_drawer, U.WALNUT)


func _pause() -> void:
	_dialog(_dismiss)
	var body := U.modal(overlay, "Investigação pausada", 480)
	U.button(body, "Retomar", _dismiss, U.GOLD)
	U.button(body, "Configurações", _preferences, U.WALNUT)
	if game.is_remote():
		U.button(body, "Sincronizar partida", NetClient.request_sync, U.TEAL)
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
	_draw_result()


func _draw_result() -> void:
	U.clear(hud)
	var state := game.state
	var vp := U.viewport_size(self)
	var margins := U.safe_margins(self)
	var compact := U.is_compact(self)
	var top := U.ornate_panel(hud, 10 if compact else 16, Color("#241710f5"), 16.0 if compact else 22.0)
	U.fit(top, PRESET_CENTER_TOP, Vector2(0, margins.y if compact else 24.0))
	var top_row := U.box(top, true, 8 if compact else 12)
	top_row.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(top_row, U.sprite("icon_wax_seal" if state.winner_index >= 0 else "icon_skull"), Vector2(28, 28) if compact else Vector2(36, 36))
	var result := "O crime ficou sem solução…" if state.winner_index < 0 else "Vitória de " + state.players[state.winner_index].name
	var turns := "1 turno" if state.turn_number == 1 else "%d turnos" % state.turn_number
	var top_lbl := U.label(top_row, result + "   •   " + turns, 17 if compact else 27, U.BRASS_LIGHT, true)
	if compact:
		top_lbl.size_flags_horizontal = SIZE_EXPAND_FILL
		top_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		top_lbl.custom_minimum_size.x = minf(vp.x - margins.x - margins.z - 80.0, 520.0)
	var bottom_frame := U.ornate_panel(hud, 12 if compact else 18, Color("#241710f5"), 16.0 if compact else 22.0)
	U.fit(bottom_frame, PRESET_CENTER_BOTTOM, Vector2(0, -margins.w if compact else -24.0))
	var bottom := U.box(bottom_frame, false, 8 if compact else 10)
	var truth := state.envelope
	var truth_lbl := U.label(bottom, "%s   •   %s   •   %s" % [AssetRegistry.cards[truth.suspect].display_name,
			AssetRegistry.cards[truth.weapon].display_name, AssetRegistry.cards[truth.room].display_name], 15 if compact else 20, U.CREAM, true)
	if compact:
		truth_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		truth_lbl.custom_minimum_size.x = minf(vp.x - margins.x - margins.z - 52.0, 520.0)
	var row: Container = U.flow(bottom, 8, 8) if compact else U.box(bottom, true, 10)
	if row is BoxContainer:
		(row as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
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
	if not _shared:
		for player: PlayerState in game.state.players:
			if not player.is_ai:
				_open_notes(player)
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
	if waiting or world.busy or _finished or _remote_settling():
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
		if event.device != InputEvent.DEVICE_ID_EMULATION:
			_distance.text = _move_hint(highlights.hover(event.position))
		return
	if event is InputEventScreenTouch:
		# Na Web o identificador vem do navegador e pode mudar a cada toque.
		if event.pressed:
			_tap_id = event.index
			_tap_start = event.position
			return
		var tap: bool = not event.canceled and event.index == _tap_id and _tap_start.distance_to(event.position) <= 10
		_tap_id = -1
		if not tap:
			return
	elif event is InputEventMouseButton:
		if event.device == InputEvent.DEVICE_ID_EMULATION or not event.pressed or event.button_index != MOUSE_BUTTON_LEFT:
			return
	else:
		return
	if not world.rig.is_touch_dragging():
		var target: Variant = highlights.pick(event.position)
		if target != null:
			if event is InputEventScreenTouch or U.is_compact(self) or U.is_touch_device():
				if typeof(_pending_move) == typeof(target) and _pending_move == target:
					_pending_move = null
					_execute(game.move_to.bind(target))
				else:
					_pending_move = target
					highlights.preview(target)
					_draw_hud()
			else:
				_execute(game.move_to.bind(target))
