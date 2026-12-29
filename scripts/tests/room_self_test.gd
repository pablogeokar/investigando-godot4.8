extends Node

@onready var world: BoardWorld = $World
@onready var manager: RoomTransitionManager = world.transitions
var failures := 0
var requests: Array[StringName] = []
var fallbacks: Array[StringName] = []
var changes: Array[StringName] = []
var direct := false


func check(value: bool, message: String) -> void:
	if not value:
		failures += 1
		push_error(message)


func _ready() -> void:
	await get_tree().process_frame
	world.animation_speed = 15.0
	manager.loading_started.connect(func(id: StringName) -> void: requests.append(id))
	manager.fallback_used.connect(func(id: StringName) -> void: fallbacks.append(id))
	manager.room_changed.connect(func(id: StringName) -> void: changes.append(id))
	check(manager.container.get_child_count() == 0 and not manager.active, "Sala carregada antes da visita.")
	check(await _tour(), "Visita interrompida.")
	check(await _occupancy(), "Ocupação interrompida.")
	check(await _fallback(), "Recuperação interrompida.")
	check(await _gameplay(), "Integração do motor interrompida.")
	await get_tree().process_frame
	if DisplayServer.get_name() != "headless":
		await get_tree().create_timer(1.1).timeout
	if failures == 0:
		print("Fase 4 aprovada. 11 salas, 16 entradas, 4 travessias, 16 posições por sala, palpite e recuperação.")
	get_tree().quit(0 if failures == 0 else 1)


func _process(_delta: float) -> void:
	check(manager.container.get_child_count() <= 1, "Mais de uma sala ativa.")
	if direct:
		check(not world.board.visible, "Tabuleiro exibido no meio da passagem.")


func _tour() -> bool:
	var state := world.game.state
	var turn := state.turn_number
	var pawns := state.pawn_cells.duplicate()
	var items := state.weapons.duplicate()
	var visited: Dictionary = {}
	var passages := 0
	var doors := 0
	for door: Door3D in world.board.doors.values():
		doors += 1
		world.visit_door(door)
		check(world.busy and door.opened and requests.back() == door.room_id, "Carga simultânea à abertura.")
		var count := requests.size()
		world.visit_door(door)
		world.toggle_preview()
		check(requests.size() == count and not world.running, "Transição concorrente.")
		await world.presentation_finished
		var room := manager.active
		check(room.room_id == door.room_id and room.has_contract(door.room_id), "Contrato de %s." % door.room_id)
		check(not room.placeholder and room.get_node("Geometry").get_child_count() > 0, "Sala vazia.")
		_check_interior(room)
		check(not world.board.visible and not world.board.can_process(), "Tabuleiro ativo durante a visita.")
		check(get_viewport().get_camera_3d() == room.get_node("Cameras/CAM_OVERVIEW"), "Câmera geral.")
		check(room.get_node("CharacterSlots").get_child_count() == 8, "Posições dos suspeitos.")
		check(room.get_node("WeaponSlots").get_child_count() == 8, "Posições das armas.")
		visited[room.room_id] = true
		var target := AssetRegistry.board.rooms[door.room_id].secret_target
		check(is_instance_valid(room.hatch) == (target != &""), "Alçapão incorreto.")
		if target != &"":
			passages += 1
			var previous : WeakRef = weakref(room)
			var point := get_viewport().get_camera_3d().unproject_position(room.hatch.global_position + Vector3.UP * 0.17)
			check(room.hit_hatch(point), "Alçapão não selecionável.")
			direct = true
			var index := changes.size()
			await world.visit_passage()
			direct = false
			check(changes.size() == index + 1 and changes.back() == target, "Transição direta.")
			check(previous.get_ref() == null, "Sala anterior retida na passagem.")
		var old : WeakRef = weakref(manager.active)
		await world.return_to_board()
		await get_tree().process_frame
		check(old.get_ref() == null and not manager.active, "Sala retida ao retornar.")
		check(world.board.can_process() and world.board.visible and world.rig.camera.current, "Retorno ao tabuleiro.")
	check(doors == 16 and passages == 4 and visited.size() == 11, "Cobertura da planta.")
	check(state.turn_number == turn and state.pawn_cells == pawns and state.weapons == items, "Visita modificou a partida.")
	check(fallbacks.is_empty(), "Uma sala definitiva precisou do substituto.")
	return true


func _check_interior(room: RoomSceneController) -> void:
	var id := str(room.room_id)
	var model := room.get_node("Geometry/Interior")
	check(model.scene_file_path == "res://assets/models/interiors/%s.glb" % id,
			"Interior diferente da maquete de " + id)
	check(room.has_node("DoorExit/HingePivot/Leaf_" + id), "Folha sem dobradiça em " + id)
	var wet := id in ["hall_central", "area_da_piscina", "jardim_de_inverno"]
	check(model.has_node("Water_" + id) == wet, "Lâmina de água de " + id)
	var left := model.get_node("LeftDisplay_" + id) as MeshInstance3D
	var right := model.get_node("RightDisplay_" + id) as MeshInstance3D
	var used: Dictionary = {}
	for weapon: Node3D in room.weapons.values():
		var slot := weapon.get_meta("slot") as Marker3D
		used[left if slot.position.x < 0 else right] = true
	check(left.visible == used.has(left), "Aparador esquerdo de " + id)
	check(right.visible == used.has(right), "Aparador direito de " + id)
	for i: int in range(8):
		var marker := room.get_node("WeaponSlots/SLOT_WEAPON_%02d" % (i + 1)) as Marker3D
		var display := left if marker.position.x < 0 else right
		var local := display.to_local(marker.global_position)
		var bounds := display.get_aabb()
		check(absf(local.y - bounds.end.y) < 0.01 and absf(local.x) + 0.36 <= bounds.size.x / 2
				and absf(local.z) + 0.385 <= bounds.size.z / 2,
				"Posição de arma fora do aparador em " + id)


