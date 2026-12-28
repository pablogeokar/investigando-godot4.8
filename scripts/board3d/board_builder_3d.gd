class_name BoardBuilder3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const DOOR = preload("res://scenes/board3d/door_3d.tscn")

# Altura da superfície em coordenadas locais. No piso, acrescentamos uma mesa lateral.
const FLOOR := 0.067
const TABLE_HEIGHT := 0.56
const TRAY_HEIGHT := 0.055
const WEAPON_SLOTS := {
	&"jardim_de_inverno": [
		Vector3(-1.53, FLOOR, 0), Vector3(1.23, FLOOR, 1.47),
		Vector3(-1.24, FLOOR, -1.28), Vector3(1.23, FLOOR, -1.28),
		Vector3(-1.52, FLOOR, 1.32), Vector3(-0.46, FLOOR, -1.28),
		Vector3(0.38, FLOOR, -1.28), Vector3(0.45, FLOOR, 1.61),
	],
	&"salao_de_festas": [
		Vector3(2.64, FLOOR, 0.52), Vector3(-2.67, FLOOR, 0.52),
		Vector3(2.65, FLOOR, -1.5), Vector3(1.76, FLOOR, -1.5),
		Vector3(0.87, FLOOR, -1.5), Vector3(-0.02, FLOOR, -1.5),
		Vector3(-2.67, FLOOR, 1.43), Vector3(2.65, FLOOR, 1.43),
	],
	&"sala_de_musica": [
		Vector3(0.54, FLOOR, 0.54), Vector3(-3.18, FLOOR, 0.32),
		Vector3(2.95, FLOOR, 0.71), Vector3(2.95, FLOOR, -0.47),
		Vector3(3.28, FLOOR, -1.57), Vector3(1.94, FLOOR, 1.15),
		Vector3(0.30, FLOOR, -0.59), Vector3(0.11, FLOOR, -1.57),
	],
	&"area_da_piscina": [
		Vector3(-2.4, FLOOR, 0.64), Vector3(2.1, FLOOR, -1.03),
		Vector3(-2.33, FLOOR, -0.18), Vector3(-2.25, FLOOR, -0.99),
		Vector3(2.22, FLOOR, 2.14), Vector3(-2.48, FLOOR, 1.46),
		Vector3(-2.33, FLOOR, 2.28), Vector3(1.58, FLOOR, -1.99),
	],
	&"sala_de_jantar": [
		Vector3(2.76, FLOOR, 0), Vector3(-2.6, FLOOR, 0.52),
		Vector3(2.76, FLOOR, -0.88), Vector3(2.76, FLOOR, 0.88),
		Vector3(-2.77, FLOOR, 1.35), Vector3(2.04, FLOOR, 1.46),
		Vector3(-2.49, FLOOR, -1.27), Vector3(-2.47, FLOOR, -0.38),
	],
	&"adega": [
		Vector3(-0.8, 1.24, 0.24), Vector3(0.17, 1.24, 0.29),
		Vector3(-1.9, 1.24, -1.36), Vector3(-0.94, 1.24, -1.36),
		Vector3(0.02, 1.24, -1.36), Vector3(1.15, FLOOR, 0.0),
		Vector3(2.28, FLOOR, -0.15), Vector3(-0.55, FLOOR, 1.23),
	],
	&"quarto_principal": [
		Vector3(-2.27, FLOOR, 0.52), Vector3(2.16, FLOOR, 0.59),
		Vector3(-2.27, FLOOR, 1.35), Vector3(2.16, FLOOR, 1.4),
		Vector3(-0.45, FLOOR, 1.49), Vector3(0.45, FLOOR, 1.49),
		Vector3(-1.34, FLOOR, 1.49), Vector3(1.34, FLOOR, 1.49),
	],
	&"biblioteca": [
		Vector3(-1.93, FLOOR, 0.52), Vector3(1.62, FLOOR, 1.05),
		Vector3(2.53, FLOOR, 1.05), Vector3(-2.86, FLOOR, 0.66),
		Vector3(-3.37, FLOOR, -0.39), Vector3(0.67, FLOOR, 1.01),
		Vector3(3.32, FLOOR, 1.05), Vector3(-1.83, FLOOR, -0.73),
	],
	&"escritorio": [
		Vector3(1.97, FLOOR, -0.05), Vector3(-1.98, FLOOR, 0.16),
		Vector3(-1.97, FLOOR, 1.12), Vector3(-1.06, FLOOR, 1.16),
		Vector3(-0.18, FLOOR, 1.16), Vector3(-0.14, FLOOR, 2.02),
		Vector3(-1.94, FLOOR, 2.02), Vector3(-1.06, FLOOR, 2.02),
	],
	&"cozinha": [
		Vector3(1.78, 1.215, 0.48), Vector3(-2.93, FLOOR, 0.84),
		Vector3(2.95, FLOOR, 0.84), Vector3(2.95, FLOOR, -0.28),
		Vector3(2.95, FLOOR, -1.42), Vector3(-2.93, FLOOR, -1.42),
		Vector3(-1.46, FLOOR, 1.98), Vector3(1.46, FLOOR, 1.98),
	],
	&"hall_central": [
		Vector3(-1.17, FLOOR, 2.07), Vector3(1.17, FLOOR, 2.07),
		Vector3(-2.56, FLOOR, 0.5), Vector3(2.56, FLOOR, 0.5),
		Vector3(-3.43, FLOOR, 0.86), Vector3(3.43, FLOOR, 0.86),
		Vector3(-0.43, FLOOR, 2.27), Vector3(0.43, FLOOR, 2.27),
	],
}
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
		batch.set_instance_color(i, Color.WHITE if (cell.x + cell.y) % 2 else Color(0.85, 0.83, 0.81))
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
			_add_weapon_base(prop)
		var weapon := weapons[id]
		if weapon.get_parent() != room:
			weapon.reparent(room, false)
		var slot: int = used.get(room_id, 0)
		var point: Vector3 = WEAPON_SLOTS[room_id][slot]
		var on_floor := point.y == FLOOR
		weapon.get_node("SideTable").visible = on_floor
		weapon.position = point + Vector3.UP * (TRAY_HEIGHT + (TABLE_HEIGHT if on_floor else 0.0))
		used[room_id] = slot + 1


