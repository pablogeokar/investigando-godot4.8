class_name RoomSceneController
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
@export var room_id: StringName
@export var placeholder := false
@export var procedural := true
var characters: Dictionary[StringName, Node3D] = {}
var weapons: Dictionary[StringName, Node3D] = {}
var hatch: Node3D
var _interior: RoomFurnishings
var _overview: Transform3D
var _orbit := 0.0
var _zoom := 1.0
var _camera_motion: Tween
var _door_motion: Tween
var _hatch_motion: Tween
var _base_overview_fov := 47.0
var _wide_display := false
var _base_entry_fov := 58.0
var _base_suggestion_fov := 50.0


func _aspect() -> float:
	var sz := get_viewport().get_visible_rect().size
	if sz.x <= 1.0 or sz.y <= 1.0:
		return 16.0 / 10.0
	return sz.x / sz.y


func _sync_room_fov() -> void:
	var aspect := _aspect()
	var boost := 0.0
	if aspect < 1.0:
		boost = lerpf(21.0, 0.0, clampf((aspect - 0.45) / 0.55, 0.0, 1.0))
	var overview := get_node_or_null("Cameras/CAM_OVERVIEW") as Camera3D
	if overview:
		# Preserve a visão lateral na tela estreita e aproxime a mobília em paisagem.
		var crop := 0.0
		if _interior and not _wide_display:
			crop = 7.0 * smoothstep(1.0, 1.55, aspect)
		overview.fov = _base_overview_fov + boost - crop
	var entry := get_node_or_null("Cameras/CAM_ENTRY") as Camera3D
	if entry:
		entry.fov = _base_entry_fov + boost * 0.85
	var suggestion := get_node_or_null("Cameras/CAM_SUGGESTION") as Camera3D
	if suggestion:
		suggestion.fov = _base_suggestion_fov + boost * 0.9


func has_contract(id: StringName) -> bool:
	if not placeholder and room_id != id:
		return false
	for path: String in ["Geometry", "Lighting", "DoorExit/HingePivot"]:
		if not get_node_or_null(path) is Node3D:
			return false
	if not placeholder:
		if procedural and not RoomFurnishings.complete(self, id):
			return false
		var needs_hatch := AssetRegistry.board.rooms[id].secret_target != &""
		if has_node("SecretHatch") != needs_hatch:
			return false
		if needs_hatch and not get_node_or_null("SecretHatch/HingePivot") is Node3D:
			return false
	for key: String in ["ENTRY", "OVERVIEW", "SUGGESTION"]:
		if not get_node_or_null("Cameras/CAM_" + key) is Camera3D:
			return false
	for i: int in range(1, 9):
		if not get_node_or_null("CharacterSlots/SLOT_CHAR_%02d" % i) is Marker3D:
			return false
		if not get_node_or_null("WeaponSlots/SLOT_WEAPON_%02d" % i) is Marker3D:
			return false
	return true


func _ready() -> void:
	if room_id.is_empty():
		room_id = &"hall_central"
	var room := AssetRegistry.board.rooms[room_id]
	if placeholder:
		RoomArchitecture.new().build_placeholder(self, room)
	elif procedural:
		_interior = RoomFurnishings.new()
		_interior.setup(self, room_id)
		var overview: Camera3D = $Cameras/CAM_OVERVIEW
		overview.position = Vector3(0, 3.96, 9.1)
		overview.look_at(_focus())
		overview.fov = 47.0
		var entry: Camera3D = $Cameras/CAM_ENTRY
		entry.position = Vector3(-5.31, 2.47, 0.96)
		entry.look_at(Vector3(-0.35, 1.33, -3.57))
		entry.fov = 58.0
	if room.secret_target != &"":
		hatch = get_node_or_null("SecretHatch")
		if procedural:
			_build_hatch(room)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#11182e")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a2acca")
	env.ambient_light_energy = 0.35
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.76
	if _interior:
		var garden := room_id in [&"jardim_de_inverno", &"area_da_piscina"]
		env.ambient_light_color = Color("#a9bbd6") if garden else Color("#d4c6b7")
		env.ambient_light_energy = 0.54 if room_id == &"adega" else 0.62
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure = 0.86
		env.adjustment_enabled = true
		env.adjustment_contrast = 0.96
		env.adjustment_saturation = 0.84
	for camera: Camera3D in $Cameras.get_children():
		if camera.environment == null:
			camera.environment = env
	_base_overview_fov = $Cameras/CAM_OVERVIEW.fov
	_base_entry_fov = $Cameras/CAM_ENTRY.fov
	_base_suggestion_fov = $Cameras/CAM_SUGGESTION.fov
	_sync_room_fov()
	get_viewport().size_changed.connect(_sync_room_fov)
	_overview = $Cameras/CAM_OVERVIEW.transform
	$Cameras/CAM_OVERVIEW.make_current()


