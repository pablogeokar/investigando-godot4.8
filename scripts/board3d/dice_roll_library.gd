class_name DiceRollLibrary
extends Resource
# Rolagens gravadas com a física da DiceTray3D. Gerado por tools/dice/record_dice_rolls.gd.
# Cada gravação: count, duration (s), finals (face de cima de cada dado ao parar),
# frames (por quadro e por dado: posição xyz + quaternion xyzw) e impacts (tempo, força).
const RATE := 60.0
@export var takes: Array[Dictionary] = []
func pick(count: int, rng: RandomNumberGenerator) -> Dictionary:
	var options: Array[Dictionary] = []
	for take: Dictionary in takes:
		if take.count == count:
			options.append(take)
	return options[rng.randi_range(0, options.size() - 1)] if not options.is_empty() else {}
