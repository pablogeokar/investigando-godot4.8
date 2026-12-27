class_name BoardFrame
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const WOOD_SHADER = preload("res://assets/shaders/wood.gdshader")
const HALF := Vector2(15.8, 16.6)


func _ready() -> void:
	K.surface(self, Vector3(0, -0.8, 0), Vector2(360, 360), preload("res://assets/shaders/felt.gdshader"))
	var body := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(31.6, 0.54, 33.2)
	var wood := ShaderMaterial.new()
	wood.shader = WOOD_SHADER
	mesh.material = wood
	body.mesh = mesh
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body.position.y = -0.33
	add_child(body)
	var kit := K.new()
	kit.box(Vector3(0, -0.056, 0), Vector3(28, 0.012, 28), Color("#60432d"))
	_border(kit, HALF, 0.15, 0.04, K.WOOD)
	_border(kit, HALF - Vector2.ONE * 0.13, 0.055, 0.1, K.GOLD)
	_border(kit, Vector2(14.55, 14.55), 0.55, 0.09, K.INK)
	_border(kit, Vector2(14.08, 14.08), 0.08, 0.13, K.GOLD)
	_border(kit, Vector2(14.59, 14.59), 0.055, 0.13, K.BRASS)
	_border(kit, Vector2(15.47, 16.21), 0.05, 0.09, K.BRASS)
	for x: int in [-1, 1]:
		for z: int in [-1, 1]:
			var center := Vector3(15.05 * x, 0.09, 15.6 * z)
			kit.box(center, Vector3(1.3, 0.14, 1.55), K.BRASS)
			kit.disc(center + Vector3.UP * 0.08, 1.1, 0.05, K.WOOD)
			for i: int in range(8):
				var angle := i * PI / 4
				var offset := Vector3(sin(angle), 0, cos(angle)) * 0.29
				kit.box(center + Vector3.UP * 0.11 + offset, Vector3(0.12, 0.05, 0.39), K.GOLD, Vector3(0, angle, 0))
			kit.disc(center + Vector3.UP * 0.13, 0.39, 0.15, K.GOLD, K.Shape.BALL)
		for i: int in range(1, 11):
			var point := Vector3(x * (5.1 + 0.85 * i), 0.04, -15.45)
			kit.box(point, Vector3(0.22, 0.08, 0.22), K.BRASS, Vector3(0, PI / 4, 0))
	kit.box(Vector3(0, 0.75, -15.47), Vector3(10.52, 1.61, 1.28), K.WOOD)
	for side: int in [-1, 1]:
		kit.disc(Vector3(5.31 * side, 0.88, -15.47), 0.46, 1.82, K.BRASS)
		kit.disc(Vector3(5.31 * side, 1.81, -15.47), 0.52, 0.49, K.GOLD, K.Shape.BALL)
	kit.box(Vector3(0, 1.62, -15.47), Vector3(10.7, 0.18, 1.46), K.BRASS)
	kit.box(Vector3(0, 1.72, -15.47), Vector3(10.49, 0.08, 1.27), K.INK)
	K.label(self, "INVESTIGANDO", Vector3(0, 1.78, -15.47), 1.02, K.GOLD)
	_trail(kit, &"jardim_de_inverno", 14.25, true)
	_trail(kit, &"area_da_piscina", 14.44, false)
	_tray(kit)
	kit.build(self)


func _trail(kit: ModelKit, id: StringName, lane: float, vertical: bool) -> void:
	var room: RoomData = AssetRegistry.board.rooms[id]
	var a := BoardLayout.grid_to_world(room.hatch_cell, 0.149)
	var b := BoardLayout.grid_to_world(AssetRegistry.board.rooms[room.secret_target].hatch_cell, 0.149)
	var points: Array[Vector3]
	if vertical:
		points = [Vector3(a.x, a.y, -lane), Vector3(lane, a.y, -lane),
				Vector3(lane, a.y, lane), Vector3(b.x, b.y, lane)]
	else:
		points = [Vector3(-lane, a.y, a.z), Vector3(-lane, a.y, -lane),
				Vector3(lane, a.y, -lane), Vector3(lane, a.y, b.z)]
	for i: int in range(3):
		_dots(kit, points[i], points[i + 1], room.passage_color)


func _dots(kit: ModelKit, a: Vector3, b: Vector3, color: Color) -> void:
	var count := ceili(a.distance_to(b) / 0.36)
	for i: int in range(count):
		kit.disc(a.lerp(b, float(i) / count), 0.103, 0.025, color)


func _border(kit: ModelKit, extent: Vector2, width: float, top: float, color: Color) -> void:
	for side: int in [-1, 1]:
		kit.box(Vector3(0, top - 0.15, side * (extent.y - width / 2)),
				Vector3(extent.x * 2, 0.3, width), color)
		kit.box(Vector3(side * (extent.x - width / 2), top - 0.15, 0),
				Vector3(width, 0.3, extent.y * 2 - width * 2), color)


func _tray(kit: ModelKit) -> void:
	kit.box(Vector3(0, 0.05, 15.43), Vector3(12.4, 0.18, 1.78), K.GOLD)
	kit.box(Vector3(0, 0.11, 15.43), Vector3(12.21, 0.09, 1.6), Color("#64172c"))
	kit.box(Vector3(1.5, 0.18, 15.43), Vector3(8.44, 0.05, 1.14), K.INK)
	K.label(self, "ENVELOPE CONFIDENCIAL", Vector3(1.5, 0.216, 15.43), 0.54)
	for i: int in range(3):
		var card := Node3D.new()
		card.name = "CardBack%d" % i
		card.position = Vector3(-4.22 + (i - 1) * 0.6, 0.19 + i * 0.02, 15.29)
		card.rotation.y = (i - 1) * 0.15
		add_child(card)
		var back := K.new()
		back.box(Vector3.ZERO, Vector3(0.86, 0.025, 1.19), K.CREAM)
		back.box(Vector3.UP * 0.015, Vector3(0.79, 0.01, 1.11), K.WINE)
		back.build(card)
	kit.box(Vector3(-4.22, 0.26, 15.6), Vector3(2.47, 0.04, 0.99), Color("#dfad6d"))
	for side: int in [-1, 1]:
		kit.beam(Vector3(-4.22 + side * 1.21, 0.288, 15.13), Vector3(-4.22, 0.288, 15.69), 0.03, K.WOOD)
	var seal := Node3D.new()
	seal.name = "Seal"
	seal.position = Vector3(-4.22, 0.31, 15.65)
	add_child(seal)
	for side: int in [-1, 1]:
		var half := Node3D.new()
		seal.add_child(half)
		var wax := K.new()
		for i: int in range(12):
			var x := 0.02 * (i + 0.5)
			wax.box(Vector3(side * x, 0, 0), Vector3(0.021, 0.08, 2 * sqrt(0.24 ** 2 - x * x)), K.WINE)
			if x < 0.16:
				wax.box(Vector3(side * x, 0.05, 0), Vector3(0.021, 0.035, 2 * sqrt(0.16 ** 2 - x * x)), K.GOLD)
		wax.build(half)
