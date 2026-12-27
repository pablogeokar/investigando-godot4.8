class_name RoomFurnishings
extends RefCounted

const K = preload("res://scripts/board3d/model_kit.gd")
const OAK := Color("#995732")
const IVORY := Color("#ffe4bb")
const DARK := Color("#301c1b")
const BLUE := Color("#283c5e")
const GREEN := Color("#147450")
const RED := Color("#842036")
const IRON := Color("#23232f")
const WATER = preload("res://assets/shaders/water_caustics.gdshader")
var k := K.new()
var root: Node3D


func build(parent: Node3D, id: StringName) -> void:
	root = parent
	match id:
		&"hall_central":
			_stairs()
			for i: int in range(32):
				var a := i * PI / 16
				k.box(Vector3(1.94 * sin(a), 0.029, -1.8 + 1.94 * cos(a)), Vector3(0.35, 0.05, 0.47),
						RED if i % 2 else K.GOLD, Vector3(0, a, 0))
			_fountain(Vector3(0, 0, -1.8))
		&"jardim_de_inverno":
			_garden()
		&"area_da_piscina":
			_pool()
		&"salao_de_festas", &"sala_de_jantar":
			_dining(id == &"salao_de_festas")
		&"sala_de_musica":
			_music()
		&"biblioteca":
			_shelves()
			_desk(true)
		&"escritorio":
			_desk(false)
			_safe()
		&"quarto_principal":
			_bed()
		&"cozinha":
			_kitchen()
		&"adega":
			_cellar()
	if id not in [&"area_da_piscina", &"jardim_de_inverno", &"adega", &"cozinha"]:
		_chandelier(Vector3(0, 4.35, -1.62))
	k.build(parent)


func _chandelier(p: Vector3) -> void:
	k.disc(p + Vector3.UP * 1.01, 0.087, 2.1, K.BRASS)
	k.disc(p, 0.44, 0.67, K.GOLD, K.Shape.BALL)
	for i: int in range(10):
		var a := i * TAU / 10
		var arm := p + Vector3(sin(a), 0, cos(a)) * 1.12
		k.beam(p, arm, 0.052, K.BRASS)
		k.beam(p + Vector3.UP * 0.8, arm, 0.026, K.GOLD)
		k.disc(arm, 0.24, 0.14, K.GOLD, K.Shape.CROWN)
		k.part(K.Shape.LAMP, arm + Vector3.UP * 0.18, Vector3(0.095, 0.29, 0.095), K.CREAM)
		k.disc(arm - Vector3.UP * 0.19, 0.084, 0.28, IVORY, K.Shape.CONE)


func _plant(p: Vector3, s := 1.0) -> void:
	k.disc(p + Vector3.UP * 0.39 * s, 0.78 * s, 0.78 * s, OAK, K.Shape.CROWN)
	k.disc(p + Vector3.UP * 0.76 * s, 0.84 * s, 0.12 * s, K.BRASS)
	for i: int in range(12):
		var a := i * TAU / 12
		var offset := Vector3(sin(a) * 0.28, 1.27 + 0.18 * (i % 2), cos(a) * 0.28)
		k.part(K.Shape.BALL, p + s * offset, Vector3(0.22, 1.6, 0.28) * s,
				GREEN if i % 2 else K.LEAF.lightened(0.12), Vector3(0.57 + 0.26 * (i % 3), a, 0))


func _fountain(p: Vector3) -> void:
	for i: int in range(3):
		var size := 3.3 - i * 1.08
		var center := p + Vector3.UP * (0.28 + 0.73 * i)
		k.disc(center, size, 0.49, IVORY, K.Shape.CROWN)
		k.disc(center + Vector3.UP * 0.23, size + 0.04, 0.078, K.GOLD)
		k.disc(center + Vector3.UP * 0.44, 0.36, 0.69, IVORY, K.Shape.TAPER)
		var water := K.surface(root, center + Vector3.UP * 0.28, Vector2.ONE, WATER)
		var surface := CylinderMesh.new()
		surface.top_radius = (size - 0.14) / 2
		surface.bottom_radius = surface.top_radius
		surface.height = 0.023
		surface.material = water.mesh.material
		water.mesh = surface
	k.disc(p + Vector3.UP * 2.53, 0.42, 0.42, K.GOLD, K.Shape.BALL)


