class_name DiceTray3D
extends SubViewportContainer

signal settled(values: Array[int])
signal impact(strength: float)

const NORMALS: Array[Vector3] = [Vector3.UP, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK, Vector3.LEFT, Vector3.DOWN]
const SIDE := 0.55
static var _faces: Array[PlaneMesh] = []
var bodies: Array[RigidBody3D] = []
var rolling := false
var _scene := SubViewport.new()
var _rng := RandomNumberGenerator.new()
var _time := 0.0
var _still := 0.0
var _next_nudge := 3.0
# Partidas online: o servidor sorteia o número. A bandeja reproduz uma rolagem gravada com esta mesma
# física (tools/dice/record_dice_rolls.gd) e numera as faces antes do primeiro quadro, de modo que o dado
# já nasce com o valor certo na face em que vai parar.
const LIBRARY_PATH := "res://data/dice/dice_rolls.res"
static var _library: DiceRollLibrary
var _replay: Dictionary = {}
var _replay_values: Array[int] = []
var _replay_impact := 0
var _replay_turn := Basis.IDENTITY


func _ready() -> void:
	custom_minimum_size = Vector2(524, 358)
	stretch = true
	mouse_filter = MOUSE_FILTER_IGNORE
	_scene.size = Vector2i(524, 358)
	_scene.own_world_3d = true
	_scene.transparent_bg = true
	_scene.msaa_3d = Viewport.MSAA_2X
	add_child(_scene)
	var camera := Camera3D.new()
	_scene.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 3.54
	camera.position = Vector3(0, 6.2, 1.67)
	camera.look_at(Vector3.ZERO)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-57, -32, 0)
	light.light_energy = 0.64
	light.shadow_enabled = true
	_scene.add_child(light)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-43, 125, 0)
	fill.light_energy = 0.22
	_scene.add_child(fill)
	var tray := StaticBody3D.new()
	_scene.add_child(tray)
	var kit := ModelKit.new()
	_collider(tray, Vector3(0, -0.13, 0), Vector3(4.74, 0.26, 2.93))
	kit.box(Vector3(0, -0.105, 0), Vector3(4.8, 0.21, 3.04), Color("#542238"))
	for side: int in [-1, 1]:
		for axis: int in [0, 1]:
			var p := Vector3(2.28 * side, 0, 0) if axis == 0 else Vector3(0, 0, 1.375 * side)
			var size := Vector3(0.18, 0.34, 2.95) if axis == 0 else Vector3(4.74, 0.34, 0.18)
			kit.box(p, size, ModelKit.WOOD)
			kit.box(p + Vector3.UP * 0.18, Vector3(size.x, 0.037, size.z), ModelKit.GOLD)
			_collider(tray, p + Vector3.UP * 1.4, Vector3(size.x, 3.4, size.z))
	kit.build(tray)
	_rng.randomize()
	hide()


func _collider(body: PhysicsBody3D, point: Vector3, size: Vector3) -> void:
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	shape.margin = 0.035
	collider.shape = shape
	collider.position = point
	body.add_child(collider)


func _make_die() -> RigidBody3D:
	var die := RigidBody3D.new()
	_collider(die, Vector3.ZERO, Vector3.ONE * SIDE)
	die.physics_material_override = PhysicsMaterial.new()
	die.physics_material_override.bounce = 0.32
	die.physics_material_override.friction = 0.73
	die.angular_damp = 0.51
	die.continuous_cd = true
	die.contact_monitor = true
	die.max_contacts_reported = 6
	die.body_entered.connect(func(_body: Node) -> void: impact.emit(die.linear_velocity.length()))
	if _faces.is_empty():
		for i in range(6):
			var mesh := PlaneMesh.new()
			mesh.size = Vector2.ONE * SIDE
			mesh.subdivide_depth = 19
			mesh.subdivide_width = 19
			mesh.center_offset = Vector3.UP * SIDE / 2
			var mat := ShaderMaterial.new()
			mat.shader = preload("res://assets/shaders/die.gdshader")
			mat.set_shader_parameter("face", i + 1)
			mesh.material = mat
			_faces.append(mesh)
	for i in range(6):
		var surface := MeshInstance3D.new()
		surface.mesh = _faces[i]
		surface.basis = Basis(Quaternion(Vector3.UP, NORMALS[i]))
		die.add_child(surface)
	_scene.add_child(die)
	return die


func roll(count: int) -> bool:
	if rolling or count not in [1, 2]:
		return false
	_replay = {}
	for die: RigidBody3D in bodies:
		die.free()
	bodies.clear()
	for i: int in range(count):
		var die := _make_die()
		var side := 1 if i == 0 else -1
		die.position = Vector3(-side * 1.38, 1.12 + i * 0.32, side * 0.37)
		die.rotation = _rng.randfn() * Vector3(1.6, 3.1, -1.5)
		die.apply_central_impulse(Vector3(side * _rng.randf_range(2.8, 4.1), 1.3, _rng.randf_range(-2.7, 2.7)))
		die.apply_torque_impulse(Vector3(_rng.randf_range(-1, 1), 0.39, side * 0.72))
		bodies.append(die)
	_time = 0
	_still = 0
	_next_nudge = 3.0
	rolling = true
	show()
	return true