func _build_hatch(room: RoomData) -> void:
	if not hatch:
		hatch = Node3D.new()
		hatch.name = "SecretHatch"
		hatch.position = Vector3(4.9, 0, -1.25)
		add_child(hatch)
		var hinge := Node3D.new()
		hinge.name = "HingePivot"
		hinge.position.z = -0.75
		hatch.add_child(hinge)
	var k := K.new()
	k.disc(Vector3.UP * 0.045, 1.79, 0.089, room.passage_color)
	k.build(hatch)
	k.disc(Vector3(0, 0.12, 0.75), 1.51, 0.095, K.WOOD)
	for x: float in [-0.36, 0.36]:
		k.box(Vector3(x, 0.178, 0.75), Vector3(0.099, 0.039, 1.23), K.GOLD)
	k.build(hatch.get_node("HingePivot"))
	Atmosphere.particles(hatch, "Sparks", Vector3.UP * 0.24, Vector3(0.68, 0.02, 0.68), room.passage_color, 19, 1.6, 0.94)
	Atmosphere.halo(hatch, Vector3.UP * 0.35, Vector2(3.4, 1.64), Color(room.passage_color, 0.54), 0.13)
	var ring := K.surface(hatch, Vector3.UP * 0.21, Vector2.ONE * 2.19, preload("res://assets/shaders/secret_portal.gdshader"))
	ring.mesh.material.set_shader_parameter("tint", room.passage_color)
	var label := K.label(hatch, "⇄ " + AssetRegistry.board.rooms[room.secret_target].display_name,
			Vector3.UP * 0.61, 0.26, room.passage_color, 0)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.outline_size = 19


func sync(state: MatchState, featured: StringName = &"", item: StringName = &"") -> void:
	_sync_group(state.pawn_rooms, characters, $CharacterSlots, "characters", featured)
	_sync_group(state.weapons, weapons, $WeaponSlots, "weapons", item)
	if _interior:
		_interior.show_displays(weapons)
		# Reserve largura para as armas nas pontas dos aparadores.
		_wide_display = weapons.values().any(func(prop: Node3D) -> bool:
			return absf(prop.position.x) > 3.5)
		_sync_room_fov()


func _sync_group(locations: Dictionary, models: Dictionary[StringName, Node3D],
		slots: Node3D, folder: String, featured: StringName) -> void:
	var ids: Array[StringName] = []
	for id: StringName in locations:
		if locations[id] == room_id:
			ids.append(id)
	for id: StringName in models.keys():
		if id not in ids:
			models[id].free()
			models.erase(id)
	if featured in ids:
		ids.erase(featured)
		ids.push_front(featured)
	var prefix := "SLOT_CHAR_" if folder == "characters" else "SLOT_WEAPON_"
	var free: Array[Marker3D] = []
	for i: int in range(1, 9):
		free.append(slots.get_node(prefix + "%02d" % i))
	for model: Node3D in models.values():
		free.erase(model.get_meta("slot"))
	for i: int in range(ids.size()):
		var id := ids[i]
		if not models.has(id):
			var scene: PackedScene = load("res://scenes/%s/%s.tscn" % [folder, id])
			var model: Node3D = scene.instantiate()
			add_child(model)
			models[id] = model
			_play(model, &"Idle")
			var marker: Marker3D = free.pop_front()
			model.set_meta("slot", marker)
			model.global_transform = marker.global_transform
			if _interior and folder == "characters":
				K.surface(model, Vector3.UP * 0.004, Vector2(0.77, 0.54),
						preload("res://assets/shaders/room_contact.gdshader"))


func play_character(id: StringName, clip: StringName) -> void:
	if characters.has(id):
		_play(characters[id], clip)


func _play(model: Node3D, clip: StringName, duration := 0.0) -> void:
	var player := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if player and player.has_animation(clip):
		var rate := player.get_animation(clip).length / duration if duration > 0.0 else 1.0
		player.play(clip, minf(0.12, 0.12 / rate), rate)


func door(open: bool, duration: float) -> Tween:
	if _door_motion and _door_motion.is_valid():
		_door_motion.kill()
	_door_motion = create_tween().set_trans(Tween.TRANS_SINE)
	_door_motion.tween_property($DoorExit/HingePivot, "rotation:y", -PI / 2 if open else 0.0, duration)
	return _door_motion


func open_hatch(open: bool, duration: float) -> Tween:
	if _hatch_motion and _hatch_motion.is_valid():
		_hatch_motion.kill()
	_hatch_motion = create_tween().set_trans(Tween.TRANS_SINE)
	_hatch_motion.tween_property(hatch.get_node("HingePivot"), "rotation:x", -1.54 if open else 0.0, duration)
	return _hatch_motion


