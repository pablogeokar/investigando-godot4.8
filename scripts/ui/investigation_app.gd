class_name InvestigationApp
extends Node

const U = preload("res://scripts/ui/case_ui.gd")
const BOARD = preload("res://scenes/board3d/board_world.tscn")
const MENU = preload("res://scenes/main/main_menu.tscn")
const SETUP = preload("res://scenes/main/match_setup.tscn")
const HUD = preload("res://scenes/ui/game_hud.tscn")
@export var show_opening := true
var save_path := GameHud.SAVE_PATH
var world: BoardWorld
var screen := Control.new()
@onready var settings := InvestigationSettings.new()
var orbit := false
var _splash := true
var _recovery: Control


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and is_inside_tree():
		AudioManager.quit()


func _ready() -> void:
	get_tree().auto_accept_quit = false
	AudioManager.start()
	U.sync_viewport_scale(get_window())
	get_window().size_changed.connect(func() -> void:
		U.sync_viewport_scale(get_window())
		if orbit and is_instance_valid(world):
			world.rig.distance = _menu_camera_distance())
	var layer := CanvasLayer.new()
	layer.layer = 3
	add_child(layer)
	layer.add_child(screen)
	screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.theme = U.THEME
	U.fill(screen)
	_build_world()
	NetClient.match_started.connect(_remote_started)
	NetClient.match_resumed.connect(_remote_resumed)
	NetClient.status_changed.connect(_network_changed)
	NetClient.sync_started.connect(_recover_match)
	NetClient.match_unavailable.connect(_return_to_lobby)
	NetClient.game_event.connect(_on_network_event)
	if not show_opening:
		_enter_menu()
		return
	if DisplayServer.get_name() != "headless":
		add_child(preload("res://scripts/board3d/render_warmup.gd").new())
	var opening := preload("res://scripts/ui/opening.gd").new()
	opening.started.connect(_start_intro)
	screen.add_child(opening)
	if not world.reduce_motion:
		opening.present()


func _start_intro() -> void:
	if not _splash:
		return
	_splash = false
	U.clear(screen)
	var intro: IntroCutscene = preload("res://scenes/cutscenes/intro_cutscene.tscn").instantiate()
	intro.next_scene_path = ""
	if world.reduce_motion:
		intro.shake_intensity = 0
	intro.cutscene_finished.connect(_enter_menu, CONNECT_ONE_SHOT)
	screen.add_child(intro)


func _enter_menu() -> void:
	menu()
	var fade := U.shade(screen.get_child(0), Color("#0F0704"))
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var transition := fade.create_tween()
	transition.tween_property(fade, "color:a", 0.0, 0.32)
	transition.tween_callback(fade.queue_free)


func _build_world(preview := false) -> void:
	if is_instance_valid(world):
		remove_child(world)
		world.queue_free()
	world = BOARD.instantiate()
	world.preview_mode = preview
	add_child(world)
	settings.apply(world)
	world.rig.input_enabled = preview


func _menu_camera_distance() -> float:
	var vp := U.viewport_size(screen)
	var aspect := vp.x / maxf(vp.y, 1.0)
	return 39.0 * (1.0 / clampf(aspect, 0.56, 1.0)) if aspect < 1.0 else 39.0


func menu() -> void:
	AudioManager.start()
	_splash = false
	U.clear(screen)
	if world.game.state.phase != GameController.TurnPhase.IDLE:
		_build_world()
	orbit = not world.reduce_motion
	world.rig.cancel()
	world.rig.distance = _menu_camera_distance()
	world.rig.focus = Vector3(0, 0.5, 0)
	var page: InvestigationMenu = MENU.instantiate()
	page.can_continue = FileAccess.file_exists(save_path)
	page.new_match.connect(setup)
	page.resume_match.connect(resume_saved)
	page.preferences.connect(_options)
	page.preview.connect(_explore)
	page.online.connect(open_lobby)
	screen.add_child(page)


