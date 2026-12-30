class_name BoardWorld
extends Node3D

signal door_approached(room_id: StringName, door: Door3D)
signal presentation_finished

const Phase = GameController.TurnPhase
var board := BoardBuilder3D.new()
var rig := CameraRig3D.new()
var game := GameController.new()
var transitions := RoomTransitionManager.new()
var visiting := false
@export var preview_mode := true
var reduce_motion := false:
	set(value):
		if value and not reduce_motion and is_node_ready():
			rig.select_view(rig.preset)
			rig.snap_to_target()
		reduce_motion = value
var running := false
var busy := false
var animation_speed := 1.0
var _delay := 0.0
var _demo_door: Door3D
var _room_touches: Dictionary = {}
var _room_pinch := 0.0
var _room_dragged := false
var _room_touch_start := Vector2.ZERO


func _ready() -> void:
	rig.name = "CameraRig"
	add_child(rig)
	board.name = "BoardRoot"
	add_child(board)
	board.build(AssetRegistry.board, rig.camera)
	Atmosphere.particles(board, "Dust", Vector3(0, 1.8, 0), Vector3(14, 1.6, 14), Color("#ffd49599"), 185, 6, 0.19)
	transitions.name = "RoomTransitionManager"
	add_child(transitions)
	transitions.setup(board, rig, [$Moon, $Key])
	game.name = "GameController"
	add_child(game)
	game.pawn_moved_along_path.connect(_walk)
	game.pawn_teleported_secret.connect(_passage)
	game.pawn_and_weapon_summoned.connect(_summon)
	game.turn_started.connect(_present_turn.unbind(2))
	game.reachable_targets_ready.connect(_targets)
	game.match_started.connect(_reset_poses)
	game.player_eliminated.connect(_on_elimination)
	game.game_over.connect(_on_finish)
	if preview_mode:
		start_preview()
		add_child(PreviewControls.new())


func resume_match(saved: MatchState) -> void:
	game.restore(saved)
	present_restored()
# Também usado ao retomar uma partida online, cujo estado já foi aplicado ao motor.
func present_restored() -> void:
	# Só o jogador da vez recebe rotas. Quem assiste retoma a câmera do turno.
	if game.state.phase == Phase.SELECTING_MOVE and game.is_local_turn():
		board.sync(game.state)
		var targets := game.movement_targets()
		var cells: Array[Vector2i] = []
		cells.assign(targets.corridor_paths.keys())
		var rooms: Array[StringName] = []
		rooms.assign(targets.room_entries.keys())
		_targets(cells, rooms)
	else:
		_present_turn()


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


func _auto_camera() -> bool:
	return not reduce_motion and (not preview_mode or running)


func _present_turn() -> void:
	var state := game.state
	board.sync(state)
	_delay = (2.0 if state.room() != &"" else 0.58) / animation_speed
	if not transitions.active and state.room().is_empty() and not _auto_camera():
		return
	busy = true
	if transitions.active and transitions.active.room_id == state.room():
		transitions.active.sync(state, state.active().suspect_id)
		if not _auto_camera():
			transitions.active.inspect(0, 1)
	else:
		if transitions.active:
			await transitions.leave(animation_speed)
		if _auto_camera():
			if state.room().is_empty():
				rig.follow_pawn(board.pawns[state.active().suspect_id])
			else:
				rig.focus_room(board.rooms[state.room()].position)
			await rig.travel(animation_speed)
		if not state.room().is_empty():
			transitions.request(state.room())
			await transitions.enter(state, &"", animation_speed)
	if transitions.active and _auto_camera():
		await transitions.active.focus_player(state.active().suspect_id, animation_speed)
	_complete()


func _reset_poses(_players: Array[PlayerState], _weapons: Dictionary) -> void:
	for pawn: Pawn3D in board.pawns.values():
		pawn.animate(&"Idle")


func _result_pose(index: int, clip: StringName) -> void:
	if index < 0 or index >= game.state.players.size():
		return
	var id := game.state.players[index].suspect_id
	board.pawns[id].animate(clip)
	if transitions.active:
		transitions.active.play_character(id, clip)


func _on_elimination(index: int, _guess: Dictionary) -> void:
	_result_pose(index, &"Eliminated")


func _on_finish(winner: int, _solution: Dictionary, _reason: String) -> void:
	running = false
	_result_pose(winner, &"Celebrate")
	if transitions.active:
		busy = true
		await transitions.leave(animation_speed)
		busy = false
		presentation_finished.emit()
	board.sync(game.state)
	rig.select_view(rig.preset)


