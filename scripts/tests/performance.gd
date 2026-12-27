extends Node

# O sistema pode limitar a janela à área útil do monitor. A cena é sempre desenhada
# em 1920 × 1080 antes da cópia para a janela, inclusive em telas menores.
const TARGET := Vector2i(1920, 1080)
const BUDGET := 1000.0 / 60.0
@onready var app: InvestigationApp = $Display/Target/App
@onready var viewport: SubViewport = $Display/Target
var samples := 150
var below_target := false
var slow_frames := false
var change_times: Array[float] = []
var _previous := 0
var _last_draw := 0


func _process(_delta: float) -> void:
	if _last_draw and Time.get_ticks_msec() - _last_draw > 5000:
		push_error("Renderização interrompida. Mantenha a janela do teste visível.")
		AudioManager.stop()
		get_tree().quit(1)


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if DisplayServer.get_name() == "headless":
		push_error("O benchmark exige uma janela e renderização real.")
		get_tree().quit(1)
		return
	Engine.max_fps = 0
	_last_draw = Time.get_ticks_msec()
	RenderingServer.frame_post_draw.connect(func() -> void: _last_draw = Time.get_ticks_msec())
	viewport.gui_disable_input = true
	app.set_process_unhandled_input(false)
	app.settings.config.set_value("settings", "quality", true)
	app.settings.config.set_value("settings", "reduce", false)
	app.settings.config.set_value("settings", "camera", 6.0)
	app.settings.apply(app.world)
	app.menu()
	await RenderingServer.frame_post_draw
	var size := Vector2i(viewport.get_texture().get_size())
	var renderer := RenderingServer.get_current_rendering_method()
	print("RENDER ", renderer, " ", RenderingServer.get_current_rendering_driver_name(),
			" ", size, " scale ", viewport.scaling_3d_scale, " MSAA ", viewport.msaa_3d)
	if size != TARGET or viewport.scaling_3d_scale != 1.0 or viewport.msaa_3d != Viewport.MSAA_4X:
		push_error("Resolução ou qualidade incompatível com a referência.")
		get_tree().quit(1)
		return
	await measure("menu")
	app.setup()
	var config: MatchConfig = app.screen.get_child(0).configuration()
	config.rosa_starts = true
	config.seed_value = 42
	await app.start_match(config)
	var hud: GameHud = app.screen.get_child(0)
	await measure("tabuleiro")
	hud._execute(hud.game.roll_dice)
	await measure("rotas")
	hud._notes()
	await measure("bloco")
	hud._close_drawer()
	hud.hud.hide()
	hud.highlights.clear()
	for id: StringName in AssetRegistry.board.rooms:
		_previous = Time.get_ticks_usec()
		RenderingServer.frame_post_draw.connect(_record_change)
		app.world.transitions.request(id)
		await app.world.transitions.enter(hud.game.state, &"", 1.0)
		RenderingServer.frame_post_draw.disconnect(_record_change)
		await measure(id)
		_previous = Time.get_ticks_usec()
		RenderingServer.frame_post_draw.connect(_record_change)
		await app.world.transitions.leave(1.0)
		RenderingServer.frame_post_draw.disconnect(_record_change)
	report("transicoes", change_times)
	AudioManager.stop()
	for i in range(60):
		await get_tree().process_frame
	print("BENCH_DONE ", renderer, " media_60=", not below_target, " p95_16.67ms=", not slow_frames)
	get_tree().quit(int(below_target or (slow_frames and "--strict" in args)))


func _record_change() -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - _previous) / 1000.0
	if ms > 33.34:
		var active := app.world.transitions.active
		print("Pico %.2f ms em %s" % [ms, active.room_id if active else &"tabuleiro"])
	change_times.append(ms)
	_previous = now


func measure(label: String) -> void:
	for i in range(35):
		await RenderingServer.frame_post_draw
	var times: Array[float] = []
	var previous := Time.get_ticks_usec()
	for i in range(samples):
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		times.append((now - previous) / 1000.0)
		previous = now
	report(label, times)


func report(label: String, times: Array[float]) -> void:
	times.sort()
	var n := times.size()
	var fps: float = 1000.0 * n / times.reduce(func(a: float, b: float) -> float: return a + b, 0.0)
	var p95 := times[ceili(n * 0.95) - 1]
	below_target = below_target or fps < 60.0
	slow_frames = slow_frames or p95 > BUDGET
	var details := ""
	if label != "transicoes":
		details = " draws %d primitivas %d" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)]
	print("%s %.1f FPS p50 %.2f p95 %.2f p99 %.2f max %.2f n=%d%s" % [
			label, fps, times[n / 2], p95, times[ceili(n * 0.99) - 1], times.back(), n, details])
