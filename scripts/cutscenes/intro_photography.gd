extends Node3D

const FRAMING: JSON = preload("res://data/cutscenes/intro_camera.json")
const RAIN := preload("res://assets/shaders/intro_rain.gdshader")
const WARM := Color("#ffb470")
const MOON := Color("#94baff")

@onready var _env: Environment = $WorldEnvironment.environment
@onready var _moon: DirectionalLight3D = $Luar
@onready var _key: SpotLight3D = $Pendente
@onready var _patio: Node3D = $Patio
@onready var _inside: Node3D = $Garagem

var _noise := FastNoiseLite.new()
var _lens := CameraAttributesPractical.new()
var _rain := ShaderMaterial.new()


func _ready() -> void:
	_noise.frequency = 1.0
	_rainfall()
	# O renderizador de compatibilidade (Web) usa neblina por distância e halos.
	var forward := RenderingServer.get_current_rendering_method() == "forward_plus"
	if forward:
		_env.volumetric_fog_enabled = true
		_env.volumetric_fog_density = 0.008
		_lens.dof_blur_far_enabled = true
		_lens.dof_blur_far_transition = 7.0
		_lens.dof_blur_amount = 0.055
	for side: float in [-1.0, 1.0]:
		_lamp(_patio, Vector3(side * 2.69, 2.3, -13.55), 2.7, 3.8)
		for i in 6:
			Atmosphere.halo(_patio, Vector3(side * 4.45, 2.415, -15.78 - 5.329 * i),
					Vector2.ONE * 1.8, Color(WARM, 0.45))
		for z: float in [-5.7, -9.09]:
			_lamp(_inside, Vector3(side * 3.17, 2.37, z), 1.75, 3.8)
		_lamp(_inside, Vector3(side * 2.87, 2.46, -12.32), 1.95, 3.5)
	_light(self, Vector3(0, 2.25, -13.8), MOON, 2.2, 7.4)
	# A luz dos postes recorta o rosto na virada e a luva no ombro.
	for z: float in [-22.0, -38.8]:
		_light(_patio, Vector3(-3.1, 2.37, z), WARM, 2.3, 4.9)
	_light(_inside, Vector3(0, 2.6, -3.6), Color("#ffe0b1"), 2.1, 7.2)
	_light(_inside, Vector3(-2.6, 2.8, -6.6), MOON, 2.4, 5.2)
	_light(_patio, Vector3(0, 2.55, -11.25), WARM, 3.2, 6.0)


func _rainfall() -> void:
	# Um único lote de gotas no exterior. O tempo da tomada também controla a chuva.
	var drops := MultiMesh.new()
	drops.transform_format = MultiMesh.TRANSFORM_3D
	var streak := QuadMesh.new()
	streak.size = Vector2(0.006, 0.135)
	_rain.shader = RAIN
	streak.material = _rain
	drops.mesh = streak
	drops.instance_count = 3400
	var rng := RandomNumberGenerator.new()
	rng.seed = 312
	for i in drops.instance_count:
		var offset := Vector3(rng.randf_range(-4.8, 4.8), rng.randf_range(0, 4), rng.randf_range(-44, -13.5))
		drops.set_instance_transform(i, Transform3D(Basis.IDENTITY, offset))
	var rain := MultiMeshInstance3D.new()
	rain.multimesh = drops
	rain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_patio.add_child(rain)


func _light(parent: Node3D, at: Vector3, tint: Color, energy: float, radius: float) -> void:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = tint
	light.light_energy = energy
	light.omni_range = radius
	light.omni_attenuation = 1.35
	parent.add_child(light)


func _lamp(parent: Node3D, at: Vector3, energy: float, radius: float) -> void:
	_light(parent, at, WARM, energy, radius)
	Atmosphere.halo(parent, at, Vector2.ONE * 1.3, Color(WARM, 0.46), 0.03)


func frame(camera: Camera3D, t: float, shake: float, anchor: Vector3) -> void:
	if not camera.current:
		camera.make_current()
	camera.attributes = _lens
	_patio.visible = t < 10.0
	_inside.visible = t >= 10.0
	_moon.visible = _patio.visible
	_key.visible = _inside.visible
	if t >= 21.0:
		_key.position.z = -8.85
	_env.fog_depth_begin = 2.4 if _patio.visible else 7.0
	_env.fog_depth_end = 16.0 if _patio.visible else 27.0
	if t < 21.0:
		_rain.set_shader_parameter("seconds", t)
		_follow(camera, t, shake, anchor)
	elif t < 32.0:
		_circle(camera, t)
	else:
		var dolly := smoothstep(32, 40, t)
		_aim(camera, Vector3(0.45, 2.6 - 0.22 * dolly, -2.8 - 1.2 * dolly),
				Vector3(0.68, 0.86, -9.1), 58)


func _aim(camera: Camera3D, eye: Vector3, target: Vector3, fov: float) -> void:
	camera.look_at_from_position(eye, target)
	camera.fov = fov
	_lens.dof_blur_far_distance = eye.distance_to(target) + 2.0


# O arquivo de enquadramentos usa metros no espaço do Blender, com Z para cima.
func _offset(pair: Array, weight: float) -> Vector3:
	var a: Array = pair[0]
	var b: Array = pair[1]
	return Vector3(a[0], a[2], -a[1]).lerp(Vector3(b[0], b[2], -b[1]), weight)


func _follow(camera: Camera3D, t: float, shake: float, anchor: Vector3) -> void:
	# Acompanhe o deslocamento do quadril sem transmitir à câmera o sobe e desce da passada.
	var frame_number := t * 30.0 + 1.0
	for shot: Dictionary in FRAMING.data:
		if frame_number >= shot.end + 1:
			continue
		var w := smoothstep(shot.start, shot.end, frame_number)
		var eye := anchor + _offset(shot.eye, w)
		var target := anchor + _offset(shot.target, w)
		if t < 10.0:
			var jitter := Vector3(_noise.get_noise_1d(t * 3.6), _noise.get_noise_1d(t * 4.1 + 11.2), 0)
			eye += jitter * shake * minf(1.0, eye.distance_to(target) / 3.8)
		else:
			_key.position.z = anchor.z - 0.44
		_aim(camera, eye, target, lerpf(shot.fov[0], shot.fov[1], w))
		return


func _circle(camera: Camera3D, t: float) -> void:
	var orbit := smoothstep(21, 32, t)
	var angle := deg_to_rad(52.0 - 120.0 * orbit)
	# Fecha o raio perto das paredes e sobe sobre o teto do automóvel.
	var rise := smoothstep(0.65, 1.0, orbit)
	var radius := 3.25 + 1.58 * sin(PI * orbit) - 1.12 * rise
	var eye := Vector3(0.68 + sin(angle) * radius, 3.35 - 0.85 * sin(PI * orbit) + 0.24 * rise,
			-8.45 + cos(angle) * radius)
	_aim(camera, eye, Vector3(0.68, 0.84, -9.25 + 0.27 * rise), 79.0 - 14.0 * sin(PI * orbit) + 6.0 * rise)

