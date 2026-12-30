class_name TileHighlighter3D
extends Node3D

signal exit_previewed(first_cell: Vector2i)

var tiles := MultiMeshInstance3D.new()
var path := MultiMeshInstance3D.new()
var routes: Dictionary = {}
var _entries: Dictionary = {}
var _last: Variant
var _camera: Camera3D
var _marker: Label3D


func _ready() -> void:
	add_child(tiles)
	add_child(path)
	path.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var dots := MultiMesh.new()
	dots.transform_format = MultiMesh.TRANSFORM_3D
	dots.use_colors = true
	dots.mesh = ModelKit.mesh_for(ModelKit.Shape.DRUM, true)
	path.multimesh = dots
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE
	var material := ShaderMaterial.new()
	material.shader = preload("res://assets/shaders/tile_highlight.gdshader")
	plane.material = material
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_colors = true
	batch.mesh = plane
	tiles.multimesh = batch
	tiles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hide()


func display(targets: Dictionary, camera: Camera3D, pawn: Pawn3D) -> void:
	clear()
	routes = targets
	_camera = camera
	_marker = ModelKit.label(pawn, "▼", Vector3.UP * 2.55, 0.48, CaseUI.GOLD, 0)
	_marker.font = CaseUI.SYMBOLS_FILE
	_marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_marker.outline_size = 22
	_marker.no_depth_test = true
	var batch := tiles.multimesh
	batch.instance_count = targets.corridor_paths.size() + targets.room_entries.size()
	var i := 0
	for cell: Vector2i in targets.corridor_paths:
		batch.set_instance_transform(i, Transform3D(Basis.IDENTITY, BoardLayout.grid_to_world(cell, 0.054)))
		batch.set_instance_color(i, Color("#eda422"))
		i += 1
	for id: StringName in targets.room_entries:
		var entry: Vector2i = targets.room_entries[id].back()
		_entries[entry] = id
		var label := ModelKit.label(tiles, "◆ " + AssetRegistry.cards[id].display_name,
				BoardLayout.grid_to_world(entry, 2.28), 0.44, Color("#64ffbc"), 0)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.outline_size = 28
		batch.set_instance_transform(i, Transform3D(Basis.IDENTITY, BoardLayout.grid_to_world(entry, 0.13)))
		batch.set_instance_color(i, Color("#37d590"))
		i += 1
	show()


func clear() -> void:
	hide()
	if is_instance_valid(_marker):
		_marker.queue_free()
		_marker = null
	_entries.clear()
	for child: Node in tiles.get_children():
		child.queue_free()
	routes = {}
	_last = null
	path.multimesh.visible_instance_count = 0


func pick(point: Vector2) -> Variant:
	if not visible or routes.is_empty():
		return null
	var hit: Variant = Plane(Vector3.UP, 0).intersects_ray(_camera.project_ray_origin(point), _camera.project_ray_normal(point))
	if hit == null:
		return null
	var cell := BoardLayout.world_to_grid(hit)
	if routes.corridor_paths.has(cell):
		return cell
	var room := _entries.get(cell, &"") as StringName
	if room != &"":
		return room
	for id: StringName in routes.room_entries:
		if AssetRegistry.board.rooms[id].bounds.has_point(cell):
			return id
	return null


func hover(point: Vector2) -> int:
	return preview(pick(point))


func preview(destination: Variant) -> int:
	var steps: Array[Vector2i] = []
	if destination is Vector2i:
		steps = routes.corridor_paths[destination]
	elif destination is StringName:
		steps = routes.room_entries[destination]
	if typeof(_last) == typeof(destination) and _last == destination:
		return steps.size()
	_last = destination
	if not steps.is_empty():
		exit_previewed.emit(steps[0])
	var dots := path.multimesh
	var count := 4 * steps.size() + 1 if not steps.is_empty() else 0
	if count > dots.instance_count:
		dots.instance_count = count
	dots.visible_instance_count = count
	for i: int in range(steps.size()):
		var center := BoardLayout.grid_to_world(steps[i], 0.17)
		var start := center if i == 0 else center.lerp(BoardLayout.grid_to_world(steps[i - 1], 0.17), 0.5)
		var end := center if i == steps.size() - 1 else center.lerp(BoardLayout.grid_to_world(steps[i + 1], 0.17), 0.5)
		for j: int in range(4):
			var t := j / 4.0
			var p := start.lerp(center, t).lerp(center.lerp(end, t), t)
			var index := 4 * i + j
			dots.set_instance_transform(index, Transform3D(Basis.from_scale(Vector3(0.15, 0.09, 0.15)), p))
			dots.set_instance_color(index, Color("#fff7ac"))
	if steps.size() > 0:
		var end := BoardLayout.grid_to_world(steps.back(), 0.17)
		dots.set_instance_transform(count - 1, Transform3D(Basis.from_scale(Vector3(0.4, 0.16, 0.4)), end))
		dots.set_instance_color(count - 1, ModelKit.WINE)
	return steps.size()
