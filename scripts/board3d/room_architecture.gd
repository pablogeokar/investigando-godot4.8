class_name RoomArchitecture
extends RefCounted

const K = preload("res://scripts/board3d/model_kit.gd")
const WALNUT := Color("#492923")
const OAK := Color("#895039")
const IVORY := Color("#ddbc85")
const SKY := Color("#41577d")
const COPPER := Color("#b4723b")
var kit := K.new()
var geometry: Node3D
var lighting: Node3D
var scheme: Color
var trim: Color
var garden: bool


func build(root: Node3D, room: RoomData, placeholder: bool) -> void:
	geometry = root.get_node("Geometry")
	lighting = root.get_node("Lighting")
	garden = room.id in [&"jardim_de_inverno", &"area_da_piscina"]
	scheme = {
		&"salao_de_festas": Color("#f0ce93"), &"sala_de_musica": Color("#644046"),
		&"hall_central": Color("#e6c593"), &"quarto_principal": Color("#874141"),
		&"escritorio": Color("#34564e"), &"cozinha": Color("#ead6ac"),
		&"biblioteca": Color("#365064"), &"sala_de_jantar": Color("#662b30"),
		&"adega": Color("#883a28")
	}.get(room.id, Color("#284d52"))
	trim = Color("#163838") if garden else WALNUT
	_shell(room)
	_door(root.get_node("DoorExit"))
	_displays()
	_lights(room)
	Atmosphere.particles(lighting, "Dust", Vector3(0, 2.6, 0), Vector3(6, 2.4, 5), Color("#ffe5ab84"), 154, 6.0, 0.17)
	if placeholder:
		_portrait(geometry, room.id)
	else:
		RoomFurnishings.new().build(geometry, room.id)
	kit.build(geometry)


func _shell(room: RoomData) -> void:
	var floor_mesh := K.surface(geometry, Vector3(0, 0, 1.8), Vector2(14.2, 15.8),
			preload("res://assets/shaders/room_floor.gdshader"))
	var style := 0
	match room.id:
		&"salao_de_festas": style = 1
		&"hall_central", &"cozinha", &"area_da_piscina": style = 2
		&"adega", &"jardim_de_inverno": style = 3
	floor_mesh.mesh.material.set_shader_parameter("style", style)
	if room.id != &"area_da_piscina":
		kit.box(Vector3(0, 6.55, 1.8), Vector3(14.24, 0.18, 16), SKY if garden else scheme.darkened(0.4))
		for i: int in range(-3, 4):
			kit.box(Vector3(i * 2.0, 6.37, 1.8), Vector3(0.18, 0.22, 16), trim)
		for i: int in range(-3, 5):
			kit.box(Vector3(0, 6.36, i * 2.0), Vector3(14, 0.19, 0.18), trim)
	kit.box(Vector3(0, 3.25, 9.64), Vector3(14.2, 6.5, 0.18), scheme)
	# Dois segmentos deixam o vão da porta realmente aberto.
	kit.box(Vector3(-6.56, 3.25, -6), Vector3(1.1, 6.5, 0.19), scheme)
	kit.box(Vector3(1.35, 3.25, -6), Vector3(11.48, 6.5, 0.19), scheme)
	kit.box(Vector3(-5.2, 4.79, -6), Vector3(1.63, 3.43, 0.19), scheme)
	kit.part(K.Shape.LAMP, Vector3(-5.2, 1.55, -6.5), Vector3(2.8, 3.4, 0.1), K.GLOW)
	for side: int in [-1, 1]:
		kit.box(Vector3(side * 7.08, 3.25, 1.8), Vector3(0.16, 6.5, 15.8), scheme)
		kit.box(Vector3(side * 6.95, 0.74, 1.8), Vector3(0.13, 1.48, 15.8), trim)
		for i: int in range(-3, 5):
			var p := Vector3(side * 6.88, 0, i * 2.0)
			kit.box(p + Vector3.UP * 3.24, Vector3(0.22, 6.45, 0.22), trim)
			kit.box(p + Vector3.UP * 1.51, Vector3(0.34, 0.15, 0.36), K.BRASS)
			if i in [-2, -1, 0, 1]:
				_window(p + Vector3(0, 0, 1), -side * PI / 2, 1.61)
		for y: float in [0.13, 1.41, 5.93, 6.24]:
			kit.box(Vector3(side * 6.88, y, 1.8), Vector3(0.2, 0.14, 15.8), trim)
			kit.box(Vector3(side * 6.76, y, 1.8), Vector3(0.045, 0.044, 15.8), K.BRASS)
	for i: int in range(-2, 4):
		var p := Vector3(i * 1.92, 0, -5.84)
		kit.box(p + Vector3.UP * 0.68, Vector3(1.914, 1.36, 0.14), trim)
		kit.box(p + Vector3(0, 0.7, 0.1), Vector3(1.68, 1.04, 0.061), COPPER)
		kit.box(p + Vector3(0, 0.7, 0.14), Vector3(1.6, 0.96, 0.04), OAK)
		if garden or i in [-1, 1, 3]:
			_window(p, 0, 1.69)
	for y: float in [5.76, 6.01, 6.21]:
		kit.box(Vector3(0, y, -5.77), Vector3(14, 0.17, 0.34), trim)
		kit.box(Vector3(0, y, -5.585), Vector3(14, 0.049, 0.04), K.BRASS)
	if style == 0:
		for i: int in range(5):
			var colors := [K.BRASS, WALNUT, K.WINE, IVORY, Color("#792435")]
			kit.box(Vector3(0, 0.004 + i * 0.003, -1.0), Vector3(8.1 - 0.19 * i, 0.003, 6.24 - 0.19 * i), colors[i])
		for side: int in [-1, 1]:
			for i: int in range(-9, 10):
				kit.box(Vector3(i * 0.37, 0.021, -1 + side * 2.57), Vector3(0.14, 0.004, 0.14), K.GOLD, Vector3(0, PI / 4, 0))