func _stairs() -> void:
	k.box(Vector3(0, 1.07, -5.05), Vector3(4.62, 2.14, 1.21), DARK)
	k.box(Vector3(0, 2.1, -5.05), Vector3(4.78, 0.14, 1.27), K.BRASS)
	k.box(Vector3(0, 3.46, -4.98), Vector3(1.18, 2.58, 0.68), OAK)
	k.part(K.Shape.DRUM, Vector3(0, 4.06, -4.58), Vector3(1, 0.09, 1), IVORY, Vector3(PI / 2, 0, 0))
	k.beam(Vector3(0, 4.06, -4.5), Vector3(-0.25, 4.19, -4.5), 0.048, DARK)
	k.beam(Vector3(0, 4.06, -4.5), Vector3(0, 4.47, -4.5), 0.048, DARK)
	k.disc(Vector3(0, 2.75, -4.53), 0.37, 0.37, K.BRASS, K.Shape.BALL)
	for side: int in [-1, 1]:
		var prev := Vector3.ZERO
		for i: int in range(12):
			var h := 0.18 * (i + 1)
			var p := Vector3(side * (3.12 - i * i * 0.011), h / 2, -1.53 - i * 0.28)
			k.box(p, Vector3(1.68, h, 0.36), OAK)
			k.box(p + Vector3.UP * h / 2, Vector3(1.35, 0.041, 0.35), RED)
			var top := p + Vector3(-side * 0.78, h / 2 + 0.74, 0)
			k.disc(top - Vector3.UP * 0.36, 0.083, 0.76, K.GOLD)
			if i:
				k.beam(prev, top, 0.13, DARK)
			prev = top
		var column := Vector3(side * 5.81, 0, -2.71)
		k.disc(column + Vector3.UP * 3.2, 0.61, 6.4, IVORY)
		for y: float in [0.24, 0.48, 5.94, 6.18]:
			k.disc(column + Vector3.UP * y, 0.94, 0.21, K.BRASS)
		_plant(Vector3(side * 5.94, 0, -0.46))


func _garden() -> void:
	_fountain(Vector3(0, 0, -2.55))
	for i: int in range(15):
		var angle := i * TAU / 15
		k.disc(Vector3(2.19 * sin(angle), 0.032, -2.55 + 2.19 * cos(angle)), 0.76, 0.064, Color("#958471"))
	for side: int in [-1, 1]:
		k.box(Vector3(side * 5.71, 0.033, -2.55), Vector3(2.51, 0.064, 6.2), GREEN.darkened(0.34))
		k.disc(Vector3(side * 3.28, 5.18, -2.66), 0.045, 2.2, IRON)
		k.part(K.Shape.LAMP, Vector3(side * 3.28, 4.03, -2.66), Vector3(0.42, 0.68, 0.42), K.GLOW)
		for y: float in [3.68, 4.41]:
			k.disc(Vector3(side * 3.28, y, -2.66), 0.71, 0.17, IRON, K.Shape.TAPER)
	for z: float in [-4.7, -2.4, -0.1, 2.2]:
		for i: int in range(22):
			var a := PI * i / 22
			var b := PI * (i + 1) / 22
			k.beam(Vector3(6.8 * cos(a), 3.42 + 2.81 * sin(a), z),
					Vector3(6.8 * cos(b), 3.42 + 2.81 * sin(b), z), 0.117, K.INK)
	for side: int in [-1, 1]:
		for i: int in range(6):
			_plant(Vector3(side * (5.92 - (i % 2) * 0.36), 0, -4.82 + i * 0.97), 0.87 + (i % 3) * 0.36)
		for z: float in [-3.95, -1.54]:
			_chair(Vector3(side * 2.84, 0, z), IVORY)
		for i: int in range(12):
			k.disc(Vector3(side * (5.43 + sin(i) * 0.29), 1.55 + sin(i * 1.68) * 0.26, -4.9 + i * 0.47),
					0.28, 0.29, RED if i % 2 else K.GOLD, K.Shape.BALL)


