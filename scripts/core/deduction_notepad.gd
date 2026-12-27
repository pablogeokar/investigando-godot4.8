class_name DeductionNotepad
extends Resource

enum Mark { EMPTY, NO, YES, MAYBE }
const OWN: int = -2

@export_storage var viewer: int
@export_storage var groups: Array = []
@export_storage var marks: Dictionary = {}
@export_storage var known_cards: Dictionary = {}
@export_storage var eliminated_from_player: Dictionary = {}
@export_storage var positive_clauses: Array[Dictionary] = []
@export_storage var solution: Dictionary = {}
@export_storage var shown_to: Dictionary = {}
@export_storage var automatic: bool


func setup(index: int, count: int, deck: Array, hand: Array[StringName], auto_mark: bool) -> void:
	viewer = index
	groups = deck.duplicate(true)
	automatic = auto_mark
	for i: int in range(count):
		eliminated_from_player[i] = {}
		shown_to[i] = {}
	for group: Array in groups:
		for id: StringName in group:
			var row: Array[int] = []
			row.resize(count)
			marks[id] = row
			if id in hand:
				_learn(id, OWN)
			else:
				eliminated_from_player[viewer][id] = true
	_propagate()


func cycle_mark(id: StringName, index: int) -> void:
	if marks.has(id) and eliminated_from_player.has(index):
		marks[id][index] = (marks[id][index] + 1) % Mark.size()


func _learn(id: StringName, owner: int) -> void:
	known_cards[id] = owner
	if automatic:
		var holder: int = viewer if owner == OWN else owner
		for index: int in eliminated_from_player:
			marks[id][index] = Mark.YES if index == holder else Mark.NO


func observe(record: SuggestionRecord, reason_about_others: bool) -> void:
	if record.refuter_index == viewer:
		shown_to[record.suggester_index][record.shown_card_id] = true
	elif record.suggester_index == viewer and record.refuter_index >= 0:
		_learn(record.shown_card_id, record.refuter_index)
	elif record.refuter_index >= 0 and reason_about_others:
		positive_clauses.append({"owner": record.refuter_index, "options": record.ids()})
	if reason_about_others or (record.suggester_index == viewer and record.refuter_index == -1):
		for passer: int in record.passed_player_indices:
			for id: StringName in record.ids():
				eliminated_from_player[passer][id] = true
				if automatic:
					marks[id][passer] = Mark.NO
	_propagate()


func _propagate() -> void:
	var changed: bool = true
	while changed:
		changed = false
		for category: int in range(groups.size()):
			if solution.has(category):
				continue
			var unknown: Array[StringName] = []
			for id: StringName in groups[category]:
				if known_cards.has(id):
					continue
				unknown.append(id)
				var excluded: bool = true
				for owner: int in eliminated_from_player:
					if not eliminated_from_player[owner].has(id):
						excluded = false
						break
				if excluded:
					solution[category] = id
					break
			if not solution.has(category) and unknown.size() == 1:
				solution[category] = unknown[0]
		for i: int in range(positive_clauses.size() - 1, -1, -1):
			var clause: Dictionary = positive_clauses[i]
			var options: Array[StringName] = []
			var satisfied: bool = false
			for id: StringName in clause.options:
				if known_cards.get(id) == clause.owner:
					satisfied = true
					break
				if not known_cards.has(id) and id not in solution.values() \
						and not eliminated_from_player[clause.owner].has(id):
					options.append(id)
			if satisfied or options.size() <= 1:
				positive_clauses.remove_at(i)
				if not satisfied and options.size() == 1:
					_learn(options[0], clause.owner)
					changed = true
			else:
				clause.options = options


func candidates(category: int) -> Array[StringName]:
	var result: Array[StringName] = []
	if solution.has(category):
		result.append(solution[category])
	else:
		for id: StringName in groups[category]:
			if not known_cards.has(id):
				result.append(id)
	return result
