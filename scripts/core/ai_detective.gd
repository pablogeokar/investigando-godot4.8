class_name AIDetective
extends RefCounted

const Level = PlayerSetup.Difficulty
const Category = CardData.Category

var _notes: DeductionNotepad
var _level: int
var _rng: RandomNumberGenerator


func _init(notes: DeductionNotepad, level: int, rng: RandomNumberGenerator) -> void:
	_notes = notes
	_level = level
	_rng = rng


func choose_refutation(options: Array[StringName], opponent: int) -> StringName:
	if _level == Level.MASTER:
		for id: StringName in options:
			if _notes.shown_to[opponent].has(id):
				return id
	return options[_rng.randi_range(0, options.size() - 1)]


func accusation() -> Dictionary:
	if _notes.solution.size() < 3:
		return {}
	var answer: Dictionary = _notes.solution
	var suspect: StringName = answer[Category.SUSPECT]
	if _level == Level.NOVICE and _rng.randf() < 0.02:
		var alternatives: Array = _notes.groups[Category.SUSPECT].duplicate()
		alternatives.erase(suspect)
		suspect = alternatives[_rng.randi_range(0, alternatives.size() - 1)]
	return GameRules.combination(suspect, answer[Category.WEAPON], answer[Category.ROOM])


func _choices(category: int, use_own: bool) -> Array[StringName]:
	var choices: Array[StringName] = []
	if use_own:
		for id: StringName in _notes.groups[category]:
			if _notes.known_cards.get(id) == DeductionNotepad.OWN:
				choices.append(id)
	if choices.is_empty():
		choices = _notes.candidates(category)
	GameRules.shuffle(choices, _rng)
	return choices


func suggestion(room: StringName, forbidden: String) -> Dictionary:
	var isolate: int = -1
	if _level == Level.MASTER and not _notes.solution.has(Category.ROOM) \
			and not _notes.known_cards.has(room):
		# Duas cartas próprias deixam apenas o local para contestar.
		isolate = Category.ROOM
	elif (_level == Level.DETECTIVE and _rng.randf() < 0.15) or _level == Level.MASTER:
		if not _notes.solution.has(Category.SUSPECT) and not _notes.solution.has(Category.WEAPON):
			isolate = _rng.randi_range(Category.SUSPECT, Category.WEAPON)
	var suspects: Array[StringName] = _choices(Category.SUSPECT, isolate in [Category.ROOM, Category.WEAPON])
	var weapons: Array[StringName] = _choices(Category.WEAPON, isolate in [Category.ROOM, Category.SUSPECT])
	for suspect: StringName in suspects:
		for weapon: StringName in weapons:
			if "|".join([suspect, weapon, room]) != forbidden:
				return GameRules.combination(suspect, weapon, room)
	return GameRules.combination(_notes.candidates(0)[0], _notes.candidates(1)[0], room)


func room_cost(id: StringName) -> int:
	if _notes.solution.size() == 3:
		return 0 if id == &"hall_central" else 1000
	if _notes.solution.has(Category.ROOM):
		if id == _notes.solution[Category.ROOM] or _notes.known_cards.get(id) == DeductionNotepad.OWN:
			return 0
		return 12
	if not _notes.known_cards.has(id):
		return 0
	return [4, 14, 32][_level]


func prefer_passage(target: StringName) -> bool:
	return room_cost(target) == 0


# A busca longa serve apenas ao planejamento. O controlador valida o trecho jogável.
func destination(routes: Dictionary, steps: int, legal: Dictionary) -> Variant:
	var best: int = 100000
	var choice: Variant = null
	for room: StringName in routes.room_entries:
		var path: Array[Vector2i] = routes.room_entries[room]
		var score: int = path.size() + room_cost(room)
		if score < best or (score == best and _rng.randf() < 0.5):
			best = score
			choice = room if path.size() <= steps else path[steps - 1]
	if choice == null and not legal.corridor_paths.is_empty():
		var cells: Array = legal.corridor_paths.keys()
		choice = cells[_rng.randi_range(0, cells.size() - 1)]
	return choice
