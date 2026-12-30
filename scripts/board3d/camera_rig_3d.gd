class_name CameraRig3D
extends Node3D

enum View { BOARD_DIORAMA, BOARD_ISOMETRIC, BOARD_TOP }
const PAWN_CENTER := Vector3.UP * 0.61
const FOLLOW_DISTANCE := 5.1
const FOLLOW_PITCH := 36.0
# O lado norte aproveita o recorte das paredes altas da maquete.
const FOLLOW_YAW := PI - 0.28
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
var _travelling := false
var _route_bounds := AABB()
var _base_fov := 36.0
var _touches: Dictionary = {}
var _touch_dragged := false
var _touch_start := Vector2.ZERO
var _last_pinch_dist := 0.0
var _last_two_center := Vector2.ZERO
var _ignore_next_tap_ms := 0


func _ready() -> void:
	camera.fov = _base_fov
	camera.name = "BoardCamera"
	add_child(camera)
	camera.current = true
	_sync_fov()
	distance = _fit_distance()
	_current_distance = distance
	position = focus
	_pose()


func _viewport_rect() -> Vector2:
	var rect := get_viewport().get_visible_rect().size
	if rect.x <= 1.0 or rect.y <= 1.0:
		return Vector2(1440.0, 900.0)
	return rect


func _aspect() -> float:
	var rect := _viewport_rect()
	return rect.x / maxf(rect.y, 1.0)


func _narrow_scale() -> float:
	# Em retrato, afasta levemente tomadas próximas para não cortar peões/portas.
	return 1.0 / clampf(_aspect(), 0.58, 1.0)


func _sync_fov() -> void:
	var aspect := _aspect()
	# No desktop/paisagem mantém exatamente 36°. No retrato abre o FOV gradualmente sem efeito olho-de-peixe.
	var target_fov := _base_fov
	if aspect < 1.0:
		target_fov = lerpf(56.0, _base_fov, clampf((aspect - 0.45) / 0.55, 0.0, 1.0))
	if absf(camera.fov - target_fov) > 0.05:
		camera.fov = target_fov


func _fit_distance() -> float:
	_sync_fov()
	var rect := _viewport_rect()
	var aspect := rect.x / maxf(rect.y, 1.0)
	var portrait := aspect < 1.0
	var route := _route_bounds.has_volume()
	var bounds := _route_bounds if route else AABB(Vector3(-15.8, -0.6, -16.6), Vector3(31.6, 2.7, 33.2))
	var half_height := tan(deg_to_rad(camera.fov * 0.5))
	# No retrato reserva margem vertical extra para o banner superior e a barra de ações inferior.
	var v_margin := (0.56 if portrait else 0.61) if route else (0.76 if portrait else 0.94)
	var h_margin := (0.86 if portrait else 0.78) if route else (0.94 if portrait else 0.94)
	var vertical := half_height * v_margin
	var horizontal := half_height * aspect * h_margin
	var inverse := Basis.from_euler(Vector3(-deg_to_rad(pitch), yaw, 0)).inverse()
	var result := 9.0 if route else 31.0
	for i in 8:
		var corner := inverse * (bounds.get_endpoint(i) - focus)
		result = maxf(result, corner.z + maxf(absf(corner.x) / horizontal, absf(corner.y) / vertical))
	return result


func is_touch_dragging() -> bool:
	return _touches.size() > 1 or _touch_dragged or Time.get_ticks_msec() < _ignore_next_tap_ms


func select_view(view: View) -> void:
	preset = view
	cancel()
	yaw = PI / 4 if view == View.BOARD_ISOMETRIC else 0.0
	pitch = 82.0 if view == View.BOARD_TOP else 46.0
	focus = Vector3(0, 0.3, 3.1)
	if view != View.BOARD_DIORAMA:
		focus.z = 0.8 if view == View.BOARD_TOP else 4.5
	elif _aspect() < 1.0:
		# No retrato desloca o foco ligeiramente para baixo para centralizar o tabuleiro entre os painéis.
		focus.z = 1.6
	_fit = true
	distance = _fit_distance()


func cancel() -> void:
	cinematic = false
	tracking = null
	_fit = false
	_route_bounds = AABB()


func frame_routes(bounds: AABB) -> void:
	cancel()
	_route_bounds = bounds
	focus = bounds.get_center()
	pitch = 62.0
	yaw = PI
	_fit = true
	distance = _fit_distance()


func follow_pawn(pawn: Node3D, angle := FOLLOW_YAW) -> void:
	cancel()
	_sync_fov()
	tracking = pawn
	cinematic = true
	focus = pawn.global_position + PAWN_CENTER
	yaw = angle
	pitch = FOLLOW_PITCH
	distance = FOLLOW_DISTANCE * _narrow_scale()


func focus_room(center: Vector3) -> void:
	cancel()
	_sync_fov()
	cinematic = true
	focus = center + Vector3.UP * 0.65
	yaw = FOLLOW_YAW
	pitch = 46.0
	distance = 12.0 * _narrow_scale()


