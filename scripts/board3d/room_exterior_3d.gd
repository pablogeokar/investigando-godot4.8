class_name RoomExterior3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const WATER = preload("res://assets/shaders/water_caustics.gdshader")
const OAK := Color("#99542e")
const IVORY := Color("#ead1a1")
const DARK := Color("#281927")
const BLUE := Color("#375677")
const RED := Color("#882032")
const GREEN := Color("#14483b")
var data: RoomData
var hatch: SecretHatch
var plaque := Node3D.new()
var back_wall := Node3D.new()
static var _cutaway: ShaderMaterial
var occupants := Node3D.new()
var caption: Label3D
var _kit := K.new()
var _pins: Array[StringName] = []
var _weapons := -1
var _x: float
var _z: float


func setup(room: RoomData) -> void:
	data = room
	name = room.id
	_x = room.bounds.size.x * 0.5
	_z = room.bounds.size.y * 0.5
	position = BoardLayout.grid_to_world(room.bounds.position) + Vector3(_x - 0.5, 0, _z - 0.5)
	_architecture()
	_floor()
	match room.id:
		&"hall_central":
			_stairs()
			K.fountain(self, Vector3(0, 0, 0.52), Vector3(0.74, 0.67, 0.74))
			K.decor(self, preload("res://assets/models/scenery/rosa_dos_ventos.glb"),
					Vector3(0, 0.07, 0.52), Vector3(3.1, 0.22, 3.1))
		&"jardim_de_inverno":
			K.fountain(self, Vector3.ZERO, Vector3(0.74, 0.67, 0.74) * 0.78)
			for i: int in range(7):
				var p := Vector3(i - 3, 1.01, -_z + 0.22)
				_kit.beam(p, Vector3(p.x * 0.7, 1.58, -_z + 0.92), 0.07, GREEN)
			_kit.box(Vector3(0, 1.58, -_z + 0.92), Vector3(4.3, 0.09, 0.1), GREEN)
			for side: int in [-1, 1]:
				_plant(Vector3(side * 2.36, 0.07, -1.76))
				_plant(Vector3(side * 2.36, 0.07, 1.54))
		&"area_da_piscina":
			_pool()
		&"adega":
			for x: int in range(4):
				_barrel(Vector3(x * 0.96 - 1.9, 0, -1.36))
			_barrel(Vector3(-0.8, 0, 0.24))
			_barrel(Vector3(0.17, 0, 0.29))
		&"biblioteca":
			_shelves()
			_table(2.65, 1.13)
			_kit.disc(Vector3(2.43, 0.64, 0), 1.02, 1.02, BLUE, K.Shape.BALL)
			_kit.disc(Vector3(2.43, 0.19, 0), 0.6, 0.18, K.BRASS)
		&"escritorio":
			_table(2.81, 1.4)
			_kit.box(Vector3(0.4, 0.83, 0), Vector3(0.72, 0.22, 0.53), K.INK)
			_kit.box(Vector3(0.4, 1.1, -0.22), Vector3(0.51, 0.51, 0.04), Color.WHITE)
			_kit.box(Vector3(-2, 0.77, -1.77), Vector3(1.17, 1.48, 1), BLUE)
			_kit.box(Vector3(-2, 0.79, -1.25), Vector3(0.96, 1.17, 0.07), K.INK)
			_kit.disc(Vector3(-2, 0.79, -1.17), 0.24, 0.24, K.GOLD, K.Shape.BALL)
		&"sala_de_jantar", &"salao_de_festas":
			_banquet()
		&"quarto_principal":
			_canopy()
		&"cozinha":
			_kitchen()
		&"sala_de_musica":
			_music()
	_kit.build(self)
	if not room.secret_target.is_empty():
		hatch = SecretHatch.new()
		hatch.name = "SecretHatch"
		add_child(hatch)
		hatch.setup(data)
	_sign()


