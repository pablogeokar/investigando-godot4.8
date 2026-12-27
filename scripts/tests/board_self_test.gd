extends Node

@onready var world: BoardWorld = $World
@onready var board: BoardBuilder3D = world.board
var failures := 0


func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)


func _ready() -> void:
	await get_tree().process_frame
	check(_layout(), "Construção interrompida.")
	check(await _portals(), "Animação interrompida.")
	check(await _movement(), "Movimento interrompido.")
	check(await _camera(), "Câmera interrompida.")
	if "--extended" in OS.get_cmdline_user_args():
		check(await _full_preview(), "Simulação visual interrompida.")
	if failures == 0:
		print("Fase 3 aprovada. 341 ladrilhos, 11 maquetes, 16 portas, 4 alçapões, 8 peões e 3 vistas.")
	get_tree().quit(0 if failures == 0 else 1)


func _check_character(pawn: Pawn3D) -> void:
	var model := pawn.model
	var rig := model.find_children("*", "Skeleton3D", true, false)
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	check(rig.size() == 1 and not meshes.is_empty(), "Modelo incompleto de %s." % pawn.id)
	if meshes.size() == 1:
		var body := meshes[0] as MeshInstance3D
		var bounds := body.mesh.get_aabb()
		check(absf(bounds.position.y) < 0.005, "Pivô fora dos pés de %s." % pawn.id)
		check(bounds.size.y > 1.65 and bounds.size.y < 1.85, "Altura de %s." % pawn.id)
	var player := pawn.player
	check(player != null, "Sem AnimationPlayer em %s." % pawn.id)
	if not player:
		return
	for clip: StringName in [&"Idle", &"Walk", &"OpenDoor", &"Suggest", &"React", &"Eliminated", &"Celebrate"]:
		var label := "%s / %s" % [pawn.id, clip]
		check(player.has_animation(clip), "Clipe ausente em " + label)
		if not player.has_animation(clip):
			continue
		var animation := player.get_animation(clip)
		var loop: bool = clip in [&"Idle", &"Walk", &"Celebrate"]
		check((animation.loop_mode != Animation.LOOP_NONE) == loop, "Repetição de " + label)
		check(animation.get_track_count() > 0 and animation.length > 0.0, "Clipe vazio em " + label)
		player.play(clip)
		player.advance(animation.length * 0.5)
	player.play(&"RESET")
	player.advance(0.0)
	pawn.animate(&"Idle")


func _layout() -> bool:
	var layout := AssetRegistry.board
	var batch := board.tiles.multimesh
	var cells: Dictionary = {}
	check(board.tiles.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
			"Ladrilhos não precisam projetar sombras.")
	check(batch.instance_count == 341, "Quantidade de ladrilhos.")
	for i: int in range(batch.instance_count):
		var cell := board.corridor_cells[i]
		# O renderizador dummy não retém as transformações do MultiMesh.
		if DisplayServer.get_name() != "headless":
			var transform := batch.get_instance_transform(i)
			check(BoardLayout.world_to_grid(transform.origin) == cell, "Ladrilho deslocado na GPU.")
		check(not cells.has(cell) and layout.is_corridor(cell), "Ladrilho inválido em %s." % cell)
		cells[cell] = true
	check(board.rooms.size() == 11 and board.doors.size() == 16, "Locais e portas.")
	for room: RoomData in layout.rooms.values():
		var facade := board.rooms[room.id]
		var center := BoardLayout.grid_to_world(room.bounds.position).lerp(
				BoardLayout.grid_to_world(room.bounds.end - Vector2i.ONE), 0.5)
		check(facade.position.is_equal_approx(center), "Centro de " + room.display_name)
		check(facade.caption.text == room.display_name.to_upper(), "Grafia de " + room.display_name)
		for door: RoomData.Door in room.doors:
			var mesh := board.doors[door.cell]
			var outside := BoardLayout.grid_to_world(door.outside)
			var inside := BoardLayout.grid_to_world(door.cell)
			check(mesh.position.is_equal_approx(inside.lerp(outside, 0.5)), "Soleira.")
			check(mesh.global_basis.z.is_equal_approx(outside - inside), "Normal.")
			check(BoardLayout.world_to_grid(mesh.arrow.global_position) == door.outside, "Seta fora da casa.")
	check(board.pawns.size() == 8 and board.medallions.size() == 8, "Miniaturas.")
	for id: StringName in layout.spawns:
		_check_character(board.pawns[id])
		var start := BoardLayout.grid_to_world(layout.spawns[id])
		check(board.pawns[id].position == start and board.medallions[id].position == start, str(id))
		check(is_equal_approx(board.pawns[id].model.scale.x, 0.58), "Escala do peão.")
	for i: int in range(3):
		check(board.has_node("Frame/CardBack%d" % i), "Carta ausente na bandeja.")
	return true