func _pool() -> void:
	for x: int in range(-3, 4):
		k.disc(Vector3(x * 1.92, 2.24, -5.24), 0.18, 4.52, IVORY)
		k.disc(Vector3(x * 1.92, 4.53, -5.24), 0.39, 0.25, K.GOLD)
		if x < 3:
			for i: int in range(12):
				var a := i * PI / 12
				var b := (i + 1) * PI / 12
				var p := Vector3(x * 1.92 + 0.96, 4.56, -5.24)
				k.beam(p + Vector3(0.96 * cos(a), sin(a), 0), p + Vector3(0.96 * cos(b), sin(b), 0), 0.17, IVORY)
	Atmosphere.halo(root, Vector3(0, 0.25, -2.7), Vector2(9, 2.6), Color("#49e4ff44"))
	K.surface(root, Vector3(0, 0.055, -2.7), Vector2(7.46, 4.13), WATER)
	for side: int in [-1, 1]:
		k.box(Vector3(0, 0.07, -2.7 + side * 2.12), Vector3(7.81, 0.14, 0.15), IVORY)
		k.box(Vector3(side * 3.8, 0.07, -2.7), Vector3(0.16, 0.14, 4.22), IVORY)
		for z: float in [-4.55, -2.97]:
			k.box(Vector3(5.21 * side, 0.36, z), Vector3(2.28, 0.29, 0.82), IVORY)
			k.box(Vector3(5.99 * side, 0.68, z), Vector3(0.91, 0.15, 0.82), K.CREAM, Vector3(0, 0, side * 0.74))
			k.box(Vector3(4.82 * side, 0.518, z), Vector3(0.51, 0.037, 0.83), BLUE)
		k.disc(Vector3(2.14 + side * 0.29, 0.44, -0.77), 0.07, 0.89, Color.SILVER)
		_plant(Vector3(side * 6.05, 0, -1.52))
	k.disc(Vector3(-5.23, 1.31, -2.22), 0.1, 2.64, DARK)
	k.disc(Vector3(-5.23, 2.78, -2.22), 3.02, 0.8, IVORY, K.Shape.CONE)


func _table(p: Vector3, width: float, depth: float, color: Color) -> void:
	k.box(p + Vector3.UP * 0.96, Vector3(width, 0.14, depth), color)
	for x: int in [-1, 1]:
		for z: int in [-1, 1]:
			k.disc(p + Vector3(x * (width / 2 - 0.18), 0.47, z * (depth / 2 - 0.18)), 0.16, 0.94, DARK, K.Shape.CROWN)


func _chair(p: Vector3, color: Color, side := -1) -> void:
	k.box(p + Vector3.UP * 0.48, Vector3(0.84, 0.19, 0.77), color)
	k.box(p + Vector3(0, 0.97, side * 0.37), Vector3(0.84, 0.99, 0.16), color)
	for x: int in [-1, 1]:
		k.box(p + Vector3(x * 0.39, 0.68, side * 0.37), Vector3(0.073, 1.36, 0.1), OAK)
		k.box(p + Vector3(x * 0.39, 0.25, -side * 0.35), Vector3(0.073, 0.49, 0.1), OAK)