func _architecture() -> void:
	var trim := GREEN if data.id == &"jardim_de_inverno" else K.WOOD
	var plaster := Color("#a95d42") if data.id == &"adega" else IVORY
	var rear := K.new()
	var height := 3.6 if data.id == &"hall_central" else 3.2
	if data.id in [&"area_da_piscina", &"jardim_de_inverno"]:
		height = 2.12
	var gaps: Array[Vector2i] = []
	for door: RoomData.Door in data.doors:
		gaps.append(door.cell)
	for i: int in range(data.bounds.size.x):
		var x := i - _x + 0.5
		if not gaps.has(data.bounds.position + Vector2i(i, 0)):
			var p := Vector3(x, 0, -_z + 0.1)
			rear.box(p + Vector3.UP * height / 2, Vector3(1, height, 0.18), plaster)
			rear.box(p + Vector3.UP * height, Vector3(1, 0.16, 0.29), trim)
			rear.box(p + Vector3(0, height - 0.13, 0.11), Vector3(1, 0.05, 0.08), K.GOLD)
			rear.box(p + Vector3(0, 0.46, 0.11), Vector3(1, 0.85, 0.1), trim)
			var pane := Vector3(0, height * 0.55, 0.12)
			rear.box(p + pane, Vector3(0.83, height * 0.67, 0.05), trim)
			rear.part(K.Shape.LAMP, p + pane + Vector3(0, 0, 0.04), Vector3(0.7, height * 0.59, 0.04),
					Color("#77b3bf") if trim == GREEN else Color("#e9ae70"))
			rear.box(p + pane + Vector3(0, 0, 0.08), Vector3(0.045, height * 0.62, 0.05), trim)
			for y: float in [-0.13, 0.13]:
				rear.box(p + pane + Vector3(0, y * height, 0.08), Vector3(0.78, 0.042, 0.04), trim)
		if not gaps.has(data.bounds.position + Vector2i(i, data.bounds.size.y - 1)):
			_parapet(Vector3(x, 0, _z - 0.08), false, plaster)
	for side: int in [-1, 1]:
		for j: int in range(data.bounds.size.y):
			var cell := data.bounds.position + Vector2i(0 if side < 0 else data.bounds.size.x - 1, j)
			if not gaps.has(cell):
				_parapet(Vector3(side * (_x - 0.08), 0, j - _z + 0.5), true, plaster)
		var light := OmniLight3D.new()
		light.position = Vector3(side * _x * 0.53, 1.86, -_z + 1.12)
		light.light_color = Color("#ffae53") if trim != GREEN else Color("#a7fafa")
		light.light_energy = 0.55
		light.omni_range = 4.1
		add_child(light)
		Atmosphere.halo(self, light.position, Vector2(2.75, 2.25), Color(light.light_color, 0.24))
	if not _cutaway:
		_cutaway = ShaderMaterial.new()
		_cutaway.shader = preload("res://assets/shaders/wall_cutaway.gdshader")
	# Cornijas, pilares e arandelas sobre os painéis da fachada.
	for i: int in range(data.bounds.size.x + 1):
		var post := Vector3(i - _x, 0, -_z + 0.29)
		rear.disc(post + Vector3.UP * height * 0.49, 0.12, height, trim)
		for y: float in [0.08, 0.88]:
			rear.disc(post + Vector3.UP * height * y, 0.19, 0.18, K.BRASS)
		if i == 1 or i == data.bounds.size.x - 1:
			rear.box(post + Vector3(0, height * 0.57, 0.12), Vector3(0.22, 0.98, 0.25), K.BRASS)
			rear.part(K.Shape.LAMP, post + Vector3(0, height * 0.57, 0.18), Vector3(0.17, 0.75, 0.24), K.CREAM)
	back_wall.name = "BackWall"
	add_child(back_wall)
	rear.build(back_wall, _cutaway)


func _parapet(p: Vector3, lateral: bool, color: Color) -> void:
	var angle := Vector3(0, PI / 2 if lateral else 0.0, 0)
	_kit.box(p + Vector3.UP * 0.21, Vector3(1, 0.4, 0.14), color, angle)
	_kit.box(p + Vector3.UP * 0.42, Vector3(1, 0.07, 0.19), K.WOOD, angle)
	_kit.box(p + Vector3.UP * 0.46, Vector3(0.96, 0.017, 0.06), K.BRASS, angle)