func _targets(cells: Array[Vector2i], rooms: Array[StringName]) -> void:
	var state := game.state
	if game.is_local_turn() and not preview_mode:
		if not state.room().is_empty():
			for exit: RoomData.Door in board.rooms[state.room()].data.doors:
				if exit.outside in cells:
					preview_exit(exit.outside)
					break
		# Reserve espaço para as casas, placas das portas e controles do HUD.
		var origin := BoardLayout.grid_to_world(state.cell()) if state.room().is_empty() else board.rooms[state.room()].position
		var bounds := AABB(origin, Vector3.UP * 1.3)
		for cell in cells:
			bounds = bounds.expand(BoardLayout.grid_to_world(cell))
		var entries: Dictionary = game.movement_targets().room_entries
		for room in rooms:
			bounds = bounds.expand(BoardLayout.grid_to_world(entries[room].back(), 2.28))
		rig.frame_routes(bounds.grow(0.5))
		if reduce_motion:
			rig.snap_to_target()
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


func preview_exit(first_cell: Vector2i) -> void:
	# O peão continua dentro da sala até a confirmação. Mostre-o na soleira
	# da saída usada pela rota, sem ocupar a primeira casa do corredor.
	var room := game.state.room()
	if room.is_empty():
		return
	for exit: RoomData.Door in board.rooms[room].data.doors:
		if exit.outside == first_cell:
			board.rooms[room].previewing_exit = true
			var pawn := board.pawns[game.state.active().suspect_id]
			pawn.position = BoardLayout.grid_to_world(exit.cell, 0.10)
			pawn.face(BoardLayout.grid_to_world(exit.outside, 0.10))
			pawn.show()
			return


func _summon(suspect: StringName, weapon: StringName, room: StringName) -> void:
	board.sync(game.state)
	if transitions.active and transitions.active.room_id == room:
		busy = true
		await transitions.active.present_suggestion(game.state, suspect, weapon, animation_speed)
		_complete()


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
	if transitions.active:
		await transitions.leave(animation_speed)
	var pawn := board.pawns[id]
	var origin := game.state.active().last_room_left_this_turn
	for door: Door3D in board.doors.values():
		door.highlight(false)
	if origin != &"":
		for exit_door: Door3D in board.doors.values():
			if exit_door.room_id == origin and exit_door.data.outside == path[0]:
				if _auto_camera():
					rig.door_entry_push(exit_door)
					await rig.travel(animation_speed)
				await exit_door.set_open(true, 0.48 / animation_speed).finished
				pawn.position = BoardLayout.grid_to_world(exit_door.data.cell, 0.06)
				pawn.show()
				if _auto_camera():
					rig.follow_pawn(pawn, rig.yaw)
				await pawn.walk(BoardLayout.grid_to_world(path.pop_front()), 0.23 / animation_speed).finished
				pawn.animate(&"Idle")
				exit_door.set_open(false, 0.42 / animation_speed)
				break
	if _auto_camera():
		rig.follow_pawn(pawn)
		await rig.travel(animation_speed)
	for cell: Vector2i in path:
		var point := BoardLayout.grid_to_world(cell)
		if board.doors.has(cell) and entered != &"":
			var door := board.doors[cell]
			pawn.face(point)
			pawn.animate(&"Idle")
			if rig.cinematic:
				rig.door_entry_push(door)
				await rig.travel(animation_speed)
			pawn.animate(&"OpenDoor", 1.05 / animation_speed)
			transitions.request(entered)
			door_approached.emit(entered, door)
			await door.set_open(true, 1.05 / animation_speed).finished
			await pawn.walk(point + Vector3.UP * 0.06, 0.29 / animation_speed).finished
			pawn.hide()
			await transitions.enter(game.state, id, animation_speed)
			door.set_open(false, 0.0)
		else:
			await pawn.walk(point, 0.19 / animation_speed).finished
	pawn.animate(&"Idle")
	_complete()


func _passage(id: StringName, origin: StringName, target: StringName) -> void:
	busy = true
	if transitions.active:
		await transitions.passage(target, game.state, id, animation_speed)
		_complete()
		return
	transitions.request(target, true)
	var source := board.rooms[origin].hatch
	var destination := board.rooms[target].hatch
	var pawn := board.pawns[id]
	var start := source.global_position + Vector3.UP * 0.14
	var finish := destination.global_position + Vector3.UP * 0.14
	pawn.position = start
	pawn.show()
	if _auto_camera():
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
	await transitions.enter(game.state, id, animation_speed, board.rooms[target].data.passage_color.darkened(0.38))
	_complete()


func _complete() -> void:
	board.sync(game.state)
	if transitions.active and _auto_camera():
		rig.focus_room(board.rooms[transitions.active.room_id].position)
	elif rig.cinematic and not _auto_camera():
		rig.select_view(rig.preset)
	busy = false
	_delay = 0.56 / animation_speed
	if transitions.active and game.state.phase in [Phase.SUGGESTION_PHASE, Phase.TURN_START]:
		_delay = 2.0 / animation_speed
	presentation_finished.emit()


