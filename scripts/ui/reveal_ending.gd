class_name RevealEnding
extends RefCounted


static func present(world: BoardWorld) -> void:
	var rig := world.rig
	rig.cancel()
	rig.yaw = 0
	rig.pitch = 32
	rig.focus = Vector3(-1.48, 1.24, 15.4)
	var vp := world.get_viewport().get_visible_rect().size
	var aspect := vp.x / maxf(vp.y, 1.0)
	rig.distance = 8.2 * (1.0 / clampf(aspect, 0.56, 1.0)) if aspect < 1.0 else 8.2
	if world.reduce_motion:
		rig.snap_to_target()
	var frame: Node3D = world.board.get_node("Frame")
	var seal: Node3D = frame.get_node("Seal")
	var speed := world.animation_speed
	await world.get_tree().create_timer(0.84 / speed).timeout
	var motion := world.create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	for side: int in [-1, 1]:
		var piece: Node3D = seal.get_child(0 if side < 0 else 1)
		motion.tween_property(piece, "position", Vector3(side * 0.8, 0.23, 0.23), 0.31 / speed)
		motion.tween_property(piece, "rotation:z", side * 1.1, 0.31 / speed)
	var truth := world.game.state.envelope
	var ids: Array[StringName] = [truth.suspect, truth.weapon, truth.room]
	for i: int in range(3):
		var back: Node3D = frame.get_node("CardBack%d" % i)
		var art := Sprite3D.new()
		art.texture = AssetRegistry.cards[ids[i]].texture
		art.pixel_size = 1.17 / art.texture.get_height()
		art.rotation.x = PI / 2
		art.position.y = -0.028
		back.add_child(art)
		var delay := (0.27 + i * 0.13) / speed
		motion.tween_property(back, "position", Vector3(-1.48 + (i - 1) * 1.66, 1.91, 15.36), 0.92 / speed).set_delay(delay)
		motion.tween_property(back, "rotation", Vector3(-PI * 0.678, 0, 0), 1.02 / speed).set_delay(delay)
		motion.tween_property(back, "scale", Vector3.ONE * 1.79, 1.02 / speed).set_delay(delay)
	AudioManager.play("stamp")
	await motion.finished