func _dining(formal: bool) -> void:
	_table(Vector3(0, 0, -2.4), 5.63, 1.75, IVORY if formal else OAK)
	k.box(Vector3(0, 1.045, -2.4), Vector3(5.7, 0.023, 0.47), RED)
	for side: int in [-1, 1]:
		for x: int in [-2, 0, 2]:
			_chair(Vector3(x, 0, -2.4 + side * 1.19), RED if formal else IVORY, side)
			k.disc(Vector3(x, 1.058, -2.4 + side * 0.56), 0.54, 0.045, IVORY)
			k.disc(Vector3(x + 0.42, 1.18, -2.4 + side * 0.4), 0.14, 0.27, K.BRASS, K.Shape.CROWN)
		for i: int in [-1, 0, 1]:
			_candle(Vector3(side * 1.18 + i * 0.22, 1.07, -2.4))
	if formal:
		_piano(Vector3(-2.58, 0, -4.69))
		_table(Vector3(4.54, 0, -3.87), 2.97, 1.09, OAK)
		_plant(Vector3(4.51, 1.03, -3.87), 0.61)
		var chair := Node3D.new()
		root.add_child(chair)
		chair.position = Vector3(3.78, 0.46, -1.33)
		chair.rotation.z = PI / 2
		var original := k
		k = K.new()
		_chair(Vector3.ZERO, RED)
		k.build(chair)
		k = original
	else:
		for i: int in range(3):
			var portrait := Sprite3D.new()
			portrait.texture = AssetRegistry.cards[AssetRegistry.board.spawns.keys()[i]].texture
			portrait.pixel_size = 2.81 / portrait.texture.get_height()
			portrait.position = Vector3(i * 2.24 - 2.24, 3.44, -5.32)
			root.add_child(portrait)
		_fireplace(Vector3(4.17, 0, -4.81))


func _piano(p: Vector3) -> void:
	k.box(p + Vector3.UP * 0.88, Vector3(2.7, 1.73, 0.87), IRON)
	k.box(p + Vector3(0, 0.91, 0.6), Vector3(2.67, 0.11, 0.44), IVORY)
	k.box(p + Vector3.UP * 1.67, Vector3(2.81, 0.053, 0.95), K.BRASS)
	for i: int in range(24):
		if i % 7 not in [2, 6]:
			k.box(p + Vector3(i * 0.106 - 1.24, 1.012, 0.54), Vector3(0.056, 0.11, 0.25), IRON)


func _music() -> void:
	_piano(Vector3(-2.31, 0, -4.71))
	_fireplace(Vector3(3.51, 0, -4.85))
	var p := Vector3(0.58, 0.16, -2.28)
	k.disc(p, 1.18, 0.29, OAK)
	k.beam(p, p + Vector3(-1.03, 2.13, 0), 0.17, K.GOLD)
	k.beam(p, p + Vector3(0.82, 2.68, 0), 0.19, K.GOLD)
	k.beam(p + Vector3(-1.03, 2.13, 0), p + Vector3(0.82, 2.68, 0), 0.17, K.GOLD)
	for i: int in range(13):
		var x := i * 0.129 - 0.89
		k.beam(p + Vector3(x, maxf(-2.07 * x, x * 3.27), 0), p + Vector3(x, 2.44 + x * 0.3, 0), 0.018, K.CREAM)
	_table(Vector3(-2.63, 0, -1.91), 1.45, 1, OAK)
	k.disc(Vector3(-2.63, 1.08, -1.91), 0.83, 0.08, IRON)
	k.part(K.Shape.CONE, Vector3(-2.31, 1.69, -1.92), Vector3(1.04, 1.29, 1.04), K.GOLD, Vector3(-2.28, 0.42, 0))
	_chair(Vector3(3.2, 0, -1.9), RED)
	for y: float in [0.54, 1.03]:
		k.part(K.Shape.BALL, Vector3(-0.93, y, -2.9), Vector3(0.77, 0.83, 0.34), OAK)
	k.box(Vector3(-0.93, 1.37, -2.72), Vector3(0.088, 1.78, 0.091), DARK)


func _candle(p: Vector3) -> void:
	k.disc(p + Vector3.UP * 0.23, 0.078, 0.45, IVORY)
	var flame := K.surface(root, p + Vector3.UP * 0.54, Vector2(0.19, 0.26),
			preload("res://assets/shaders/fire_flicker.gdshader"))
	flame.rotation.x = PI / 2
	Atmosphere.halo(root, flame.position, Vector2.ONE * 0.64, Color(Atmosphere.AMBER, 0.4), 0.19)


