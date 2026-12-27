class_name BoardLayout
extends RefCounted

const GRID: Rect2i = Rect2i(0, 0, 28, 28)
const TILE_SIZE: float = 1.0

var rooms: Dictionary[StringName, RoomData] = {}
var spawns: Dictionary[StringName, Vector2i] = {}


static func grid_to_world(cell: Vector2i, y: float = 0.0) -> Vector3:
	var center: Vector2 = (Vector2(GRID.size) - Vector2.ONE) / 2.0
	var offset: Vector2 = (Vector2(cell) - center) * TILE_SIZE
	return Vector3(offset.x, y, offset.y)


static func world_to_grid(pos: Vector3) -> Vector2i:
	var cell: Vector2 = Vector2(pos.x, pos.z) / TILE_SIZE + Vector2(GRID.size) / 2.0
	return Vector2i(cell.floor())


func is_corridor(cell: Vector2i) -> bool:
	if not GRID.has_point(cell):
		return false
	for room: RoomData in rooms.values():
		if room.bounds.has_point(cell):
			return false
	return true


func parse(data: Variant, cards: Dictionary[StringName, CardData]) -> String:
	if not data is Dictionary or data.get("grid_width") != GRID.size.x \
			or data.get("grid_height") != GRID.size.y or data.get("tile_size") != TILE_SIZE:
		return "A grade deve medir 28 × 28 com células de 1 m."
	if not data.get("rooms") is Array or data.rooms.size() != 11:
		return "O tabuleiro exige 11 locais."
	if not data.get("spawns") is Array or data.spawns.size() != 8:
		return "O tabuleiro exige 8 posições iniciais."
	rooms.clear()
	spawns.clear()
	for entry: Variant in data.rooms:
		if not entry is Dictionary:
			return "Local inválido."
		var room: RoomData = RoomData.new()
		var error: String = room.parse(entry, GRID)
		if not error.is_empty():
			return "%s: %s" % [room.id, error]
		var card: CardData = cards.get(room.id)
		if card == null or card.category != CardData.Category.ROOM \
				or card.display_name != room.display_name or rooms.has(room.id):
			return "Local repetido ou incompatível com a carta: %s." % room.id
		for other: RoomData in rooms.values():
			if room.bounds.intersects(other.bounds):
				return "Sobreposição entre %s e %s." % [room.id, other.id]
		rooms[room.id] = room
	for spawn: Variant in data.spawns:
		if not spawn is Dictionary or not spawn.get("suspect_id") is String \
				or not RoomData.is_cell(spawn.get("cell")) or not spawn.get("color") is String:
			return "Posição inicial inválida."
		var id: StringName = spawn.suspect_id
		var suspect: CardData = cards.get(id)
		var cell: Vector2i = RoomData.to_cell(spawn.cell)
		if suspect == null or suspect.category != CardData.Category.SUSPECT \
				or spawns.has(id) or cell in spawns.values() or not is_corridor(cell) \
				or "#" + suspect.accent_color.to_html(false) != spawn.color.to_lower():
			return "Posição inicial ou cor inválida: %s." % id
		spawns[id] = cell
	return _validate_connections()


func _validate_connections() -> String:
	var entrances: Array[Vector2i] = []
	var pairs: Dictionary = {&"A": 0, &"B": 0}
	for room: RoomData in rooms.values():
		for door: RoomData.Door in room.doors:
			if not is_corridor(door.outside) or door.outside in entrances or door.outside in spawns.values():
				return "Entrada bloqueada ou repetida em %s." % room.id
			entrances.append(door.outside)
		if room.secret_target.is_empty():
			continue
		var target: RoomData = rooms.get(room.secret_target)
		if target == null or target == room or target.secret_target != room.id \
				or target.passage_pair != room.passage_pair or target.passage_color != room.passage_color:
			return "Passagem sem par válido em %s." % room.id
		pairs[room.passage_pair] += 1
	if entrances.size() != 16 or pairs[&"A"] != 2 or pairs[&"B"] != 2:
		return "São necessárias 16 entradas e duas passagens de ida e volta."
	return ""
