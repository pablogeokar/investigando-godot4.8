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


func _ready() -> void:
	custom_minimum_size = Vector2(524, 358)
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


func _physics_process(delta: float) -> void:
	if not rolling:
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