func _fireplace(p: Vector3) -> void:
	k.box(p + Vector3.UP * 0.96, Vector3(2.8, 1.92, 0.9), OAK)
	k.box(p + Vector3(0, 0.76, 0.46), Vector3(1.91, 1.51, 0.1), IRON)
	k.box(p + Vector3.UP * 1.92, Vector3(3.05, 0.21, 1.05), IVORY)
	var fire := K.surface(root, p + Vector3(0, 0.95, 0.58), Vector2(1.89, 1.62),
			preload("res://assets/shaders/fire_flicker.gdshader"))
	fire.rotation.x = PI / 2
	for side: int in [-1, 1]:
		k.box(p + Vector3(0.18 * side, 0.21, 0.64), Vector3(1.25, 0.18, 0.17), DARK, Vector3(0, 0.2 * side, 0.14 * side))
		var tongue := K.surface(root, p + Vector3(side * 0.39, 0.73, 0.62), Vector2(0.86, 1.13),
				preload("res://assets/shaders/fire_flicker.gdshader"))
		tongue.rotation.x = PI / 2
	Atmosphere.fireplace(root, fire.position + Vector3.BACK * 0.21)
	for x: int in [-1, 1]:
		_candle(p + Vector3(x, 2.04, 0))


func _shelves() -> void:
	for x: float in [-2.43, 3.1]:
		var p := Vector3(x, 0, -5.16)
		k.box(p + Vector3.UP * 2.63, Vector3(3.29, 5.26, 0.49), DARK)
		for row: int in range(8):
			var y := row * 0.63 + 0.18
			k.box(p + Vector3(0, y, 0.21), Vector3(3.4, 0.082, 0.63), OAK)
			for i: int in range(19):
				var color: Color = [RED, OAK, BLUE, K.BRASS, GREEN][(row * 13 + 3 * i) % 5]
				var h := 0.41 + 0.061 * ((i + row) % 3)
				var pos := p + Vector3(i * 0.164 - 1.49, y + 0.05 + h / 2, 0.34)
				k.box(pos, Vector3(0.149, h, 0.28), color)
				k.box(pos + Vector3(0, 0.12, 0.147), Vector3(0.144, 0.026, 0.01), K.GOLD)
	_fireplace(Vector3(0.31, 0, -4.36))
	for side: int in [-1, 1]:
		k.beam(Vector3(4 + side * 0.44, 0, -3.38), Vector3(4 + side * 0.44, 4.93, -4.6), 0.093, OAK)
	for i: int in range(10):
		k.box(Vector3(4, 0.41 + i * 0.47, -3.48 - i * 0.118), Vector3(0.86, 0.081, 0.11), OAK)


func _desk(library: bool) -> void:
	_table(Vector3(0, 0, -1.94), 3.88, 1.68, OAK)
	_chair(Vector3(0, 0, -2.98), RED)
	k.disc(Vector3(-1.18, 1.44, -1.85), 0.086, 0.81, K.GOLD)
	k.disc(Vector3(-1.18, 1.87, -1.85), 0.85, 0.49, GREEN if library else K.GLOW, K.Shape.TAPER)
	for i: int in range(5):
		k.box(Vector3(-0.51 + i * 0.15, 1.042 + 0.006 * i, -1.51), Vector3(0.45, 0.005, 0.57), IVORY, Vector3(0, i * 0.33, 0))
	if library:
		Atmosphere.halo(root, Vector3(-1.18, 1.72, -1.51), Vector2(1.95, 1.36), Color("#5fffa66b"))
		k.disc(Vector3(2.91, 0.49, -1.74), 0.16, 0.97, K.GOLD)
		k.disc(Vector3(2.91, 1.42, -1.74), 1.19, 1.19, BLUE, K.Shape.BALL)
		k.disc(Vector3(2.91, 1.42, -1.74), 1.21, 0.042, K.GOLD)
		_chair(Vector3(-2.89, 0, -1.54), RED)
	else:
		k.box(Vector3(0.8, 1.19, -1.98), Vector3(0.93, 0.31, 0.71), IRON)
		k.box(Vector3(0.8, 1.49, -2.23), Vector3(0.69, 0.59, 0.03), IVORY)
		for i: int in range(9):
			k.disc(Vector3(0.46 + i * 0.084, 1.36, -1.77), 0.06, 0.05, IVORY)
		_plant(Vector3(4.54, 0, -4.21), 1.34)