func reset_inspection() -> void:
	if _demo_door:
		_demo_door.set_open(false, 0.3)
		_demo_door = null
		rig.select_view(rig.preset)


func toggle_preview() -> void:
	if visiting or (busy and game.state.phase == Phase.GAME_OVER):
		return
	reset_inspection()
	if game.state.phase == Phase.GAME_OVER:
		start_preview()
	running = not running
	if running and not busy and not transitions.active and _auto_camera():
		_present_turn()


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
		AudioManager.door(false)
		door.set_open(true)


# A visita livre nunca envia comandos ao motor.
func visit_door(door: Door3D) -> void:
	if busy or running or transitions.active:
		return
	busy = true
	visiting = true
	transitions.request(door.room_id)
	rig.door_entry_push(door)
	await door.set_open(true, 1.05 / animation_speed).finished
	await transitions.enter(game.state, &"", animation_speed)
	door.set_open(false, 0.0)
	_complete()


func visit_passage() -> void:
	if busy or running or not transitions.active or not transitions.active.hatch:
		return
	if not visiting:
		game.use_secret_passage()
		return
	busy = true
	var target := board.rooms[transitions.active.room_id].data.secret_target
	await transitions.passage(target, game.state, &"", animation_speed)
	_complete()


func return_to_board() -> void:
	if busy or not visiting:
		return
	busy = true
	await transitions.leave(animation_speed)
	visiting = false
	_complete()


func _inside_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			return_to_board()
		elif event.keycode == KEY_SPACE:
			toggle_preview()
	if busy or not transitions.active:
		return
	var room := transitions.active
	if event is InputEventScreenTouch:
		if event.pressed:
			_room_touches[event.index] = event.position
			if _room_touches.size() == 1:
				_room_touch_start = event.position
				_room_dragged = false
			elif _room_touches.size() == 2:
				var pts := _room_touches.values()
				_room_pinch = (pts[0] as Vector2).distance_to(pts[1] as Vector2)
				_room_dragged = true
		else:
			if _room_touches.size() == 1 and not _room_dragged and room.hit_hatch(event.position):
				visit_passage()
			_room_touches.erase(event.index)
			if _room_touches.size() < 2:
				_room_pinch = 0.0
			if _room_touches.is_empty():
				_room_dragged = false
		return
	elif event is InputEventScreenDrag:
		_room_touches[event.index] = event.position
		if _room_touches.size() == 1:
			if not _room_dragged and event.position.distance_to(_room_touch_start) > 10.0:
				_room_dragged = true
			if _room_dragged:
				room.inspect(-event.relative.x * 0.0055, 1)
		elif _room_touches.size() >= 2:
			var pts := _room_touches.values()
			var dist := (pts[0] as Vector2).distance_to(pts[1] as Vector2)
			if _room_pinch > 10.0 and dist > 10.0:
				room.inspect(0, clampf(_room_pinch / dist, 0.78, 1.28))
			_room_pinch = dist
			_room_dragged = true
		return
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
		room.inspect(-event.relative.x * 0.005, 1)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT and not _room_dragged and room.hit_hatch(event.position):
			visit_passage()
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			room.inspect(0, 0.92)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			room.inspect(0, 1.09)


func _unhandled_input(event: InputEvent) -> void:
	if not preview_mode:
		if transitions.active and not busy and not event is InputEventKey and not (
				event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT):
			_inside_input(event)
		return
	if transitions.active or visiting:
		_inside_input(event)
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_SPACE:
				toggle_preview()
			KEY_R, KEY_HOME, KEY_TAB, KEY_ESCAPE:
				reset_inspection()
				if event.keycode == KEY_ESCAPE:
					rig.select_view(rig.preset)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if rig.is_touch_dragging():
			return
		var ray := rig.camera.project_ray_origin(event.position)
		var direction := rig.camera.project_ray_normal(event.position)
		for door: Door3D in board.doors.values():
			var local_ray := door.to_local(ray)
			var local_dir := door.global_basis.inverse() * direction
			var panel := AABB(Vector3(-0.5, 0, -0.1), Vector3(1, 1.7, 0.2))
			if panel.intersects_ray(local_ray, local_dir) != null:
				visit_door(door)
				return
		var hit: Variant = Plane(Vector3.UP, 0).intersects_ray(ray, direction)
		if hit != null:
			var cell := BoardLayout.world_to_grid(hit)
			for door: Door3D in board.doors.values():
				if door.data.outside == cell or door.data.cell == cell:
					visit_door(door)
					return
