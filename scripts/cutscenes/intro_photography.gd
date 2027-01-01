extends Node3D

const WARM := Color("#ffb470")
const MOON := Color("#94baff")

@onready var _env: Environment = $WorldEnvironment.environment
@onready var _moon: DirectionalLight3D = $Luar
@onready var _key: SpotLight3D = $Pendente
@onready var _patio: Node3D = $Patio
@onready var _inside: Node3D = $Garagem

var _noise := FastNoiseLite.new()
var _lens := CameraAttributesPractical.new()


func _ready() -> void:
	_noise.frequency = 1.0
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
		for i in 5:
			Atmosphere.halo(_patio, Vector3(side * 4.45, 2.415, -15.78 - 5.329 * i),
					Vector2.ONE * 1.8, Color(WARM, 0.45))
		for z: float in [-5.7, -9.09]:
			_lamp(_inside, Vector3(side * 3.17, 2.37, z), 1.75, 3.8)
		_lamp(_inside, Vector3(side * 2.87, 2.46, -12.32), 1.95, 3.5)
	_light(self, Vector3(0, 2.25, -13.8), MOON, 5.2, 7.4)
	_light(_inside, Vector3(0, 2.6, -3.6), Color("#ffe0b1"), 2.1, 7.2)
	_light(_inside, Vector3(-2.6, 2.8, -6.6), MOON, 2.4, 5.2)
	_light(_patio, Vector3(0, 2.55, -11.25), WARM, 3.2, 6.0)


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


func frame(camera: Camera3D, t: float, shake: float) -> void:
	if not camera.current:
		camera.make_current()
	camera.attributes = _lens
	_patio.visible = t < 10.0
	_inside.visible = t >= 10.0
	_moon.visible = _patio.visible
	_key.visible = _inside.visible
	if t >= 21.0:
		_key.position.z = -8.85
	_env.fog_depth_begin = 4.0 if _patio.visible else 7.0
	_env.fog_depth_end = 23.0 if _patio.visible else 27.0
	if t < 10.0:
		_pursuit(camera, t, shake)
	elif t < 21.0:
		_drag(camera, t)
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


func _pursuit(camera: Camera3D, t: float, shake: float) -> void:
	# A câmera recua pelo pátio, depois deixa os dois corredores passarem pela lente.
	var distance := 10.44 + t * 2.53 - 0.86 * smoothstep(2.1, 3.03, t)
	var exit := smoothstep(0.2, 2.65, t)
	var side := -1.42 * cos(t * 0.53) - 0.88 * sin(t * 0.328)
	var eye := Vector3(lerpf(side, 0.10, smoothstep(6.7, 8.1, t)), 0.88 + 0.22 * sin(t * 0.31),
			-minf(32.3, distance + lerpf(7.48, 4.95, exit)))
	eye += Vector3(_noise.get_noise_1d(t * 3.6), _noise.get_noise_1d(t * 4.1 + 11.2), 0) * shake
	var target := Vector3(0.24 - 0.33 * exit, 1.13 - 0.14 * exit, -minf(distance, 28.94))
	_aim(camera, eye, target, lerpf(60.0, 52.0, exit))


func _drag(camera: Camera3D, t: float) -> void:
	var walk := smoothstep(10.0, 16.13, t)
	var leave := smoothstep(16.4, 19.85, t)
	var tilt := smoothstep(19.43, 21.0, t)
	var travel := 4.03 * (0.8 * clampf((t - 10.0) / 5.8, 0, 1) + 0.2 * walk)
	_key.position.z = -4.9 - 3.95 * walk
	var eye := Vector3(2.15 + 0.36 * walk - 0.95 * leave, 1.27 + 0.18 * walk + 1.36 * leave + 0.16 * tilt,
			-0.32 - 3.23 * walk - 0.89 * leave)
	var target := Vector3(0.34 + 0.31 * walk - 0.14 * leave, 0.87 - 0.33 * leave - 0.25 * tilt,
			-4.7 - travel - 0.55 * leave + 0.67 * tilt)
	_aim(camera, eye, target, 66 - 10 * walk + 7 * leave - 9 * tilt)


func _circle(camera: Camera3D, t: float) -> void:
	var orbit := smoothstep(21, 32, t)
	var angle := deg_to_rad(52.0 - 120.0 * orbit)
	# Fecha o raio perto das paredes e sobe sobre o teto do automóvel.
	var rise := smoothstep(0.65, 1.0, orbit)
	var radius := 3.25 + 1.58 * sin(PI * orbit) - 1.12 * rise
	var eye := Vector3(0.68 + sin(angle) * radius, 3.35 - 0.85 * sin(PI * orbit) + 0.24 * rise,
			-8.45 + cos(angle) * radius)
	_aim(camera, eye, Vector3(0.68, 0.84, -9.25 + 0.27 * rise), 79.0 - 14.0 * sin(PI * orbit) + 6.0 * rise)

