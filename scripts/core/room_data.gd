class_name RoomData
extends Resource

class Door:
	var cell: Vector2i
	var outside: Vector2i
	var normal: Vector2i

var id: StringName
var display_name: String
var bounds: Rect2i
var doors: Array[Door] = []
var floor_type: StringName
var wall_theme: StringName
var secret_target: StringName
var passage_pair: StringName
var passage_color: Color
var hatch_cell: Vector2i = Vector2i(-1, -1)


static func is_integer(value: Variant) -> bool:
	return value is int or (value is float and is_finite(value) and value == floorf(value))


static func is_cell(value: Variant) -> bool:
	return value is Array and value.size() == 2 and is_integer(value[0]) and is_integer(value[1])


static func to_cell(value: Array) -> Vector2i:
	return Vector2i(value[0], value[1])


func parse(data: Dictionary, grid: Rect2i) -> String:
	for key: String in ["id", "name", "floor_type", "wall_theme"]:
		if not data.get(key) is String or data[key].strip_edges().is_empty():
			return "Campo ausente ou inválido: %s." % key
	id = data.id
	display_name = data.name
	floor_type = data.floor_type
	wall_theme = data.wall_theme
	if not data.get("bounds") is Dictionary:
		return "Limites ausentes."
	var box: Dictionary = data.bounds
	for key: String in ["x0", "z0", "x1", "z1"]:
		var limit: int = grid.size.y if key.begins_with("z") else grid.size.x
		if not is_integer(box.get(key)) or box[key] < 0 or box[key] >= limit:
			return "Limite inválido: %s." % key
	var first: Vector2i = Vector2i(box.x0, box.z0)
	var last: Vector2i = Vector2i(box.x1, box.z1)
	# O JSON inclui a última célula. Rect2i exclui o extremo final.
	bounds = Rect2i(first, last - first + Vector2i.ONE)
	if not bounds.has_area():
		return "Limites invertidos."
	if not data.get("doors") is Array or data.doors.size() not in [1, 2]:
		return "São necessárias uma ou duas portas."
	for entry: Variant in data.doors:
		if not entry is Dictionary or not is_cell(entry.get("cell")) \
				or not is_cell(entry.get("outside")) or not is_cell(entry.get("normal")):
			return "Coordenadas de porta inválidas."
		var door: Door = Door.new()
		door.cell = to_cell(entry.cell)
		door.outside = to_cell(entry.outside)
		door.normal = to_cell(entry.normal)
		if not bounds.has_point(door.cell) or not grid.has_point(door.outside) \
				or door.normal.length_squared() != 1 or door.outside != door.cell + door.normal:
			return "Porta ou normal inválida em %s." % door.cell
		doors.append(door)
	var passage: Variant = data.get("secret_passage")
	if passage == null:
		return ""
	if not passage is Dictionary or not passage.get("target_room") is String \
			or passage.target_room.is_empty() or passage.get("pair") not in ["A", "B"] \
			or not passage.get("color") is String or not Color.html_is_valid(passage.color) \
			or not is_cell(passage.get("hatch_cell")):
		return "Passagem secreta inválida."
	secret_target = passage.target_room
	passage_pair = passage.pair
	passage_color = Color.html(passage.color)
	hatch_cell = to_cell(passage.hatch_cell)
	if not bounds.has_point(hatch_cell):
		return "Alçapão fora do local."
	return ""
