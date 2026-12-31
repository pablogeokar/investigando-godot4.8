extends Node

@onready var world: BoardWorld = $World
@onready var board: BoardBuilder3D = world.board
var failures := 0


func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)


func _ready() -> void:
	# Cliques ou atalhos da janela não devem pausar a simulação automatizada.
	get_viewport().gui_disable_input = true
	world.set_process_unhandled_input(false)
	await get_tree().process_frame
	check(_layout(), "Construção interrompida.")
	_check_weapons()
	check(await _portals(), "Animação interrompida.")
	await _follow_camera()
	check(await _movement(), "Movimento interrompido.")
	check(await _camera(), "Câmera interrompida.")
	if "--extended" in OS.get_cmdline_user_args():
		check(await _full_preview(), "Simulação visual interrompida.")
	if failures == 0:
		print("Fase 3 aprovada. 341 ladrilhos, 11 maquetes, 16 portas, 4 alçapões, 8 peões e 3 vistas.")
	get_tree().quit(0 if failures == 0 else 1)


func _check_weapons() -> void:
	var state := world.game.snapshot()
	var original := board.weapons.duplicate()
	check(original.size() == 8, "Oito armas na maquete.")
	for room: RoomExterior3D in board.rooms.values():
		for id: StringName in state.weapons:
			state.weapons[id] = room.data.id
		board.sync(state)
		var occupied: Array[Vector2] = []
		for id: StringName in state.weapons:
			var prop := board.weapons[id]
			check(prop == original[id] and prop.weapon_id == id and prop.get_parent() == room,
					"Arma duplicada ou fora da sala " + id)
			check(prop.scale.is_equal_approx(Vector3.ONE * Pawn3D.MODEL_SCALE),
					"Arma fora da escala dos peões " + id)
			var table := prop.find_child("SideTable", true, false) as MeshInstance3D
			check(table != null, "Mesa ausente em " + room.data.id)
			if table:
				var bounds := table.get_aabb()
				var foot := room.to_local(table.to_global(bounds.position))
				var top := room.to_local(table.to_global(bounds.end))
				check(absf(foot.y - 0.067) < 0.002 and absf(top.y - prop.position.y) < 0.002,
						"Mesa desalinhada com o piso ou com a arma em " + room.data.id)
			var point := Vector2(prop.position.x, prop.position.z)
			var edge := Vector2(room.data.bounds.size) * 0.5 - point.abs()
			check(minf(edge.x, edge.y) >= 0.36, "Arma fora da maquete " + id)
			for other: Vector2 in occupied:
				check(point.distance_to(other) >= 0.72, "Armas sobrepostas em " + room.data.id)
			occupied.append(point)
			if room.hatch:
				var hatch := room.hatch.position
				check(point.distance_to(Vector2(hatch.x, hatch.z)) >= 0.94,
						"Arma sobre o alçapão de " + room.data.id)
	state.weapons.erase(&"faca")
	board.sync(state)
	check(not board.weapons.has(&"faca") and board.weapons.size() == 7, "Remoção de arma.")
	board.sync(world.game.state)
	for id: StringName in world.game.state.weapons:
		check(board.weapons[id].get_parent() == board.rooms[world.game.state.weapons[id]],
				"Restauração da arma " + id)