func _floor() -> void:
	var size := Vector3(_x * 2, 0.08, _z * 2)
	if data.id == &"area_da_piscina":
		return
	_kit.box(Vector3(0, 0.02, 0), size, OAK)
	var floor_size := Vector2(size.x, size.z)
	var floor_node := K.surface(self, Vector3.UP * 0.067, floor_size,
			preload("res://assets/shaders/board_floor.gdshader"))
	var mat := floor_node.mesh.surface_get_material(0) as ShaderMaterial
	mat.set_shader_parameter("size", floor_size)
	var dark := Color("#374347")
	var light := IVORY
	var parquet := false
	match data.id:
		&"salao_de_festas": dark = Color("#332333")
		&"cozinha": dark = Color("#ad815b")
		&"hall_central": dark = Color("#94693e")
		&"adega":
			dark = Color("#864933")
			light = Color("#ab7758")
		&"jardim_de_inverno":
			dark = Color("#20584c")
			light = Color("#619577")
		_:
			parquet = true
			var rug := K.surface(self, Vector3.UP * 0.076, floor_size * Vector2(0.69, 0.63),
					preload("res://assets/shaders/room_rug.gdshader"))
			if data.id == &"biblioteca":
				rug.mesh.surface_get_material(0).set_shader_parameter("field", Color("#165550"))
	mat.set_shader_parameter("parquet", parquet)
	mat.set_shader_parameter("dark", dark)
	mat.set_shader_parameter("light", light)
	mat.set_shader_parameter("grain", preload("res://assets/textures/board/wood_table_001.jpg")
			if parquet else preload("res://assets/textures/board/marble_01.jpg"))


