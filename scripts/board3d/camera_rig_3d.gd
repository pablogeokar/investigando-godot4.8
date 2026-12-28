class_name CameraRig3D
extends Node3D

enum View { BOARD_DIORAMA, BOARD_ISOMETRIC, BOARD_TOP }
var camera := Camera3D.new()
var preset: View = View.BOARD_DIORAMA
var yaw := 0.0
var pitch := 46.0
var focus := Vector3(0, 0.3, 3.1)
var distance := 31.0
var tracking: Node3D
var cinematic := false
var input_enabled := true
var response := 6.0
var _fit := true
var _last_size := Vector2.ZERO
var _current_yaw := 0.0
var _current_pitch := 46.0
var _current_distance := 31.0


func _ready() -> void:
	camera.fov = 36.0
	camera.name = "BoardCamera"
	add_child(camera)
	camera.current = true
	distance = _fit_distance()
	_current_distance = distance
	position = focus
	_pose()


func _fit_distance() -> float:
	var rect := get_viewport().get_visible_rect().size
	var vertical := tan(deg_to_rad(camera.fov * 0.5)) * 0.94
	var horizontal := vertical * rect.aspect()
	var inverse := Basis.from_euler(Vector3(-deg_to_rad(pitch), yaw, 0)).inverse()
	var result := 31.0
	for x: int in [-1, 1]:
		for z: int in [-1, 1]:
			for y: float in [-0.6, 2.1]:
				var corner := inverse * (Vector3(x * 15.8, y, z * 16.6) - focus)
				result = maxf(result, corner.z + maxf(absf(corner.x) / horizontal, absf(corner.y) / vertical))
	return result


func select_view(view: View) -> void:
	preset = view
	cancel()
	yaw = PI / 4 if view == View.BOARD_ISOMETRIC else 0.0
	pitch = 82.0 if view == View.BOARD_TOP else 46.0
	focus = Vector3(0, 0.3, 3.1)
	if view != View.BOARD_DIORAMA:
		focus.z = 0.8 if view == View.BOARD_TOP else 4.5
	_fit = true
	distance = _fit_distance()


func cancel() -> void:
	cinematic = false
	tracking = null
	_fit = false


func follow_pawn(pawn: Node3D) -> void:
	cancel()
	tracking = pawn
	cinematic = true
	distance = 17.0


func door_entry_push(door: Door3D) -> void:
	cancel()
	cinematic = true
	yaw = door.rotation.y + 0.23
	pitch = 30.0
	focus = door.position + Vector3.UP * 0.9
	distance = 7.4


func _pose() -> void:
	rotation = Vector3(-deg_to_rad(_current_pitch), _current_yaw, 0)
	camera.position.z = _current_distance


func _process(delta: float) -> void:
	var direction := Vector2(
		int(Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT)) - int(Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT)),
		int(Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN)) - int(Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP)))
	if input_enabled and direction != Vector2.ZERO:
		_pan(direction.normalized() * delta * 10)
	if is_instance_valid(tracking):
		focus = tracking.global_position
	if _fit and _last_size != get_viewport().get_visible_rect().size:
		_last_size = get_viewport().get_visible_rect().size
		distance = _fit_distance()
	if position == focus and _current_pitch == pitch and _current_yaw == yaw and _current_distance == distance:
		return
	var t := 1.0 - exp(-delta * response)
	if position.distance_squared_to(focus) < 0.0000001 and absf(pitch - _current_pitch) < 0.0005 \
			and absf(angle_difference(_current_yaw, yaw)) < 0.00001 and absf(distance - _current_distance) < 0.0005:
		snap_to_target()
		return
	position = position.lerp(focus, t)
	_current_pitch = lerpf(_current_pitch, pitch, t)
	_current_yaw = lerp_angle(_current_yaw, yaw, t)
	_current_distance = lerpf(_current_distance, distance, t)
	_pose()


func _pan(delta: Vector2) -> void:
	cancel()
	focus += Vector3(delta.x, 0, delta.y).rotated(Vector3.UP, yaw)
	focus = focus.clamp(Vector3(-15.8, 0, -16.6), Vector3(15.8, 1, 16.6))


func _zoom(factor: float) -> void:
	cancel()
	distance = clampf(distance * factor, 11, maxf(40.0, _fit_distance()))


func zoom_step(factor: float) -> void:
	_zoom(factor)


func _orbit(delta: Vector2) -> void:
	cancel()
	yaw = wrapf(yaw - delta.x * 0.006, -PI, PI)
	pitch = clampf(pitch - delta.y * 0.25, 28, 82)


func _unhandled_input(event: InputEvent) -> void:
	if not input_enabled:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_TAB:
			select_view(((preset + 1) % 3) as View)
		elif event.keycode == KEY_HOME or event.keycode == KEY_R:
			select_view(View.BOARD_DIORAMA)
	elif event is InputEventMouseMotion:
		if event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
			_orbit(event.relative)
		elif event.button_mask & MOUSE_BUTTON_MASK_MIDDLE:
			_pan(-event.relative * distance / get_viewport().get_visible_rect().size.y)
		elif cinematic and event.relative.length() > 1:
			cancel()
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom(0.88)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom(1.14)
	elif event is InputEventMagnifyGesture:
		_zoom(1.0 / event.factor)
	elif event is InputEventPanGesture:
		_orbit(event.delta * 5)


func secret_passage_arc(t: float, a: Vector3, b: Vector3) -> void:
	if cinematic:
		focus = a.lerp(b, t)
		distance = 17.0 + sin(t * PI) * 19.0


func snap_to_target() -> void:
	_current_yaw = yaw
	_current_pitch = pitch
	_current_distance = distance
	position = focus
	_pose()