func _check_character(pawn: Pawn3D) -> void:
	var model := pawn.model
	var rig := model.find_children("*", "Skeleton3D", true, false)
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	check(rig.size() == 1 and not meshes.is_empty(), "Modelo incompleto de %s." % pawn.id)
	if rig.size() != 1:
		return
	var skeleton := rig[0] as Skeleton3D
	for side in range(2):
		var arm := skeleton.find_bone("arm%d" % side)
		var forearm := skeleton.find_bone("forearm%d" % side)
		check(arm >= 0 and forearm >= 0 and skeleton.get_bone_parent(forearm) == arm,
				"Articulação do cotovelo %d de %s." % [side, pawn.id])
		var wrist := skeleton.find_bone("wrist%d" % side)
		check(wrist >= 0 and skeleton.get_bone_parent(wrist) == forearm, "Punho de %s." % pawn.id)
		for digit: String in ["thumb", "index", "middle", "ring", "little"]:
			var parent := wrist
			for joint_index in range(3):
				var key := "%s%d_%d" % [digit, side, joint_index]
				var bone := skeleton.find_bone(key)
				check(bone >= 0 and skeleton.get_bone_parent(bone) == parent,
						"Falange %s de %s." % [key, pawn.id])
				parent = bone
	var grip := skeleton.find_bone("accessory")
	var holders := {&"dona_branca": 0, &"delegado_moura": 0, &"professor_lima": 1,
			&"dra_verde": 1, &"madame_violeta": 1}
	if holders.has(pawn.id):
		check(grip >= 0 and skeleton.get_bone_parent(grip) == skeleton.find_bone("wrist%d" % holders[pawn.id]),
				"Acessório sem apoio no punho de %s." % pawn.id)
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
		if clip in [&"OpenDoor", &"Suggest"]:
			var active := 1 if clip == &"Suggest" else 0
			if holders.has(pawn.id):
				active = 1 - int(holders[pawn.id])
			elif pawn.id == &"sr_marinho":
				active = 0
			var joint := skeleton.find_bone("forearm%d" % active)
			if joint >= 0:
				var rest := skeleton.get_bone_rest(joint).basis.get_rotation_quaternion()
				check(rest.angle_to(skeleton.get_bone_pose_rotation(joint)) > 0.15,
						"Cotovelo imóvel em " + label)
			for digit: String in ["thumb", "index", "middle", "ring", "little"]:
				for segment in range(3):
					var bone := skeleton.find_bone("%s%d_%d" % [digit, active, segment])
					if bone >= 0:
						var rest := skeleton.get_bone_rest(bone).basis.get_rotation_quaternion()
						check(rest.angle_to(skeleton.get_bone_pose_rotation(bone)) > 0.01,
								"Falange imóvel em %s / %s / %d." % [label, digit, segment])
			if clip == &"Suggest":
				var index := skeleton.find_bone("index%d_1" % active)
				var middle := skeleton.find_bone("middle%d_1" % active)
				if index >= 0 and middle >= 0:
					var index_angle := skeleton.get_bone_rest(index).basis.get_rotation_quaternion().angle_to(
							skeleton.get_bone_pose_rotation(index))
					var middle_angle := skeleton.get_bone_rest(middle).basis.get_rotation_quaternion().angle_to(
							skeleton.get_bone_pose_rotation(middle))
					check(middle_angle - index_angle > 0.08, "Indicador sem movimento independente em " + label)
			if pawn.id == &"dona_branca":
				var rib := skeleton.find_bone("rib_12")
				check(rib >= 0 and skeleton.get_bone_parent(rib) == grip and
						not skeleton.get_bone_pose(rib).is_equal_approx(skeleton.get_bone_rest(rib)),
						"Leque sem articulação em " + label)
		if grip >= 0:
			for progress: float in [0.0, 0.25, 0.5, 0.75, 1.0]:
				player.seek(animation.length * progress, true)
				check(skeleton.get_bone_pose(grip).is_equal_approx(skeleton.get_bone_rest(grip)),
						"Objeto solto em " + label)
		if loop:
			for track in animation.get_track_count():
				if animation.track_get_type(track) == Animation.TYPE_ROTATION_3D:
					var start := animation.rotation_track_interpolate(track, 0.0)
					var end := animation.rotation_track_interpolate(track, animation.length - 0.0001)
					check(start.angle_to(end) < 0.015, "Salto de rotação em " + label)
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
		var furniture := facade.get_node_or_null("Furniture")
		check(furniture != null and furniture.scene_file_path.get_file() == str(room.id) + ".glb"
				and not furniture.find_children("*", "MeshInstance3D", true, false).is_empty(),
				"Mobiliário de " + room.display_name)
		if furniture:
			for prefix: String in ["Floor_", "Walls_", "Furnishings_"]:
				var part := furniture.get_node_or_null(prefix + str(room.id)) as MeshInstance3D
				check(part != null and part.mesh != null, prefix + str(room.id))
			if room.id == &"jardim_de_inverno":
				check(furniture.get_node_or_null("Canopy") is MeshInstance3D, "Vidros da estufa.")
			if room.id == &"salao_de_festas":
				check(furniture.find_children("Sconce*", "Node3D", false, false).size() == 6,
						"Arandelas do salão.")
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