func _portals() -> bool:
	var count := 0
	for room: RoomExterior3D in board.rooms.values():
		if room.hatch:
			count += 1
			check(BoardLayout.world_to_grid(room.hatch.global_position) == room.data.hatch_cell, "Alçapão.")
			check(board.rooms[room.hatch.target].hatch.target == room.data.id, "Destino de retorno.")
			room.hatch.open_lid(true, 0.08)
	for door: Door3D in board.doors.values():
		door.set_open(true, 0.08)
	await get_tree().create_timer(0.17).timeout
	check(count == 4, "Número de alçapões.")
	for room: RoomExterior3D in board.rooms.values():
		if room.hatch:
			check(room.hatch.pivot.rotation.x < -1.5, "Abertura do alçapão.")
			room.hatch.open_lid(false, 0.06)
	for door: Door3D in board.doors.values():
		var pivot: Node3D = door.get_node("HingePivot")
		check(door.get_node("WarmLight").visible, "Faltou luz durante a abertura.")
		check(is_equal_approx(pivot.rotation.y, PI / 2), "Abertura de 90 graus.")
		check(is_equal_approx(pivot.position.x, -0.44), "Eixo da dobradiça.")
		door.set_open(false, 0.05)
	await get_tree().create_timer(0.12).timeout
	for door: Door3D in board.doors.values():
		check(not door.get_node("WarmLight").visible, "Luz ociosa após fechar.")
		door.highlight(true)
		check(door.get_node("WarmLight").visible, "Destaque sem luz.")
		door.highlight(false)
		check(is_zero_approx(door.get_node("HingePivot").rotation.y), "Fechamento.")
	return true


func _movement() -> bool:
	world.animation_speed = 12.0
	var game := world.game
	var state := game.state
	var id := state.active().suspect_id
	state.pawn_cells[id] = Vector2i(13, 5)
	board.sync(state)
	var entries: Array[StringName] = []
	world.door_approached.connect(func(room: StringName, _door: Door3D) -> void: entries.append(room))
	check(game.roll_dice() and game.move_to(&"jardim_de_inverno"), "Entrada pelo motor.")
	await world.presentation_finished
	check(entries == [&"jardim_de_inverno"] and not board.pawns[id].visible, "Entrada visual.")
	check(board.rooms[state.room()].occupants.get_child_count() > 0, "Ocupação.")
	var other := state.players[(state.current_index + 1) % state.players.size()].suspect_id
	check(game.suggest(other, &"faca") and not board.pawns[other].visible, "Convocação.")
	if world.busy:
		await world.presentation_finished
	if state.pending:
		check(game.step_ai(), "Contestação da IA.")
	check(game.end_turn() and game.use_secret_passage(), "Atalho pelo motor.")
	await world.presentation_finished
	check(state.room() == &"escritorio" and not board.pawns[other].visible, "Transferência.")
	check(game.skip_suggestion() and game.end_turn(), "Fim do turno.")
	if world.busy:
		await world.presentation_finished
	id = state.active().suspect_id
	state.place_in_room(id, &"biblioteca")
	board.sync(state)
	check(game.roll_dice() and game.move_to(Vector2i(3, 22)), "Saída pelo motor.")
	await world.presentation_finished
	check(board.pawns[id].visible and board.pawns[id].position == BoardLayout.grid_to_world(Vector2i(3, 22)), "Saída visual.")
	world.toggle_preview()
	var turn := state.turn_number
	for i: int in range(600):
		await get_tree().process_frame
		if state.turn_number >= turn + 4 and not world.busy:
			break
	world.toggle_preview()
	check(state.turn_number >= turn + 4 and not world.running, "Execução e pausa da simulação.")
	return true


func _camera() -> bool:
	var rig := world.rig
	for view: int in CameraRig3D.View.values():
		rig.select_view(view as CameraRig3D.View)
		for frame: int in range(80):
			await get_tree().process_frame
		for x: int in [-1, 1]:
			for z: int in [-1, 1]:
				var screen := rig.camera.unproject_position(Vector3(15.8 * x, 0, 16.6 * z))
				check(get_viewport().get_visible_rect().has_point(screen), "Moldura cortada na vista %d." % view)
	world.inspect_door(board.doors[Vector2i(13, 4)])
	check(rig.cinematic and board.doors[Vector2i(13, 4)].opened, "Inspeção da porta.")
	world.reset_inspection()
	check(not rig.cinematic and not board.doors[Vector2i(13, 4)].opened, "Restaurar vista.")
	return true


func _full_preview() -> bool:
	world.animation_speed = 90
	world.toggle_preview()
	for i: int in range(9000):
		await get_tree().process_frame
		if not world.running and not world.busy:
			break
	check(world.game.state.phase == GameController.TurnPhase.GAME_OVER, "Simulação sem encerramento.")
	check(not world.busy, "Animação pendente.")
	for door: Door3D in board.doors.values():
		check(not door.opened, "Porta deixada aberta.")
	return true