func enter(actor: StringName, secret: bool, speed: float) -> void:
	var entry: Camera3D = $Cameras/CAM_ENTRY
	var overview: Camera3D = $Cameras/CAM_OVERVIEW
	var initial := entry.transform
	var fov := entry.fov
	if secret and hatch:
		entry.position = Vector3(2.31, 2.89, 4.9)
		entry.look_at(hatch.global_position + Vector3.UP, Vector3.UP)
		hatch.get_node("HingePivot").rotation.x = -1.54
		open_hatch(false, 0.84 / speed)
	else:
		$DoorExit/HingePivot.rotation.y = -PI / 2
		door(false, 0.85 / speed)
	entry.make_current()
	_camera_motion = create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	_camera_motion.tween_property(entry, "transform", overview.transform, 1.32 / speed)
	_camera_motion.tween_property(entry, "fov", overview.fov, 1.32 / speed)
	if characters.has(actor):
		var model := characters[actor]
		var end := model.position
		model.position = end + Vector3(0, 0, -0.96)
		_play(model, &"Walk", 0.92 / speed)
		var walk := create_tween().set_trans(Tween.TRANS_SINE)
		for step: int in range(2):
			walk.tween_property(model, "position", end + Vector3(0, 0.025, -0.72 + 0.48 * step), 0.23 / speed)
			walk.tween_property(model, "position", end + Vector3(0, 0, -0.48 + 0.48 * step), 0.23 / speed)
			walk.tween_callback(AudioManager.step.bind(room_id))
		walk.tween_callback(_play.bind(model, &"Idle"))
	await _camera_motion.finished
	overview.make_current()
	entry.transform = initial
	entry.fov = fov
	_sync_room_fov()


func present_suggestion(state: MatchState, suspect: StringName, item: StringName, speed: float) -> void:
	sync(state, suspect, item)
	AudioManager.door(false)
	door(true, 0.34 / speed)
	var speaker := state.active().suspect_id
	if characters.has(speaker):
		_play(characters[speaker], &"Suggest", 1.03 / speed)
	if speaker != suspect:
		_play(characters[suspect], &"React", 1.03 / speed)
	var target := characters[suspect].global_position.lerp(weapons[item].global_position, 0.5)
	target.y = 0.96
	var separation := absf(characters[suspect].global_position.x - weapons[item].global_position.x)
	var aspect := _aspect()
	var max_dist := 10.5 if aspect < 1.0 else 7.15
	var distance := clampf((separation + 1.8) / (0.81 * aspect), 3.68, max_dist)
	await _approach(target, distance, speed)
	await door(false, 0.34 / speed).finished
	_play(characters[suspect], &"Idle")
	if characters.has(speaker):
		_play(characters[speaker], &"Idle")


func focus_player(id: StringName, speed: float) -> void:
	if characters.has(id):
		var narrow := 1.0 / clampf(_aspect(), 0.65, 1.0)
		await _approach(characters[id].global_position + Vector3.UP, 4.2 * narrow, speed)


func _approach(target: Vector3, distance: float, speed: float) -> void:
	var camera: Camera3D = $Cameras/CAM_SUGGESTION
	camera.global_transform = get_viewport().get_camera_3d().global_transform
	camera.make_current()
	var pose := Transform3D(Basis.IDENTITY, target + Vector3(0.0, distance * 0.34, distance)).looking_at(target)
	_camera_motion = create_tween().set_trans(Tween.TRANS_SINE)
	_camera_motion.tween_property(camera, "global_transform", pose, 0.69 / speed)
	await _camera_motion.finished


func _focus() -> Vector3:
	return Vector3(0, 1.36, -1.65) if _interior else Vector3(0, 1.45, -0.73)


func inspect(delta: float, zoom: float) -> void:
	var camera: Camera3D = $Cameras/CAM_OVERVIEW
	_orbit = clampf(_orbit + delta, -0.44, 0.44)
	_zoom = clampf(_zoom * zoom, 0.56, 1.0)
	var center := _focus()
	camera.position = center + (_overview.origin - center).rotated(Vector3.UP, _orbit) * _zoom
	camera.look_at(center, Vector3.UP)
	camera.make_current()


func hit_hatch(point: Vector2) -> bool:
	if not hatch:
		return false
	var camera := get_viewport().get_camera_3d()
	var hit: Variant = Plane(Vector3.UP, hatch.global_position.y + 0.17).intersects_ray(
			camera.project_ray_origin(point), camera.project_ray_normal(point))
	return hit != null and hatch.global_position.distance_to(hit) < 1.04