func _occupancy() -> bool:
	var state := world.game.snapshot()
	var id := &"biblioteca"
	for suspect: StringName in AssetRegistry.board.spawns:
		state.place_in_room(suspect, id)
	for weapon: StringName in state.weapons:
		state.weapons[weapon] = id
	manager.request(id)
	await manager.enter(state, state.active().suspect_id, world.animation_speed)
	var room := manager.active
	check(room.characters.size() == 8 and room.weapons.size() == 8, "Lotação máxima.")
	_check_interior(room)
	for weapon: StringName in room.weapons:
		var prop := room.weapons[weapon]
		var mesh := prop.get_child(0).find_children("*", "MeshInstance3D", true, false)
		check(prop.get_child(0).scene_file_path == "res://assets/models/weapons/%s.glb" % weapon,
				"Modelo incorreto de " + weapon)
		check(mesh.size() == 1, "Malha da arma " + weapon)
		if mesh.size() == 1:
			var bounds: AABB = mesh[0].get_aabb()
			check(is_zero_approx(bounds.position.y) and bounds.size.x < 0.72
					and maxf(absf(bounds.position.z), absf(bounds.end.z)) < 0.385,
					"Arma fora do aparador " + weapon)
	var positions: Dictionary = {}
	for group: Dictionary in [room.characters, room.weapons]:
		for model: Node3D in group.values():
			check(model.scale.is_equal_approx(Vector3.ONE), "Escala diferente de 1:1.")
			check(not positions.has(model.position), "Duas peças no mesmo marcador.")
			positions[model.position] = true
	var stay := room.characters[&"srta_rosa"].position
	state.place_in_room(&"sr_marinho", &"cozinha")
	state.weapons[&"faca"] = &"cozinha"
	room.sync(state)
	check(room.characters.size() == 7 and room.weapons.size() == 7, "Não removeu peças ausentes.")
	check(room.characters[&"srta_rosa"].position == stay, "Alterou posição de ocupante.")
	# A última arma pode permanecer à direita mesmo quando a esquerda fica vazia.
	for weapon: StringName in room.weapons:
		if room.weapons[weapon].position.x < 0:
			state.weapons[weapon] = &"cozinha"
	room.sync(state)
	_check_interior(room)
	for weapon: StringName in room.weapons:
		state.weapons[weapon] = &"cozinha"
	room.sync(state)
	_check_interior(room)
	await manager.leave(world.animation_speed)
	return true


func _fallback() -> bool:
	manager.scene_paths[&"jardim_de_inverno"] = "res://scenes/rooms/missing.tscn"
	await world.visit_door(world.board.doors[Vector2i(13, 4)])
	check(manager.active.placeholder and manager.active.hatch != null, "Substituto sem passagem.")
	check(manager.active.get_node("Geometry").find_children("*", "Sprite3D", false, false).size() == 1, "Carta de reserva.")
	manager.scene_paths.clear()
	await world.visit_passage()
	check(manager.active.room_id == &"escritorio" and not manager.active.placeholder, "Recuperação.")
	await world.return_to_board()
	manager.scene_paths[&"hall_central"] = "res://scenes/board3d/door_3d.tscn"
	await world.visit_door(world.board.doors[Vector2i(10, 13)])
	check(manager.active.placeholder and not manager.active.hatch, "Cena sem contrato aceita.")
	await world.return_to_board()
	manager.scene_paths.clear()
	check(fallbacks == [&"jardim_de_inverno", &"hall_central"], "Uso inesperado de reserva.")
	return true


func _gameplay() -> bool:
	var game := world.game
	var state := game.state
	var actor := state.active().suspect_id
	state.pawn_cells[actor] = Vector2i(13, 5)
	world.board.sync(state)
	check(game.roll_dice() and game.move_to(&"jardim_de_inverno"), "Entrada real.")
	await world.presentation_finished
	var room := manager.active
	check(room.characters.has(actor) and state.phase == GameController.TurnPhase.SUGGESTION_PHASE, "Entrada do personagem.")
	var next := state.players[(state.current_index + 1) % state.players.size()].suspect_id
	check(game.suggest(next, &"faca"), "Palpite real.")
	await world.presentation_finished
	check(room.characters.has(next) and room.weapons.has(&"faca"), "Convocação ao vivo.")
	check(get_viewport().get_camera_3d() == room.get_node("Cameras/CAM_SUGGESTION"), "Enquadramento do palpite.")
	if state.pending:
		check(game.step_ai(), "Contestação.")
	check(game.end_turn() and game.use_secret_passage(), "Passagem pelo motor.")
	await world.presentation_finished
	check(manager.active.room_id == &"escritorio" and manager.active.characters.has(next), "Chegada pelo alçapão.")
	check(game.skip_suggestion() and game.end_turn(), "Saída ao passar a vez.")
	if world.busy:
		await world.presentation_finished
	check(world.board.visible and not manager.active, "Tabuleiro não restaurado.")
	return true
