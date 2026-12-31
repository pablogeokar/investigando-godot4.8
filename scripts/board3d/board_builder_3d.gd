class_name BoardBuilder3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const DOOR = preload("res://scenes/board3d/door_3d.tscn")

const DISPLAY := preload("res://assets/models/board/mesa_de_provas.glb")

var corridor_cells: Array[Vector2i] = []
var tiles := MultiMeshInstance3D.new()
var rooms: Dictionary[StringName, RoomExterior3D] = {}
var doors: Dictionary[Vector2i, Door3D] = {}
var pawns: Dictionary[StringName, Pawn3D] = {}
var medallions: Dictionary[StringName, Node3D] = {}
var weapons: Dictionary[StringName, WeaponProp3D] = {}
var _view: Camera3D
var _last_view := Transform3D.IDENTITY


func build(layout: BoardLayout, camera: Camera3D) -> void:
	_view = camera
	var frame := BoardFrame.new()
	frame.name = "Frame"
	add_child(frame)
	_corridors(layout)
	for room: RoomData in layout.rooms.values():
		var building := RoomExterior3D.new()
		add_child(building)
		building.setup(room)
		rooms[room.id] = building
		for entry: RoomData.Door in room.doors:
			var door: Door3D = DOOR.instantiate()
			door.name = "Door_%d_%d" % [entry.cell.x, entry.cell.y]
			add_child(door)
			door.setup(room.id, entry)
			doors[entry.cell] = door
	for id: StringName in layout.spawns:
		var p := BoardLayout.grid_to_world(layout.spawns[id])
		var card: CardData = AssetRegistry.cards[id]
		var base := Node3D.new()
		base.name = "Start_" + id
		base.position = p
		add_child(base)
		var kit := K.new()
		kit.disc(Vector3.UP * 0.008, 0.963, 0.016, K.GOLD)
		kit.disc(Vector3.UP * 0.018, 0.88, 0.009, card.accent_color)
		kit.build(base, null, false)
		K.label(base, card.display_name.get_slice(" ", 1).left(1), Vector3.UP * 0.027, 0.55)
		medallions[id] = base
		var pawn := Pawn3D.new()
		add_child(pawn)
		pawn.setup(card)
		pawn.position = p
		pawn.face(Vector3.ZERO)
		pawns[id] = pawn


func _corridors(layout: BoardLayout) -> void:
	for x: int in range(layout.GRID.size.x):
		for z: int in range(layout.GRID.size.y):
			if layout.is_corridor(Vector2i(x, z)):
				corridor_cells.append(Vector2i(x, z))
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_colors = true
	var tile := preload("res://assets/models/board/ladrilho.glb").instantiate()
	var stone := ShaderMaterial.new()
	stone.shader = preload("res://assets/shaders/board_stone.gdshader")
	stone.set_shader_parameter("marble", preload("res://assets/textures/board/marble_01.jpg"))
	batch.mesh = (tile.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	tiles.material_override = stone
	tile.free()
	batch.instance_count = corridor_cells.size()
	for i: int in range(corridor_cells.size()):
		var cell := corridor_cells[i]
		var point := BoardLayout.grid_to_world(cell, -0.04)
		batch.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(0.982, 0.08, 0.982)), point))
		batch.set_instance_color(i, Color.WHITE if (cell.x + cell.y) % 2 else Color(0.89, 0.87, 0.85))
	tiles.name = "Corridors"
	tiles.multimesh = batch
	tiles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(tiles)


func sync(state: MatchState) -> void:
	for id: StringName in pawns:
		var pawn := pawns[id]
		medallions[id].visible = state.config.use_eight_suspects or AssetRegistry.cards[id].classic_six
		pawn.visible = state.pawn_cells.has(id)
		pawn.ring.visible = id == state.active().suspect_id
		if pawn.visible:
			pawn.position = BoardLayout.grid_to_world(state.pawn_cells[id])
	for id: StringName in rooms:
		rooms[id].previewing_exit = false
		var inside: Array[StringName] = []
		for suspect: StringName in state.pawn_rooms:
			if state.pawn_rooms[suspect] == id:
				inside.append(suspect)
		rooms[id].set_badges(inside)
		if rooms[id].hatch:
			rooms[id].hatch.set_active(state.room() == id and state.phase == GameController.TurnPhase.TURN_START)

	_sync_weapons(state.weapons)


func _sync_weapons(locations: Dictionary[StringName, StringName]) -> void:
	for id: StringName in weapons.keys():
		if not locations.has(id):
			weapons[id].free()
			weapons.erase(id)
	var used: Dictionary[StringName, int] = {}
	for id: StringName in locations:
		var room_id := locations[id]
		var room := rooms[room_id]
		if not weapons.has(id):
			var prop := WeaponProp3D.new()
			prop.name = "Weapon_" + id
			prop.weapon_id = id
			room.add_child(prop)
			weapons[id] = prop
			prop.scale = Vector3.ONE * Pawn3D.MODEL_SCALE
			K.decor(prop, DISPLAY, Vector3.ZERO)
		var weapon := weapons[id]
		if weapon.get_parent() != room:
			weapon.reparent(room, false)
		var slot: int = used.get(room_id, 0)
		weapon.position = room.weapon_slots[slot]
		used[room_id] = slot + 1


func _process(_delta: float) -> void:
	var view := _view.global_transform
	if view == _last_view:
		return
	_last_view = view
	var detail := smoothstep(4.0, 7.0, view.origin.y)
	for room: RoomExterior3D in rooms.values():
		room.update_view(view, detail)
