class_name BoardWorld
extends Node3D

signal door_approached(room_id: StringName, door: Door3D)
signal presentation_finished

const Phase = GameController.TurnPhase
var board := BoardBuilder3D.new()
var rig := CameraRig3D.new()
var game := GameController.new()
var running := false
var busy := false
var animation_speed := 1.0
var _delay := 0.0
var _demo_door: Door3D
var _manual_camera := false


func _ready() -> void:
	rig.name = "CameraRig"
	add_child(rig)
	board.name = "BoardRoot"
	add_child(board)
	board.build(AssetRegistry.board, rig.camera)
	game.name = "GameController"
	add_child(game)
	game.pawn_moved_along_path.connect(_walk)
	game.pawn_teleported_secret.connect(_passage)
	game.pawn_and_weapon_summoned.connect(_summon)
	game.turn_started.connect(_on_turn)
	game.reachable_targets_ready.connect(_targets)
	game.game_over.connect(_on_finish)
	start_preview()
	add_child(PreviewControls.new())


func start_preview() -> void:
	var config := MatchConfig.new()
	config.seed_value = 42
	for id: StringName in AssetRegistry.board.spawns:
		var player := PlayerSetup.new()
		player.name = AssetRegistry.cards[id].display_name
		player.suspect_id = id
		player.is_ai = true
		config.players.append(player)
	var error := game.start_match(config)
	if not error.is_empty():
		push_error(error)


func _on_turn(_index: int, _actions: Dictionary) -> void:
	board.sync(game.state)
	_delay = 0.58 / animation_speed


func _on_finish(_winner: int, _solution: Dictionary, _reason: String) -> void:
	running = false
	board.sync(game.state)
	rig.select_view(rig.preset)


func _targets(_cells: Array[Vector2i], rooms: Array[StringName]) -> void:
	var state := game.state
	var occupied := state.occupied()
	# Reserve o último passo para cruzar a soleira de cada porta.
	var approach := game.graph.compute_reachable_targets(state.room(), state.cell(),
			GameRules.total(state.dice) - 1, occupied, state.room())
	for door: Door3D in board.doors.values():
		var outside := door.data.outside
		var adjacent := state.room() == &"" and state.cell() == outside
		door.highlight(door.room_id in rooms and (adjacent or outside in approach.corridor_paths) and not occupied.has(outside))
	if state.room() != &"" and board.rooms[state.room()].hatch:
		board.rooms[state.room()].hatch.set_active(false)


func _summon(_suspect: StringName, _weapon: StringName, _room: StringName) -> void:
	board.sync(game.state)


func _process(delta: float) -> void:
	if not running or busy:
		return
	_delay -= delta
	if _delay <= 0:
		_delay = 0.36 / animation_speed
		if not game.step_ai():
			running = false


func _walk(id: StringName, path: Array[Vector2i], entered: StringName) -> void:
	busy = true
	var pawn := board.pawns[id]
	var origin := game.state.active().last_room_left_this_turn
	for door: Door3D in board.doors.values():
		door.highlight(false)
	if origin != &"":
		for exit_door: Door3D in board.doors.values():
			if exit_door.room_id == origin and exit_door.data.outside == path[0]:
				await exit_door.set_open(true, 0.48 / animation_speed).finished
				pawn.position = BoardLayout.grid_to_world(exit_door.data.cell, 0.06)
				pawn.show()
				await pawn.walk(BoardLayout.grid_to_world(path.pop_front()), 0.23 / animation_speed).finished
				exit_door.set_open(false, 0.42 / animation_speed)
				break
	if not _manual_camera:
		rig.follow_pawn(pawn)
	for cell: Vector2i in path:
		var point := BoardLayout.grid_to_world(cell)
		if board.doors.has(cell) and entered != &"":
			var door := board.doors[cell]
			pawn.face(point)
			pawn.animate(&"OpenDoor")
			if rig.cinematic:
				rig.door_entry_push(door)
			door_approached.emit(entered, door)
			await door.set_open(true, 1.05 / animation_speed).finished
			await pawn.walk(point + Vector3.UP * 0.06, 0.29 / animation_speed).finished
			pawn.hide()
			await door.set_open(false, 0.48 / animation_speed).finished
		else:
			await pawn.walk(point, 0.19 / animation_speed).finished
	pawn.animate(&"Idle")
	_complete()


func _passage(id: StringName, origin: StringName, target: StringName) -> void:
	busy = true
	var source := board.rooms[origin].hatch
	var destination := board.rooms[target].hatch
	var pawn := board.pawns[id]
	var start := source.global_position + Vector3.UP * 0.14
	var finish := destination.global_position + Vector3.UP * 0.14
	pawn.position = start
	pawn.show()
	if not _manual_camera:
		rig.follow_pawn(pawn)
	await source.open_lid(true, 0.6 / animation_speed).finished
	await create_tween().tween_property(pawn, "position:y", -1.3, 0.39 / animation_speed).finished
	pawn.hide()
	source.open_lid(false, 0.45 / animation_speed)
	rig.tracking = null
	var flight := create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	flight.tween_method(rig.secret_passage_arc.bind(start, finish), 0.0, 1.0, 1.42 / animation_speed)
	await flight.finished
	await destination.open_lid(true, 0.5 / animation_speed).finished
	pawn.position = finish - Vector3.UP * 1.45
	pawn.show()
	await create_tween().tween_property(pawn, "position", finish, 0.49 / animation_speed).finished
	await destination.open_lid(false, 0.45 / animation_speed).finished
	_complete()


func _complete() -> void:
	board.sync(game.state)
	if rig.cinematic:
		rig.select_view(rig.preset)
	busy = false
	_delay = 0.56 / animation_speed
	presentation_finished.emit()


func reset_inspection() -> void:
	_manual_camera = false
	if _demo_door:
		_demo_door.set_open(false, 0.3)
		_demo_door = null
		rig.select_view(rig.preset)


func toggle_preview() -> void:
	reset_inspection()
	if game.state.phase == Phase.GAME_OVER:
		start_preview()
	running = not running


func inspect_door(door: Door3D) -> void:
	if running or busy:
		return
	if _demo_door:
		_demo_door.set_open(false, 0.56)
	if door == _demo_door:
		_demo_door = null
		rig.select_view(rig.preset)
	else:
		_demo_door = door
		rig.door_entry_push(door)
		door.set_open(true)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_SPACE:
				toggle_preview()
			KEY_R, KEY_HOME, KEY_TAB, KEY_ESCAPE:
				reset_inspection()
				if event.keycode == KEY_ESCAPE:
					rig.select_view(rig.preset)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var ray := rig.camera.project_ray_origin(event.position)
		var direction := rig.camera.project_ray_normal(event.position)
		for door: Door3D in board.doors.values():
			var local_ray := door.to_local(ray)
			var local_dir := door.global_basis.inverse() * direction
			var panel := AABB(Vector3(-0.5, 0, -0.1), Vector3(1, 1.7, 0.2))
			if panel.intersects_ray(local_ray, local_dir) != null:
				inspect_door(door)
				return
		var hit: Variant = Plane(Vector3.UP, 0).intersects_ray(ray, direction)
		if hit != null:
			var cell := BoardLayout.world_to_grid(hit)
			for door: Door3D in board.doors.values():
				if door.data.outside == cell or door.data.cell == cell:
					inspect_door(door)
					return
	elif running and (event is InputEventMouseButton or event is InputEventGesture
			or (event is InputEventMouseMotion and event.button_mask != 0)):
		_manual_camera = true