func _process(delta: float) -> void:
	if orbit:
		world.rig.yaw += delta * 0.036


func _options() -> void:
	U.clear(screen)
	settings.show_panel(screen, func() -> void:
		settings.apply(world)
		menu())


func _explore() -> void:
	U.clear(screen)
	orbit = false
	_build_world(true)
	var compact := U.is_compact(screen)
	var margins := U.safe_margins(screen)
	var back := U.button(screen, "Menu" if compact else "Menu principal", menu, U.WALNUT)
	U.anchor(back, Control.PRESET_BOTTOM_LEFT, Vector2(margins.x, -margins.w))
	var reposition := func() -> void:
		var safe := U.safe_margins(back)
		U.anchor(back, Control.PRESET_BOTTOM_LEFT, Vector2(safe.x, -safe.w))
	screen.resized.connect(reposition)
	back.tree_exiting.connect(screen.resized.disconnect.bind(reposition))


func setup() -> void:
	AudioManager.start()
	U.clear(screen)
	if world.game.state.phase != GameController.TurnPhase.IDLE:
		_build_world()
	var page: MatchSetup = SETUP.instantiate()
	page.back_requested.connect(menu)
	page.start_requested.connect(start_match)
	screen.add_child(page)


func open_lobby() -> void:
	AudioManager.start()
	_splash = false
	orbit = not world.reduce_motion
	U.clear(screen)
	if world.game.state.phase != GameController.TurnPhase.IDLE:
		_build_world()
		world.rig.cancel()
		world.rig.distance = _menu_camera_distance()
		world.rig.focus = Vector3(0, 0.5, 0)
	var page := LobbyScreen.new()
	page.back_requested.connect(menu)
	screen.add_child(page)


func _network_changed(status: int) -> void:
	if status == NetClient.Status.OFFLINE and NetClient.is_reconnecting():
		_recover_match()


func _recover_match() -> void:
	if not NetClient.in_match or not world.game.is_remote():
		return
	if is_instance_valid(_recovery) and _recovery.is_inside_tree():
		return
	_recovery = Control.new()
	screen.add_child(_recovery)
	U.fill(_recovery)
	var body := U.modal(_recovery, "Retomando partida", 460)
	U.paragraph(body, "Aguardando o servidor para atualizar o turno e as cartas.")
	U.button(U.footer(body), "Voltar à conexão", func() -> void:
		NetClient.disconnect_from_server()
		open_lobby())


func _return_to_lobby() -> void:
	if world.game.is_remote():
		open_lobby()


func _on_network_event(event: String, _data: Dictionary, _seq: int) -> void:
	if event == "game_over" and is_instance_valid(_recovery):
		_recovery.queue_free()


func _remote_started(message: Dictionary) -> void:
	_start_remote(message, true)
func _remote_resumed(message: Dictionary) -> void:
	_start_remote(message, false)
func _start_remote(message: Dictionary, fresh: bool) -> void:
	var match_id := str(message.get("match_id", ""))
	var previous := world.game.remote
	var notes: DeductionNotepad
	var observed := 0
	if not fresh and previous and not match_id.is_empty() and previous.match_id == match_id \
			and previous.my_index == int(message.state.you):
		notes = world.game.local_player().notepad
		observed = world.game.state.history.size()
	orbit = false
	_splash = false
	U.clear(screen)
	_build_world()
	world.rig.select_view(CameraRig3D.View.BOARD_DIORAMA)
	if world.reduce_motion:
		world.rig.snap_to_target()
	var remote := world.game.attach_remote()
	remote.match_id = match_id
	remote.load_snapshot(message.state, fresh, message.get("order", []), message.get("rolls", {}),
			int(message.get("seq", 0)))
	# As marcações feitas à mão não são enviadas ao servidor.
	var history := world.game.state.history
	if notes and observed <= history.size():
		for i in range(observed, history.size()):
			notes.observe(history[i], true)
		world.game.local_player().notepad = notes
	if fresh:
		await _deal()
		if not is_instance_valid(remote) or remote != world.game.remote:
			return
	else:
		world.present_restored()
	var page: GameHud = HUD.instantiate()
	page.save_path = save_path
	page.world = world
	page.settings = settings
	page.menu_requested.connect(leave_remote)
	page.restart_requested.connect(open_lobby)
	screen.add_child(page)