func _safe() -> void:
	var p := Vector3(-2.41, 0, -4.67)
	k.box(p + Vector3.UP * 1.32, Vector3(2.1, 2.64, 1.2), BLUE)
	k.box(p + Vector3(0, 1.32, 0.61), Vector3(1.85, 2.43, 0.04), IRON)
	k.box(p + Vector3(-0.18, 1.32, 1.21), Vector3(1.84, 2.43, 0.17), Color("#56697b"), Vector3(0, -0.71, 0))
	k.disc(p + Vector3(0.13, 1.41, 1.67), 0.36, 0.36, K.BRASS, K.Shape.BALL)
	for i: int in range(5):
		k.box(p + Vector3(0.61, 0.27 + 0.13 * i, 0.74), Vector3(0.43, 0.115, 0.59), IVORY)


func _bed() -> void:
	k.box(Vector3(0, 0.54, -3.25), Vector3(3.42, 1.04, 3.77), IVORY)
	k.box(Vector3(0, 1.1, -2.78), Vector3(3.48, 0.19, 2.66), RED)
	for side: int in [-1, 1]:
		k.box(Vector3(0.73 * side, 1.21, -4.46), Vector3(1.31, 0.27, 0.82), K.CREAM)
		for z: float in [-5.13, -1.37]:
			k.disc(Vector3(side * 1.77, 1.86, z), 0.18, 3.73, DARK)
			k.disc(Vector3(side * 1.77, 3.81, z), 0.37, 0.38, K.GOLD, K.Shape.BALL)
			k.disc(Vector3(side * 1.64, 2.12, z), 0.49, 3.03, RED, K.Shape.CROWN)
		_table(Vector3(side * 2.82, 0, -4.41), 1.13, 0.95, OAK)
		k.disc(Vector3(side * 2.82, 1.43, -4.41), 0.1, 0.81, K.BRASS)
		k.disc(Vector3(side * 2.82, 1.92, -4.41), 0.85, 0.59, K.GLOW, K.Shape.TAPER)
	k.box(Vector3(0, 3.54, -3.25), Vector3(3.64, 0.34, 3.92), RED)
	k.box(Vector3(0, 3.39, -3.25), Vector3(3.69, 0.084, 3.98), K.GOLD)
	_fireplace(Vector3(4.82, 0, -4.68))
	_table(Vector3(-4.74, 0, -2.4), 2.12, 0.93, OAK)
	for i: int in [-1, 0, 1]:
		var frame := Vector3(-4.74 + i * 0.61, 1.88, -2.75 + 0.11 * absi(i))
		var rotation := Vector3(0, -i * 0.36, 0)
		k.box(frame, Vector3(0.64, 1.71 - absi(i) * 0.24, 0.11), K.GOLD, rotation)
		k.box(frame + Vector3(0, 0, 0.067), Vector3(0.56, 1.61 - absi(i) * 0.24, 0.04), Color("#82a5be"), rotation)
	k.box(Vector3(-4.67, 1.17, -2.29), Vector3(0.5, 0.23, 0.32), RED)
	k.box(Vector3(-4.67, 1.45, -2.45), Vector3(0.5, 0.33, 0.066), K.BRASS)


