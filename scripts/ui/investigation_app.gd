class_name InvestigationApp
extends Node

const U = preload("res://scripts/ui/case_ui.gd")
const BOARD = preload("res://scenes/board3d/board_world.tscn")
const MENU = preload("res://scenes/main/main_menu.tscn")
const SETUP = preload("res://scenes/main/match_setup.tscn")
const HUD = preload("res://scenes/ui/game_hud.tscn")
var save_path := GameHud.SAVE_PATH
var world: BoardWorld
var screen := Control.new()
@onready var settings := InvestigationSettings.new()
var orbit := false
var _splash := true


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and is_inside_tree():
		AudioManager.quit()


func _ready() -> void:
	get_tree().auto_accept_quit = false
	AudioManager.start()
	U.sync_viewport_scale(get_window())
	get_window().size_changed.connect(func() -> void:
		U.sync_viewport_scale(get_window()))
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
	if DisplayServer.get_name() != "headless":
		add_child(preload("res://scripts/board3d/render_warmup.gd").new())
	var background := U.shade(screen, Color("#070d16"))
	var image := U.picture(background, preload("res://assets/images/splash.jpeg"), Vector2.ZERO)
	image.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	U.fill(image)
	var edition := U.brass_plaque(image, "UM CRIME. OITO SUSPEITOS. UMA VERDADE.", 19, 26, 12)
	var start := U.button(background, "Toque para iniciar", menu, U.GOLD, U.sprite("icon_magnifier"), 24)
	var adjust := func() -> void:
		if not is_instance_valid(image) or not is_instance_valid(edition):
			return
		var compact := U.is_compact(image)
		var scale_factor := minf(image.size.x / 1344.0, image.size.y / 756.0)
		var plaque_w := clampf(582.0 * scale_factor, minf(image.size.x * 0.88, 300.0), 582.0) if compact else 582.0 * scale_factor
		var plaque_h := maxf(74.0 * scale_factor, 44.0) if compact else 74.0 * scale_factor
		edition.custom_minimum_size = Vector2(plaque_w, plaque_h)
		edition.size = edition.custom_minimum_size
		var lbl := edition.get_child(0) as Label
		if lbl:
			lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if compact else TextServer.AUTOWRAP_OFF
			lbl.add_theme_font_size_override("font_size", 13 if compact else 19)
		var y_off := (image.size.y * 0.24) if (compact and image.size.y > image.size.x) else (216.0 * scale_factor)
		edition.position = image.size * 0.5 + Vector2(0, y_off) - edition.size * 0.5
		if is_instance_valid(start):
			var margins := U.safe_margins(background)
			U.anchor(start, Control.PRESET_CENTER_BOTTOM, Vector2(0, -(margins.w + 18.0) if compact else -40.0))
	image.resized.connect(adjust)
	adjust.call()
	image.modulate.a = 0
	image.create_tween().tween_property(image, "modulate:a", 1.0, 1.8)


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
	U.anchor(back, Control.PRESET_BOTTOM_LEFT, Vector2(margins.x if compact else 22.0, -margins.w if compact else -22.0))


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
func _remote_started(message: Dictionary) -> void:
	_start_remote(message, true)
func _remote_resumed(message: Dictionary) -> void:
	_start_remote(message, false)
func _start_remote(message: Dictionary, fresh: bool) -> void:
	orbit = false
	_splash = false
	U.clear(screen)
	_build_world()
	world.rig.select_view(CameraRig3D.View.BOARD_DIORAMA)
	if world.reduce_motion:
		world.rig.snap_to_target()
	var remote := world.game.attach_remote()
	remote.load_snapshot(message.state, fresh, message.get("order", []), message.get("rolls", {}),
			int(message.get("seq", 0)))
	if fresh:
		await _deal()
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
	U.anchor(plaque, Control.PRESET_CENTER_TOP, Vector2(0, margins.y + 12.0 if compact else 30.0))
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
			(event is InputEventKey and event.pressed and event.keycode in [KEY_ENTER, KEY_SPACE])):
		menu()
