class_name RoomTransitionManager
extends Node

signal loading_started(id: StringName)
signal room_changed(id: StringName)
signal fallback_used(id: StringName)

const PLACEHOLDER = preload("res://scenes/rooms/_room_placeholder.tscn")
const BLACK := Color("#090912")
const TIMEOUT_MS := 15000
var active: RoomSceneController
var container := Node3D.new()
var scene_paths: Dictionary[StringName, String] = {}
var _board: BoardBuilder3D
var _rig: CameraRig3D
var _lights: Array[Node3D]
var _fade := ColorRect.new()
var _spinner := Label.new()
var _path: String
var _id: StringName
var _start: int


func setup(board: BoardBuilder3D, rig: CameraRig3D, lights: Array[Node3D]) -> void:
	_board = board
	_rig = rig
	_lights = lights
	container.name = "ActiveRoomContainer"
	get_parent().add_child(container)
	var layer := CanvasLayer.new()
	layer.layer = 10
	add_child(layer)
	layer.add_child(_fade)
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade.color = Color.TRANSPARENT
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_spinner)
	_spinner.text = "⚲"
	_spinner.add_theme_font_size_override("font_size", 48)
	_spinner.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_spinner.pivot_offset = _spinner.size * 0.5
	_spinner.hide()
	_spinner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	room_changed.connect(AudioManager.location)


func _process(delta: float) -> void:
	if _spinner.visible:
		_spinner.rotation += delta * 4.0


func request(id: StringName, secret := false) -> void:
	_id = id
	_start = Time.get_ticks_msec()
	_path = scene_paths.get(id, "res://scenes/rooms/%s.tscn" % id)
	if not ResourceLoader.exists(_path, "PackedScene") or ResourceLoader.load_threaded_request(_path, "PackedScene") != OK:
		_path = ""
	AudioManager.door(secret)
	loading_started.emit(id)


func _loaded_scene() -> PackedScene:
	# Sem renderização, o relógio da simulação pode avançar milhares de quadros
	# durante a leitura de um GLB. Aguarde a mesma requisição sem gastar quadros.
	if not _path.is_empty() and DisplayServer.get_name() == "headless":
		return ResourceLoader.load_threaded_get(_path) as PackedScene
	while not _path.is_empty() and Time.get_ticks_msec() - _start < TIMEOUT_MS:
		match ResourceLoader.load_threaded_get_status(_path):
			ResourceLoader.THREAD_LOAD_LOADED:
				_spinner.hide()
				return ResourceLoader.load_threaded_get(_path) as PackedScene
			ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				_spinner.show()
				await get_tree().process_frame
			ResourceLoader.THREAD_LOAD_FAILED, ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
				break
	_spinner.hide()
	return null


func _cover(color: Color, opacity: float, duration: float) -> void:
	_fade.color = Color(color, _fade.color.a)
	await create_tween().tween_property(_fade, "color:a", opacity, duration).finished


func _set_board(enabled: bool) -> void:
	_board.visible = enabled
	_board.process_mode = Node.PROCESS_MODE_INHERIT if enabled else Node.PROCESS_MODE_DISABLED
	_rig.process_mode = _board.process_mode
	for light: Node3D in _lights:
		light.visible = enabled
	if enabled:
		_rig.snap_to_target()
		_rig.camera.make_current()


func _remove_active() -> void:
	if active:
		container.remove_child(active)
		active.queue_free()
		active = null


func enter(state: MatchState, actor: StringName, speed: float, color := BLACK) -> void:
	var scene: PackedScene = await _loaded_scene()
	await _cover(color, 1.0, 0.21 / speed)
	_remove_active()
	_set_board(false)
	var instance: Node
	if scene and scene.can_instantiate():
		instance = scene.instantiate()
	if not instance is RoomSceneController or not instance.has_contract(_id):
		if instance:
			instance.free()
		instance = PLACEHOLDER.instantiate()
		fallback_used.emit(_id)
	active = instance
	active.room_id = _id
	container.add_child(active)
	active.sync(state, actor)
	room_changed.emit(_id)
	AudioManager.play("whoosh", 0.125)
	_cover(color, 0, 0.35 / speed)
	await active.enter(actor, color != BLACK, speed)
	_path = ""


func passage(target: StringName, state: MatchState, actor: StringName, speed: float) -> void:
	var tint := AssetRegistry.board.rooms[active.room_id].passage_color
	request(target, true)
	await active.open_hatch(true, 0.7 / speed).finished
	await enter(state, actor, speed, tint.darkened(0.38))


func leave(speed: float) -> void:
	if not active:
		return
	AudioManager.play("latch", 0.24, 0.83)
	await active.door(true, 0.39 / speed).finished
	await _cover(BLACK, 1, 0.19 / speed)
	_remove_active()
	_set_board(true)
	room_changed.emit(&"")
	AudioManager.play("whoosh", 0.14)
	await _cover(BLACK, 0, 0.29 / speed)