func _follow_camera() -> void:
	var game := world.game
	var initial := game.snapshot()
	var rig := world.rig
	world.preview_mode = false
	world.resume_match(initial)
	await world.presentation_finished
	var pawn := board.pawns[game.state.active().suspect_id]
	check(rig.tracking == pawn and rig.distance < 7.0, "Retomar com foco próximo no jogador.")
	var mouse := InputEventMouseMotion.new()
	mouse.relative = Vector2(40, 20)
	rig._unhandled_input(mouse)
	check(rig.tracking == pawn, "Mover o cursor não deve desligar o acompanhamento.")

	game.state.active().is_ai = false
	check(game.roll_dice(), "Rolagem para enquadrar as rotas.")
	var targets := game.movement_targets()
	rig.snap_to_target()
	var screen := get_viewport().get_visible_rect()
	for cell: Vector2i in targets.corridor_paths:
		check(screen.has_point(rig.camera.unproject_position(BoardLayout.grid_to_world(cell))), "Destino fora da tela.")
	for route: Array in targets.room_entries.values():
		check(screen.has_point(rig.camera.unproject_position(BoardLayout.grid_to_world(route.back(), 2.28))), "Entrada fora da tela.")
	var destination: Vector2i = targets.corridor_paths.keys().back()
	var start := pawn.position
	rig.select_view(CameraRig3D.View.BOARD_TOP)
	check(game.move_to(destination), "Caminhada após trocar a vista.")
	var steps := 0
	while world.busy:
		await get_tree().process_frame
		if not pawn.position.is_equal_approx(start):
			var center := rig.camera.unproject_position(pawn.position + CameraRig3D.PAWN_CENTER)
			check(center.distance_to(screen.get_center()) < screen.size.y * 0.18, "Peão fora de foco durante a caminhada.")
			steps += 1
	check(steps > 1 and rig.tracking == pawn and rig.distance < 7.0, "Manter o foco ao parar.")

	var previous := rig.position
	check(game.end_turn(), "Troca de jogador no corredor.")
	var next := board.pawns[game.state.active().suspect_id]
	var end := next.position + CameraRig3D.PAWN_CENTER
	check(world.busy and rig.position.is_equal_approx(previous), "A travessia deve começar no jogador anterior.")
	var crossed := false
	while world.busy:
		await get_tree().process_frame
		if rig.position.distance_to(previous) > 1 and rig.position.distance_to(end) > 1:
			crossed = true
	check(crossed and rig.tracking == next and rig.position.is_equal_approx(end), "Travessia até o próximo jogador.")
	world.reduce_motion = true
	check(not rig.tracking and not rig.cinematic, "Interromper o acompanhamento ao reduzir o movimento.")
	world.resume_match(initial)
	check(not world.busy and not rig.tracking, "Respeitar a redução de movimento.")
	world.reduce_motion = false
	world.preview_mode = true


func _movement() -> bool:
	world.preview_mode = false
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
	check(game.end_turn(), "Turno do suspeito convocado.")
	if world.busy:
		await world.presentation_finished
	var subject := world.transitions.active.characters[other].global_position + Vector3.UP
	var camera := get_viewport().get_camera_3d()
	check(camera.unproject_position(subject).distance_to(get_viewport().get_visible_rect().get_center()) < 1.0,
			"Foco no novo jogador dentro do mesmo cômodo.")
	check(game.use_secret_passage(), "Atalho pelo motor.")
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
	check(world.rig.tracking == board.pawns[id], "Retomar o acompanhamento após sair pela porta.")
	world.preview_mode = true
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
