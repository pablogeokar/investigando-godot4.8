class_name GameRules
extends RefCounted


static func combination(suspect: StringName, weapon: StringName, room: StringName) -> Dictionary:
	return {"suspect": suspect, "weapon": weapon, "room": room}


static func is_valid(cards: Dictionary, guess: Dictionary, full: bool) -> bool:
	var keys: Array[String] = ["suspect", "weapon", "room"]
	for category: int in range(keys.size()):
		var card: CardData = cards.get(guess.get(keys[category], &""))
		if not card or card.category != category or (not full and not card.classic_six):
			return false
	return true


static func can_accuse(config: MatchConfig, room: StringName) -> bool:
	return not config.require_hall_for_accusation or room == &"hall_central"


static func matches(hand: Array[StringName], guess: Array[StringName]) -> Array[StringName]:
	var result: Array[StringName] = []
	for id: StringName in guess:
		if id in hand:
			result.append(id)
	return result


static func roll(count: int, rng: RandomNumberGenerator) -> Array[int]:
	var values: Array[int] = []
	for i: int in range(count):
		values.append(rng.randi_range(1, 6))
	return values


static func shuffle(ids: Array[StringName], rng: RandomNumberGenerator) -> void:
	for i: int in range(ids.size() - 1, 0, -1):
		var j: int = rng.randi_range(0, i)
		var temp: StringName = ids[i]
		ids[i] = ids[j]
		ids[j] = temp


static func total(values: Array[int]) -> int:
	var result: int = 0
	for value: int in values:
		result += value
	return result
