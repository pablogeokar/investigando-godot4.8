class_name Door3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
var room_id: StringName
var data: RoomData.Door
var opened: bool = false
var _motion: Tween
var arrow: Node3D
var halo: MeshInstance3D
var _reachable := false


func setup(id: StringName, door: RoomData.Door) -> void:
	room_id = id
	data = door
	position = BoardLayout.grid_to_world(door.cell).lerp(BoardLayout.grid_to_world(door.outside), 0.5)
	rotation.y = atan2(door.normal.x, door.normal.y)
	var kit := K.new()
	for side: int in [-1, 1]:
		kit.box(Vector3(side * 0.495, 0.79, 0), Vector3(0.11, 1.52, 0.19), K.WOOD)
		kit.box(Vector3(side * 0.495, 0.8, 0.1), Vector3(0.05, 1.5, 0.03), K.GOLD)
	kit.box(Vector3(0, 1.56, 0), Vector3(1.24, 0.14, 0.3), K.GOLD)
	kit.box(Vector3(0, 1.67, 0), Vector3(1.05, 0.09, 0.22), K.WOOD)
	kit.box(Vector3(0, 0.034, 0), Vector3(1, 0.067, 0.26), K.BRASS)
	# O corte da maquete acompanha o rodapé, com a porta inteira na aproximação.
	var frame := Node3D.new()
	frame.name = "Frame"
	add_child(frame)
	kit.build(frame)
	frame.scale.y = _closed_height()
	$HingePivot.scale.y = frame.scale.y
	kit.box(Vector3(0.44, 0.71, 0), Vector3(0.88, 1.42, 0.08), Color("#562719"))
	for y: float in [0.31, 0.99]:
		for side: int in [-1, 1]:
			kit.box(Vector3(0.44, y, 0.042 * side), Vector3(0.68, 0.49, 0.023), K.BRASS)
			kit.box(Vector3(0.44, y, 0.057 * side), Vector3(0.62, 0.43, 0.018), Color("#823d22"))
	kit.build($HingePivot)
	kit.disc(Vector3.ZERO, 0.1, 0.1, K.GOLD, K.Shape.BALL)
	kit.box(Vector3(-0.08, 0, 0.03), Vector3(0.18, 0.04, 0.045), K.GOLD)
	kit.build($HingePivot/Handle, null, false)
	arrow = Node3D.new()
	arrow.name = "Arrow"
	arrow.position = Vector3(0, 0.015, 0.5)
	add_child(arrow)
	for layer: int in range(2):
		var width := 0.22 - layer * 0.092
		var color := K.WOOD if layer == 0 else Color("#ffcc56")
		var y := layer * 0.019
		kit.box(Vector3(0, y, 0.04), Vector3(width, 0.021, 0.59), color)
		for side: int in [-1, 1]:
			kit.box(Vector3(side * 0.126, y, -0.122), Vector3(width, 0.021, 0.43), color, Vector3(0, side * 0.78, 0))
	kit.build(arrow, null, false)
	halo = Atmosphere.halo(self, Vector3(0, 0.86, 0.24), Vector2(2.2, 3), Color("#ffb344a0"), 0.12)
	halo.hide()
	$WarmLight.hide()


func _closed_height() -> float:
	return 1.0 if data.normal == Vector2i.UP else 0.23


func set_open(value: bool, duration: float = 1.0) -> Tween:
	if _motion and _motion.is_valid():
		_motion.kill()
	opened = value
	if opened:
		$WarmLight.show()
	halo.visible = value or _reachable
	_motion = create_tween().set_parallel().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	for part: Node3D in [$Frame, $HingePivot]:
		_motion.tween_property(part, "scale:y", 1.0 if value else _closed_height(), duration * 0.3)
	_motion.tween_property($HingePivot/Handle, "rotation:z", 0.55 if value else 0.0, duration * 0.2)
	_motion.tween_property($HingePivot, "rotation:y", PI / 2 if value else 0.0, duration * 0.85).set_delay(duration * 0.15)
	_motion.tween_property($WarmLight, "light_energy", 2.1 if value else 0.0, duration)
	if not value:
		_motion.finished.connect(_update_light)
	return _motion


func highlight(active: bool) -> void:
	_reachable = active
	halo.visible = active or opened
	arrow.scale = Vector3.ONE * (1.2 if active else 1.0)
	_update_light()


func _update_light() -> void:
	if not opened:
		$WarmLight.visible = _reachable
		$WarmLight.light_energy = 2.5 if _reachable else 0.0