func _sign() -> void:
	var width := minf(_x * 2 - 0.25, 0.77 + data.display_name.length() * 0.347)
	plaque.name = "Nameplate"
	plaque.position = Vector3(0, 0.74, _z - 0.55)
	for door: RoomData.Door in data.doors:
		if door.normal == Vector2i.DOWN:
			plaque.position = Vector3(0, 2.01, _z)
	if data.id == &"jardim_de_inverno":
		plaque.position = Vector3(0, 1.38, -_z + 1.59)
	if data.id == &"escritorio" or data.id == &"adega":
		plaque.position.x = -0.69
		plaque.position.z = _z - 0.26
	if data.id == &"area_da_piscina":
		plaque.position.z = _z - 0.19
		plaque.position.y = 0.53
	add_child(plaque)
	var plate := K.decor(plaque, preload("res://assets/models/board/placa.glb"),
			Vector3.ZERO, Vector3(width / 4.0, 1, 1))
	plate.rotation.x = PI / 2
	for mesh: MeshInstance3D in plate.find_children("*", "MeshInstance3D", true, false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var finish := mesh.get_active_material(0) as StandardMaterial3D
		finish.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	caption = K.label(plaque, data.display_name.to_upper(), Vector3(0, 0, 0.076), 0.414, Color("#261519"), 0)
	caption.outline_size = 0
	occupants.position = Vector3(width * 0.5, 0.33, 0.09)
	plaque.add_child(occupants)


func set_badges(ids: Array[StringName], weapons: int) -> void:
	if _pins == ids and _weapons == weapons:
		return
	_pins = ids.duplicate()
	_weapons = weapons
	for child: Node in occupants.get_children():
		child.free()
	if weapons > 0:
		var badge := K.label(occupants, "×%d" % weapons, Vector3.ZERO, 0.375, K.CREAM, 0)
		badge.outline_size = 26
		badge.outline_modulate = K.INK
	for i: int in range(ids.size()):
		var p := Vector3(-0.52 - i * 0.36, 0, 0)
		_kit.disc(p, 0.36, 0.36, K.GOLD, K.Shape.BALL)
		_kit.disc(p + Vector3(0, 0, 0.065), 0.31, 0.31, AssetRegistry.cards[ids[i]].accent_color, K.Shape.BALL)
	_kit.build(occupants, null, false)


func _plant(p: Vector3) -> void:
	K.decor(self, preload("res://assets/models/scenery/palmeira.glb"), p, Vector3.ONE * 0.59)


func _stairs() -> void:
	K.decor(self, preload("res://assets/models/board/escada.glb"), Vector3.UP * 0.067)
	for side: int in [-1, 1]:
		for z: int in [-1, 1]:
			var p := Vector3(3.45 * side, 0, 2.58 * z)
			K.decor(self, preload("res://assets/models/board/coluna.glb"), p + Vector3.UP * 0.07)
		_plant(Vector3(2.6 * side, 0.1, 1.78))
	K.decor(self, preload("res://assets/models/scenery/relogio.glb"), Vector3(0, 1.59, -2.93),
			Vector3(0.67, 0.56, 0.67))


func _pool() -> void:
	for side: int in [-1, 1]:
		_kit.box(Vector3(side * 2.28, 0.01, 0), Vector3(1.44, 0.1, 6), IVORY)
		_kit.box(Vector3(0, 0.01, side * 2.23), Vector3(3.12, 0.1, 1.54), IVORY)
		_plant(Vector3(side * 2.38, 0.07, -1.91))
		for x: float in [-0.79, 0.79]:
			_kit.box(Vector3(x, 0.19, side * 1.98), Vector3(1.27, 0.21, 0.49), K.CREAM)
			_kit.box(Vector3(x + 0.48, 0.38, side * 1.98), Vector3(0.43, 0.08, 0.49), K.CREAM, Vector3(0, 0, 0.61))
	K.surface(self, Vector3(0, -0.02, 0), Vector2(3.12, 2.92), WATER)
	_kit.disc(Vector3(2.19, 0.74, 0.94), 0.063, 1.43, K.WOOD)
	_kit.disc(Vector3(2.19, 1.5, 0.94), 1.55, 0.54, K.CREAM, K.Shape.CONE)


func _barrel(p: Vector3) -> void:
	K.decor(self, preload("res://assets/models/board/barril.glb"), p + Vector3.UP * 0.07)


func _shelves() -> void:
	var shelves := K.new()
	for side: int in [-1, 1]:
		var p := Vector3(side * 2.14, 0, -1.98)
		shelves.box(p + Vector3.UP * 1.4, Vector3(3.35, 2.8, 0.48), K.WOOD)
		for row: int in range(5):
			var y := row * 0.5 + 0.31
			shelves.box(p + Vector3(0, y, 0.2), Vector3(3.39, 0.08, 0.55), OAK)
			for i: int in range(18):
				var color: Color = [RED, K.BRASS, BLUE, GREEN, OAK][(i * 3 + row) % 5]
				shelves.box(p + Vector3(i * 0.17 - 1.46, y + 0.23, 0.32), Vector3(0.14, 0.39, 0.21), color)
	shelves.build($BackWall)


func _table(width: float, depth: float) -> void:
	K.decor(self, preload("res://assets/models/scenery/aparador.glb"), Vector3.UP * 0.08,
			Vector3(width / 3.0, 0.885, depth / 0.77))
	K.decor(self, preload("res://assets/models/board/luminaria.glb"), Vector3(-0.79, 0.76, 0))
	K.decor(self, preload("res://assets/models/scenery/cadeira_vinho.glb"),
			Vector3(0, 0.08, -1.03), Vector3.ONE * 0.83)
	_kit.box(Vector3(0, 0.77, 0.12), Vector3(0.54, 0.025, 0.42), IVORY)


func _banquet() -> void:
	var formal := data.id == &"salao_de_festas"
	var center := Vector3(0, 0, 0.52 if formal else 0.0)
	_kit.box(center + Vector3.UP * 0.63, Vector3(4.21, 0.37, 1.23), IVORY if formal else OAK)
	_kit.box(center + Vector3.UP * 0.83, Vector3(4.25, 0.04, 0.41), RED)
	for side: int in [-1, 1]:
		for x: float in [-1.41, 0, 1.41]:
			var p := center + Vector3(x, 0, side)
			var chair := K.decor(self, preload("res://assets/models/scenery/cadeira_vinho.glb"),
					p + Vector3.UP * 0.07, Vector3.ONE * 0.8)
			chair.rotation.y = PI if side > 0 else 0.0
			_kit.disc(center + Vector3(x, 0.835, side * 0.41), 0.38, 0.03, Color.WHITE)
		_kit.disc(center + Vector3(side, 1.09, 0), 0.098, 0.51, K.GOLD)
		_kit.part(K.Shape.LAMP, center + Vector3(side, 1.41, 0), Vector3(0.12, 0.21, 0.12), K.GLOW)
	if formal:
		_piano(Vector3(-2.23, 0, -1.76))


func _piano(p: Vector3) -> void:
	_kit.box(p + Vector3.UP * 0.74, Vector3(2.36, 1.39, 0.81), DARK)
	_kit.box(p + Vector3(0, 0.89, 0.54), Vector3(2.19, 0.11, 0.39), Color.WHITE)
	for i: int in range(17):
		if i % 7 not in [2, 6]:
			_kit.box(p + Vector3(i * 0.12 - 0.97, 0.97, 0.46), Vector3(0.071, 0.07, 0.21), DARK)


func _music() -> void:
	_piano(Vector3(-1.78, 0, -1.84))
	var p := Vector3(1.66, 0.14, -0.41)
	_kit.beam(p, p + Vector3(0.72, 2.15, 0), 0.19, K.GOLD)
	_kit.beam(p, p + Vector3(-1, 1.67, 0), 0.15, K.GOLD)
	_kit.beam(p + Vector3(-1, 1.67, 0), p + Vector3(0.72, 2.15, 0), 0.16, K.GOLD)
	for i: int in range(8):
		var x := i * 0.16 - 0.68
		_kit.beam(p + Vector3(x, maxf(-1.67 * x, x * 3), 0), p + Vector3(x, 1.95 + x * 0.28, 0), 0.024, IVORY)
	_kit.box(Vector3(-1.3, 0.43, 0.61), Vector3(2.62, 0.69, 0.92), RED)
	_kit.box(Vector3(-1.3, 0.82, 1.01), Vector3(2.62, 0.84, 0.24), RED)


func _canopy() -> void:
	_kit.box(Vector3(0, 0.43, -0.47), Vector3(2.74, 0.74, 2.85), IVORY)
	_kit.box(Vector3(0, 0.84, -0.1), Vector3(2.78, 0.12, 1.82), RED)
	for side: int in [-1, 1]:
		_kit.box(Vector3(0.62 * side, 0.91, -1.31), Vector3(1.04, 0.18, 0.65), K.CREAM)
		for z: float in [-1.9, 0.95]:
			_kit.disc(Vector3(1.39 * side, 1.17, z), 0.13, 2.32, K.WOOD)
			_kit.disc(Vector3(1.39 * side, 2.41, z), 0.24, 0.25, K.GOLD, K.Shape.BALL)
		_kit.box(Vector3(side * 1.39, 2.29, -0.48), Vector3(0.18, 0.25, 2.94), RED)
		_plant(Vector3(side * 2.47, 0.08, -1.42))
	K.decor(self, preload("res://assets/models/scenery/cortina.glb"),
			Vector3(0, 0.05, -1.95), Vector3(1.47, 0.42, 0.54))
	K.surface(self, Vector3(0, 0.905, -0.1), Vector2(2.74, 1.78),
			preload("res://assets/shaders/room_rug.gdshader"))


func _kitchen() -> void:
	for side: int in [-1, 1]:
		_kit.box(Vector3(side * 2.45, 0.52, -2.65), Vector3(2.39, 0.93, 1.03), OAK)
		_kit.box(Vector3(side * 2.45, 1.04, -2.65), Vector3(2.4, 0.12, 1.06), IVORY)
	K.decor(self, preload("res://assets/models/board/fogao.glb"),
			Vector3(0, 0.07, -2.28), Vector3(1, 0.71, 1.04))
	_kit.box(Vector3(0, 0.61, 0.45), Vector3(4.3, 1.02, 1.65), OAK)
	_kit.box(Vector3(0, 1.14, 0.45), Vector3(4.49, 0.14, 1.77), K.BRASS)
	var counter := K.surface(self, Vector3(0, 1.214, 0.45), Vector2(4.42, 1.69),
			preload("res://assets/shaders/wood.gdshader"))
	counter.mesh.surface_get_material(0).set_shader_parameter(
			"wood", preload("res://assets/textures/board/wood_table_001.jpg"))
	for x: int in range(-2, 3):
		_kit.box(Vector3(x * 0.83, 0.61, 1.29), Vector3(0.75, 0.85, 0.06), K.WOOD)
		_kit.box(Vector3(x * 0.83, 0.61, 1.33), Vector3(0.65, 0.75, 0.05), OAK)
		_kit.disc(Vector3(x * 0.83, 0.87, 1.39), 0.09, 0.09, K.BRASS, K.Shape.BALL)
	_kit.box(Vector3(-0.91, 1.24, 0.53), Vector3(1.34, 0.08, 0.85), IVORY)
	for i: int in range(7):
		_kit.disc(Vector3(0.29 + i * 0.21, 1.34, 0.45 + sin(i) * 0.28), 0.31, 0.31, RED if i % 2 else K.LEAF, K.Shape.BALL)