func _kitchen() -> void:
	k.box(Vector3(0, 0.64, -2.16), Vector3(4.47, 1.25, 1.88), OAK)
	k.box(Vector3(0, 1.31, -2.16), Vector3(4.63, 0.17, 1.99), IVORY)
	k.box(Vector3(0, 0.82, -4.93), Vector3(3.18, 1.64, 1.28), IRON)
	k.box(Vector3(0, 3.61, -5.07), Vector3(3.69, 0.48, 1.59), IRON)
	k.box(Vector3(0, 4.97, -5.29), Vector3(1.41, 2.59, 1.11), IRON)
	for side: int in [-1, 1]:
		k.box(Vector3(side * 0.76, 0.72, -4.26), Vector3(1.27, 1.01, 0.12), DARK)
		k.box(Vector3(side * 0.76, 1.05, -4.14), Vector3(0.91, 0.069, 0.11), K.BRASS)
		for i: int in range(3):
			k.disc(Vector3(side * (0.32 + i * 0.44), 1.41, -4.22), 0.16, 0.16, K.BRASS, K.Shape.BALL)
	k.box(Vector3(-0.67, 1.413, -2), Vector3(2.12, 0.041, 1.26), OAK)
	for i: int in range(-3, 4):
		k.disc(Vector3(i * 0.49, 2.71, -4.43), 0.42, 0.32, Color("#d66f33"))
		k.disc(Vector3(i * 0.49, 3.09, -4.43), 0.045, 0.51, K.BRASS)
		k.disc(Vector3(i * 0.34, 1.52, -2 + 0.25 * sin(i)), 0.31, 0.28, RED if i % 2 else GREEN, K.Shape.BALL)
	for x: int in [-3, 3]:
		_table(Vector3(x, 0, -4.94), 2.41, 1.29, OAK)
		for i: int in range(5):
			k.disc(Vector3(x - 0.84 + i * 0.42, 1.34, -4.98), 0.3, 0.61, IVORY)


func _cellar() -> void:
	for row: int in range(4):
		var y := 0.11 + row * 0.89
		k.box(Vector3(0, y, -5.38), Vector3(2.23, 0.095, 0.49), DARK)
		for i: int in range(7):
			var p := Vector3(i * 0.29 - 0.87, y, -5.39)
			k.disc(p + Vector3.UP * 0.31, 0.23, 0.54, GREEN if i % 2 else RED)
			k.disc(p + Vector3.UP * 0.19, 0.235, 0.14, K.CREAM)
			k.disc(p + Vector3.UP * 0.69, 0.093, 0.23, DARK)
	for z: float in [-5.15, -2.46, 0.23]:
		for i: int in range(25):
			var a := (i + 0.5) * PI / 25
			k.box(Vector3(6.73 * cos(a), 2.32 + 3.84 * sin(a), z), Vector3(0.48, 0.83, 0.51),
					Color("#984e37") if i % 2 else OAK, Vector3(0, 0, a))
	for side: int in [-1, 1]:
		for row: int in range(2):
			for i: int in range(3 - row):
				var p := Vector3(side * (1.67 + 1.19 * i + row * 0.59), 0.76 + row * 1.02, -3.98)
				k.part(K.Shape.DRUM, p, Vector3(1.14, 1.73, 1.14), OAK, Vector3(PI / 2, 0, 0))
				for dz: float in [-0.71, 0, 0.71]:
					k.part(K.Shape.DRUM, p + Vector3(0, 0, dz), Vector3(1.17, 0.095, 1.17), IRON, Vector3(PI / 2, 0, 0))
	k.disc(Vector3(0, 0.61, -1.82), 1.41, 1.22, OAK)
	for y: float in [0.18, 0.93, 1.17]:
		k.disc(Vector3(0, y, -1.82), 1.43, 0.085, IRON)
	_candle(Vector3(-0.36, 1.22, -1.89))
	k.disc(Vector3(0.21, 1.47, -1.82), 0.19, 0.51, GREEN)
	k.disc(Vector3(0.21, 1.83, -1.82), 0.084, 0.23, GREEN)
