class_name BoardGraph
extends RefCounted

const DIRECTIONS: Array[Vector2i] = [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]

var _layout: BoardLayout
var _rooms: Dictionary[Vector2i, StringName] = {}
var _entrances: Dictionary[Vector2i, StringName] = {}


func _init(layout: BoardLayout) -> void:
	_layout = layout
	for room: RoomData in layout.rooms.values():
		for x: int in range(room.bounds.position.x, room.bounds.end.x):
			for z: int in range(room.bounds.position.y, room.bounds.end.y):
				_rooms[Vector2i(x, z)] = room.id
		for door: RoomData.Door in room.doors:
			_entrances[door.outside] = room.id


func is_walkable_corridor(cell: Vector2i) -> bool:
	return BoardLayout.GRID.has_point(cell) and not _rooms.has(cell)


func get_room_at(cell: Vector2i) -> StringName:
	return _rooms.get(cell, &"")


func get_door_entries(room_id: StringName) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var room: RoomData = _layout.rooms.get(room_id)
	if room:
		for door: RoomData.Door in room.doors:
			result.append({"cell": door.cell, "outside": door.outside, "normal": door.normal})
	return result


func get_secret_target(room_id: StringName) -> StringName:
	var room: RoomData = _layout.rooms.get(room_id)
	return room.secret_target if room else &""


func get_door_blocked_status(room_id: StringName, occupied_cells: Dictionary) -> bool:
	var room: RoomData = _layout.rooms.get(room_id)
	if not room:
		return false
	for door: RoomData.Door in room.doors:
		if not occupied_cells.has(door.outside):
			return false
	return true


# A origem não custa passo. O caminho de entrada termina na soleira interna.
func compute_reachable_targets(start_room: StringName, start_cell: Vector2i, steps: int,
		occupied_corridor_cells: Dictionary, forbidden_reenter_room: StringName = &"") -> Dictionary:
	var paths: Dictionary = {}
	var entries: Dictionary = {}
	var result: Dictionary = {"corridor_paths": paths, "room_entries": entries}
	if steps <= 0:
		return result
	var queue: Array[Vector2i] = []
	if start_room.is_empty():
		if not is_walkable_corridor(start_cell):
			return result
		queue.append(start_cell)
		var origin: Array[Vector2i] = []
		paths[start_cell] = origin
	elif _layout.rooms.has(start_room):
		for door: RoomData.Door in _layout.rooms[start_room].doors:
			if not occupied_corridor_cells.has(door.outside):
				queue.append(door.outside)
				var exit_path: Array[Vector2i] = [door.outside]
				paths[door.outside] = exit_path
	var head: int = 0
	while head < queue.size():
		var cell: Vector2i = queue[head]
		head += 1
		var path: Array[Vector2i] = paths[cell]
		if path.size() >= steps:
			continue
		var room: StringName = _entrances.get(cell, &"")
		if room != &"" and room != start_room and room != forbidden_reenter_room and not entries.has(room):
			for door: RoomData.Door in _layout.rooms[room].doors:
				if door.outside == cell:
					var entry: Array[Vector2i] = path.duplicate()
					entry.append(door.cell)
					entries[room] = entry
					break
		for direction: Vector2i in DIRECTIONS:
			var next: Vector2i = cell + direction
			if paths.has(next) or occupied_corridor_cells.has(next) or not is_walkable_corridor(next):
				continue
			var route: Array[Vector2i] = path.duplicate()
			route.append(next)
			paths[next] = route
			queue.append(next)
	if start_room.is_empty():
		paths.erase(start_cell)
	return result