func _add_weapon_base(prop: WeaponProp3D) -> void:
	var kit := K.new()
	kit.disc(Vector3.DOWN * 0.0325, 0.72, 0.045, K.BRASS)
	kit.disc(Vector3.DOWN * 0.006, 0.64, 0.012, Color("#b7996e"))
	kit.build(prop)
	var table := Node3D.new()
	table.name = "SideTable"
	table.position.y = -TRAY_HEIGHT - TABLE_HEIGHT
	prop.add_child(table)
	kit.disc(Vector3.UP * 0.036, 0.53, 0.072, K.WOOD)
	kit.disc(Vector3.UP * 0.09, 0.37, 0.05, K.BRASS)
	kit.disc(Vector3.UP * 0.3, 0.18, 0.4, Color("#854523"))
	kit.disc(Vector3.UP * 0.44, 0.29, 0.07, K.BRASS)
	kit.disc(Vector3.UP * 0.516, 0.7, 0.088, K.WOOD)
	kit.build(table)


func _process(_delta: float) -> void:
	var view := _view.global_transform
	if view == _last_view:
		return
	_last_view = view
	var wall_scale := lerpf(0.35, 1.0, smoothstep(0.72, 0.99, view.basis.z.y))
	for room: RoomExterior3D in rooms.values():
		var gap := view.origin.distance_to(room.plaque.global_position)
		room.plaque.global_basis = view.basis.scaled(Vector3.ONE * clampf(gap / 18.0, 0.55, 1.0))
		if not is_equal_approx(room.back_wall.scale.y, wall_scale):
			room.back_wall.scale.y = wall_scale