func _window(origin: Vector3, angle: float, width: float) -> void:
	var frame := Node3D.new()
	frame.position = origin
	frame.rotation.y = angle
	geometry.add_child(frame)
	Atmosphere.halo(frame, Vector3(0, 3.4, 0.29), Vector2(width * 2.3, 6), Color("#93bdff35"))
	var panes := K.new()
	panes.box(Vector3(0, 3.49, 0), Vector3(width, 3.72, 0.16), trim)
	for i: int in range(4):
		for side: int in [-1, 1]:
			var color := SKY.lerp(Color("#162446"), i * 0.26)
			panes.part(K.Shape.LAMP, Vector3(side * width * 0.225, 2.21 + i * 0.86, 0.098),
					Vector3(width * 0.406, 0.8, 0.04), color)
	for side: int in [-1, 1]:
		panes.box(Vector3(side * width * 0.49, 3.49, 0.11), Vector3(0.043, 3.77, 0.05), K.BRASS)
		if not garden:
			for j: int in range(3):
				panes.disc(Vector3(side * (width * 0.47 - j * 0.078), 3.49, 0.18 + j * 0.037),
						0.19, 3.81, K.WINE.lightened(0.06 * j), K.Shape.CROWN)
			panes.disc(Vector3(side * (width * 0.47 - 0.08), 2.96, 0.21), 0.36, 0.1, K.BRASS)
	panes.box(Vector3(0, 1.6, 0.09), Vector3(width + 0.14, 0.16, 0.37), IVORY)
	panes.build(frame)


func _door(root: Node3D) -> void:
	var leaf := K.new()
	for side: int in [-1, 1]:
		leaf.box(Vector3(side * 0.91, 1.6, 0), Vector3(0.2, 3.2, 0.4), WALNUT)
		leaf.box(Vector3(side * 0.91, 1.6, 0.22), Vector3(0.059, 3.2, 0.05), K.BRASS)
	leaf.box(Vector3(0, 3.19, 0), Vector3(2.31, 0.24, 0.44), WALNUT)
	leaf.box(Vector3(0, 3.35, 0), Vector3(2.42, 0.09, 0.46), K.BRASS)
	leaf.build(root)
	leaf.box(Vector3(0.81, 1.54, 0), Vector3(1.62, 3.08, 0.105), WALNUT)
	for y: float in [0.71, 2.23]:
		leaf.box(Vector3(0.81, y, 0.07), Vector3(1.29, 1.17, 0.073), K.BRASS)
		leaf.box(Vector3(0.81, y, 0.12), Vector3(1.19, 1.07, 0.05), OAK)
	leaf.disc(Vector3(1.39, 1.45, 0.21), 0.19, 0.19, K.GOLD, K.Shape.BALL)
	leaf.build(root.get_node("HingePivot"))


func _displays() -> void:
	for side: int in [-1, 1]:
		var p := Vector3(side * 2.76, 0, 2.8)
		kit.box(p + Vector3.UP * 0.697, Vector3(3, 0.098, 0.81), WALNUT)
		kit.box(p + Vector3.UP * 0.751, Vector3(3.04, 0.026, 0.84), K.BRASS)
		kit.box(p + Vector3.UP * 0.768, Vector3(2.96, 0.008, 0.76), Color("#472135"))
		for leg: int in [-1, 1]:
			kit.disc(p + Vector3(leg * 1.19, 0.34, 0), 0.142, 0.68, OAK, K.Shape.TAPER)


func _lights(room: RoomData) -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -32, 0)
	sun.light_color = Color("#cbdafa")
	sun.light_energy = 0.38
	lighting.add_child(sun)
	for x: int in [-1, 1]:
		_light(Vector3(x * 4.2, 3.4, -2.85), Color("#ffc078"), 2.3, 7.6)
		_light(Vector3(x * 3.5, 3.2, 3.4), Color("#ffdbab"), 1.0, 6.8)
	var hero := Color("#ffbc64")
	if garden:
		hero = Color("#56cdd7")
	elif room.id == &"biblioteca":
		hero = Color("#62d699")
	_light(Vector3(0, 3.8, -1.32), hero, 2.1, 7.2, true)


func _light(point: Vector3, color: Color, power: float, radius: float, shadows := false) -> void:
	var light := OmniLight3D.new()
	light.position = point
	light.light_color = color
	light.light_energy = power
	light.omni_range = radius
	light.shadow_enabled = shadows
	lighting.add_child(light)


func _portrait(parent: Node3D, id: StringName) -> void:
	var card := Sprite3D.new()
	card.texture = AssetRegistry.cards[id].texture
	card.pixel_size = 3.66 / card.texture.get_height()
	card.position = Vector3(0, 3.36, -5.32)
	parent.add_child(card)
	K.label(parent, AssetRegistry.cards[id].display_name, Vector3(0, 1.2, -5.22), 0.43, K.CREAM, 0)