func leave_remote() -> void:
	if NetClient.in_room():
		NetClient.send("room.leave")
	menu()
func start_match(config: MatchConfig, saved: MatchState = null) -> void:
	orbit = false
	U.clear(screen)
	world.rig.select_view(CameraRig3D.View.BOARD_DIORAMA)
	if world.reduce_motion:
		world.rig.snap_to_target()
	if saved:
		world.resume_match(saved)
	else:
		var error := world.game.start_match(config)
		if not error.is_empty():
			_error(error)
			return
		await _deal()
	var page: GameHud = HUD.instantiate()
	page.save_path = save_path
	page.world = world
	page.settings = settings
	page.menu_requested.connect(menu)
	page.restart_requested.connect(setup)
	screen.add_child(page)


func _deal() -> void:
	var layer := Control.new()
	screen.add_child(layer)
	U.fill(layer)
	var state := world.game.state
	var compact := U.is_compact(layer)
	var margins := U.safe_margins(layer)
	var plaque := U.brass_plaque(layer, "%s começa a investigação" % state.active().name, 16 if compact else 22, 18 if compact else 32, 8 if compact else 10)
	if compact:
		var lbl := plaque.get_child(0) as Label
		if lbl:
			lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		plaque.custom_minimum_size.x = minf(screen.size.x - 40.0, 380.0)
	U.fit(plaque, Control.PRESET_CENTER_TOP, Vector2(0, margins.y + 12.0 if compact else 30.0))
	if not world.reduce_motion:
		var order := 0
		var radius := minf(418.0, minf(screen.size.x, screen.size.y) * 0.44)
		var card_sz := Vector2(48, 66) if compact else Vector2(68, 94)
		for player: PlayerState in state.players:
			for card: StringName in player.hand:
				var back := U.panel(layer, 3, U.RED)
				back.size = card_sz
				back.pivot_offset = back.size / 2
				back.position = screen.size * 0.5 - back.pivot_offset
				U.label(back, "◆", 18 if compact else 23, U.GOLD)
				var dest := screen.size * 0.5 + Vector2.from_angle(TAU * player.index / state.players.size()) * radius
				var tween := back.create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
				tween.tween_property(back, "position", dest, 0.53).set_delay(order * 0.037)
				tween.tween_property(back, "rotation", PI * 0.85, 0.53).set_delay(order * 0.037)
				tween.tween_property(back, "modulate:a", 0.0, 0.15).set_delay(order * 0.037 + 0.38)
				order += 1
		AudioManager.play("paper")
	await get_tree().create_timer(0.58 if world.reduce_motion else 1.71).timeout
	if is_instance_valid(layer) and layer.get_parent() == screen:
		screen.remove_child(layer)
		layer.queue_free()


func resume_saved() -> void:
	var state := ResourceLoader.load(save_path, "", ResourceLoader.CACHE_MODE_IGNORE) as MatchState
	if not state or not state.config or not state.config.validate(AssetRegistry.cards).is_empty() \
			or state.players.size() != state.config.players.size() or state.current_index < 0 \
			or state.current_index >= state.players.size():
		_error("Não foi possível recuperar a partida.")
		return
	start_match(state.config, state)


func _error(reason: String) -> void:
	U.clear(screen)
	U.button(U.modal(screen, reason), "Menu principal", menu)


func _unhandled_input(event: InputEvent) -> void:
	if _splash and ((event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed) or
			event.is_action_pressed("ui_accept")):
		get_viewport().set_input_as_handled()
		_start_intro()