# Sobe no meio da travessia e desacelera antes de acompanhar o primeiro passo.
func travel(speed: float) -> void:
	var start := position
	var start_pitch := _current_pitch
	var start_yaw := _current_yaw
	var start_distance := _current_distance
	var span := start.distance_to(focus)
	var zoom := absf(start_distance - distance)
	var turn := absf(angle_difference(start_yaw, yaw))
	if span < 0.05 and zoom < 0.05 and turn < 0.01 and absf(start_pitch - pitch) < 0.1:
		snap_to_target()
		return
	var duration := clampf(0.36 + span * 0.057 + zoom * 0.021 + turn * 0.26, 0.4, 2.3)
	duration *= sqrt(6.0 / response) / speed
	var lift := minf(span * 0.41 + turn * 0.8, 12.0)
	_travelling = true
	var tween := create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tween.tween_method(func(t: float) -> void:
		var arc := sin(PI * t) * lift
		position = start.lerp(focus, t)
		_current_yaw = lerp_angle(start_yaw, yaw, t)
		_current_pitch = lerpf(start_pitch, pitch, t) + arc * 1.6
		_current_distance = lerpf(start_distance, distance, t) + arc
		_pose()
	, 0.0, 1.0, duration)
	await tween.finished
	_travelling = false
	snap_to_target()


func door_entry_push(door: Door3D) -> void:
	cancel()
	_sync_fov()
	cinematic = true
	yaw = door.rotation.y + 0.23
	pitch = 30.0
	focus = door.position + Vector3.UP * 0.9
	distance = 5.8 * _narrow_scale()


func _pose() -> void:
	rotation = Vector3(-deg_to_rad(_current_pitch), _current_yaw, 0)
	camera.position.z = _current_distance


func _process(delta: float) -> void:
	if _travelling:
		return
	var direction := Vector2(
		int(Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT)) - int(Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT)),
		int(Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN)) - int(Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP)))
	if input_enabled and direction != Vector2.ZERO:
		_pan(direction.normalized() * delta * 10)
	if is_instance_valid(tracking):
		focus = tracking.global_position + PAWN_CENTER
	var vp_size := _viewport_rect()
	if _last_size != vp_size:
		_last_size = vp_size
		_sync_fov()
		if _fit:
			distance = _fit_distance()
	if position == focus and _current_pitch == pitch and _current_yaw == yaw and _current_distance == distance:
		return
	var t := 1.0 - exp(-delta * response)
	if position.distance_squared_to(focus) < 0.0000001 and absf(pitch - _current_pitch) < 0.0005 \
			and absf(angle_difference(_current_yaw, yaw)) < 0.00001 and absf(distance - _current_distance) < 0.0005:
		snap_to_target()
		return
	var follow := 1.0 - exp(-delta * maxf(18.0, response * 3.0)) if tracking else t
	position = position.lerp(focus, follow)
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
	distance = clampf(distance * factor, 3.5, maxf(40.0, _fit_distance()))


func zoom_step(factor: float) -> void:
	_zoom(factor)


func _orbit(delta: Vector2) -> void:
	cancel()
	yaw = wrapf(yaw - delta.x * 0.006, -PI, PI)
	pitch = clampf(pitch - delta.y * 0.25, 28, 82)


func _input(event: InputEvent) -> void:
	# O dedo pode terminar sobre um botão que consome o evento antes do
	# _unhandled_input. Não deixe a câmera presa em um gesto de pinça.
	if not event is InputEventScreenTouch or event.pressed or not _touches.erase(event.index):
		return
	if _touch_dragged:
		_ignore_next_tap_ms = Time.get_ticks_msec() + 180
	if _touches.size() < 2:
		_last_pinch_dist = 0.0
	if _touches.is_empty():
		_touch_dragged = false


func _unhandled_input(event: InputEvent) -> void:
	if not input_enabled or _travelling:
		return
	if event is InputEventScreenTouch:
		if event.pressed:
			_touches[event.index] = event.position
			if _touches.size() == 1:
				_touch_start = event.position
				_touch_dragged = false
			elif _touches.size() == 2:
				var pts := _touches.values()
				_last_pinch_dist = (pts[0] as Vector2).distance_to(pts[1] as Vector2)
				_last_two_center = ((pts[0] as Vector2) + (pts[1] as Vector2)) * 0.5
				_touch_dragged = true
				_ignore_next_tap_ms = Time.get_ticks_msec() + 180
		return
	elif event is InputEventScreenDrag:
		if not _touches.has(event.index):
			return
		_touches[event.index] = event.position
		if _touches.size() == 1:
			if not _touch_dragged and event.position.distance_to(_touch_start) > 10.0:
				_touch_dragged = true
			if _touch_dragged:
				var h := maxf(_viewport_rect().y, 1.0)
				_pan(-event.relative * distance / h)
				_ignore_next_tap_ms = Time.get_ticks_msec() + 140
		elif _touches.size() >= 2:
			var pts := _touches.values()
			var p0: Vector2 = pts[0]
			var p1: Vector2 = pts[1]
			var dist := p0.distance_to(p1)
			var center := (p0 + p1) * 0.5
			if _last_pinch_dist > 10.0 and dist > 10.0:
				_zoom(clampf(_last_pinch_dist / dist, 0.72, 1.38))
			if _last_two_center != Vector2.ZERO:
				_orbit((center - _last_two_center) * 1.15)
			_last_pinch_dist = dist
			_last_two_center = center
			_touch_dragged = true
			_ignore_next_tap_ms = Time.get_ticks_msec() + 180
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
			_pan(-event.relative * distance / maxf(_viewport_rect().y, 1.0))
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
