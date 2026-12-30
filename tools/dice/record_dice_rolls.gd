extends Node
# Grava rolagens reais da DiceTray3D para a reprodução nas partidas online.
# Uso: godot --headless --fixed-fps 60 tools/dice/record_dice_rolls.tscn [-- --takes=32]
# Com --fixed-fps cada quadro avança 1/60 s de física, então a gravação roda mais rápido que o tempo real.
const OUTPUT := "res://data/dice/dice_rolls.res"
func _ready() -> void:
	var per_count := 32
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--takes="):
			per_count = int(argument.trim_prefix("--takes="))
	var tray := DiceTray3D.new()
	add_child(tray)
	await get_tree().process_frame
	var library := DiceRollLibrary.new()
	for count: int in [1, 2]:
		var made := 0
		while made < per_count:
			var take := await record(tray, count)
			if take.is_empty():
				continue
			library.takes.append(take)
			made += 1
	var error := ResourceSaver.save(library, OUTPUT, ResourceSaver.FLAG_COMPRESS)
	var finals := {}
	for take: Dictionary in library.takes:
		for face: int in take.finals:
			finals[face] = finals.get(face, 0) + 1
	print("Gravadas %d rolagens em %s (erro %d). Faces finais: %s" % [library.takes.size(), OUTPUT, error, finals])
	get_tree().quit(0 if error == OK else 1)
func record(tray: DiceTray3D, count: int) -> Dictionary:
	var frames := PackedFloat32Array()
	var impacts := PackedFloat32Array()
	var finals: Array[int] = []
	var time := [0.0]
	var on_impact := func(strength: float) -> void:
		impacts.append(time[0])
		impacts.append(strength)
	var on_settled := func(values: Array[int]) -> void: finals.assign(values)
	tray.impact.connect(on_impact)
	tray.settled.connect(on_settled)
	tray.roll(count)
	var steps := 0
	while true:
		for die: RigidBody3D in tray.bodies:
			var q := die.basis.get_rotation_quaternion()
			frames.append_array([die.position.x, die.position.y, die.position.z, q.x, q.y, q.z, q.w])
		if not tray.rolling:
			break
		await get_tree().physics_frame
		steps += 1
		time[0] = steps / DiceRollLibrary.RATE
		if steps > 60 * 12:
			break
	tray.impact.disconnect(on_impact)
	tray.settled.disconnect(on_settled)
	# Descarta rolagens que demoraram demais ou precisaram de muitos empurrões.
	if tray.rolling or finals.size() != count or steps > 60 * 5:
		tray.rolling = false
		return {}
	return {"count": count, "duration": steps / DiceRollLibrary.RATE, "finals": finals,
			"frames": frames, "impacts": impacts}