static func top_face(basis: Basis) -> int:
	var best := 0.975
	var face := 0
	for i: int in range(6):
		var dot := (basis * NORMALS[i]).dot(Vector3.UP)
		if dot > best:
			best = dot
			face = i + 1
	return face


static func library() -> DiceRollLibrary:
	if _library == null and ResourceLoader.exists(LIBRARY_PATH):
		_library = load(LIBRARY_PATH) as DiceRollLibrary
	return _library
# Reproduz uma rolagem gravada que termina em `values`. Sem gravações, cai na física ao vivo.
func play(values: Array[int]) -> bool:
	if rolling or values.size() not in [1, 2]:
		return false
	for value: int in values:
		if value < 1 or value > 6:
			return false
	var source := library()
	var take: Dictionary = source.pick(values.size(), _rng) if source else {}
	if take.is_empty():
		return roll(values.size())
	for die: RigidBody3D in bodies:
		die.free()
	bodies.clear()
	# A bandeja é simétrica: girar a gravação meia volta dobra a variedade sem sair das paredes.
	_replay_turn = Basis(Vector3.UP, PI) if _rng.randi() % 2 else Basis.IDENTITY
	var swapped := values.size() == 2 and _rng.randi() % 2 == 1
	_replay_values = values.duplicate()
	for i: int in range(values.size()):
		var die := _make_die()
		die.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
		die.freeze = true
		die.contact_monitor = false
		bodies.append(die)
	var tracks: Array = []
	for i: int in range(values.size()):
		var track: int = 1 - i if swapped else i
		tracks.append(track)
		_relabel(bodies[i], take.finals[track], values[i])
	_replay = take.duplicate()
	_replay.tracks = tracks
	_replay_impact = 0
	_time = 0.0
	_pose(0.0)
	rolling = true
	show()
	return true
func _pose(time: float) -> void:
	var frames: PackedFloat32Array = _replay.frames
	var count: int = _replay.count
	var stride := count * 7
	var total := frames.size() / stride
	var at := clampf(time * DiceRollLibrary.RATE, 0.0, total - 1.0)
	var a := int(at)
	var b := mini(a + 1, total - 1)
	var w := at - a
	for i: int in range(bodies.size()):
		var track: int = _replay.tracks[i]
		var p := a * stride + track * 7
		var q := b * stride + track * 7
		var from := Vector3(frames[p], frames[p + 1], frames[p + 2])
		var to := Vector3(frames[q], frames[q + 1], frames[q + 2])
		var r1 := Quaternion(frames[p + 3], frames[p + 4], frames[p + 5], frames[p + 6])
		var r2 := Quaternion(frames[q + 3], frames[q + 4], frames[q + 5], frames[q + 6])
		bodies[i].position = _replay_turn * from.lerp(to, w)
		bodies[i].basis = _replay_turn * Basis(r1.slerp(r2, w))
func _step_replay(delta: float) -> void:
	_time += delta
	_pose(_time)
	var impacts: PackedFloat32Array = _replay.impacts
	while _replay_impact * 2 < impacts.size() and impacts[_replay_impact * 2] <= _time:
		impact.emit(impacts[_replay_impact * 2 + 1])
		_replay_impact += 1
	if _time >= _replay.duration:
		rolling = false
		_replay = {}
		settled.emit(_replay_values.duplicate())
func _process(delta: float) -> void:
	# A reprodução acompanha os quadros de desenho para ficar suave em qualquer taxa de atualização.
	if rolling and not _replay.is_empty():
		_step_replay(delta)
func _physics_process(delta: float) -> void:
	if not rolling or not _replay.is_empty():
		return
	_time += delta
	var quiet := true
	var values: Array[int] = []
	for die: RigidBody3D in bodies:
		if die.linear_velocity.length() > 0.09 or die.angular_velocity.length() > 0.16:
			quiet = false
		values.append(top_face(die.basis))
	_still = _still + delta if quiet else 0.0
	if _still >= 0.25 and not values.has(0):
		rolling = false
		for die: RigidBody3D in bodies:
			die.freeze = true
		settled.emit(values)
	elif _still >= 0.25 or _time > _next_nudge:
		for die: RigidBody3D in bodies:
			if top_face(die.basis) == 0 or _time > _next_nudge:
				die.sleeping = false
				die.apply_central_impulse(Vector3(_rng.randf_range(-1, 1), 1.4, 0.45))
				die.apply_torque_impulse(Vector3(0.16, 0.08, -0.14))
		_next_nudge = _time + 3.0
		_still = 0.0
# Troca os números das faces para que a face que vai parar em cima mostre `wanted`.
# Feita antes do primeiro quadro, a troca é invisível.
# Troca também as faces opostas, preservando a regra de que faces opostas somam 7.
static func _relabel(die: RigidBody3D, shown: int, wanted: int) -> void:
	if shown == wanted:
		return
	var faces: Array[MeshInstance3D] = []
	for child: Node in die.get_children():
		if child is MeshInstance3D:
			faces.append(child)
	var a := shown - 1
	var b := wanted - 1
	_swap(faces[a], faces[b])
	if b != 5 - a:
		_swap(faces[5 - a], faces[5 - b])
static func _swap(first: MeshInstance3D, second: MeshInstance3D) -> void:
	var mesh := first.mesh
	first.mesh = second.mesh
	second.mesh = mesh
