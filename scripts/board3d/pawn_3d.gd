class_name Pawn3D
extends Node3D

const MODEL_SCALE := 0.58
const K = preload("res://scripts/board3d/model_kit.gd")
var id: StringName
var model: Node3D
var ring := Node3D.new()
var player: AnimationPlayer
var _step_height := 0.0


func setup(card: CardData) -> void:
	id = card.id
	name = id
	var kit := K.new()
	kit.disc(Vector3.UP * 0.046, 0.71, 0.086, K.GOLD)
	kit.disc(Vector3.UP * 0.11, 0.64, 0.064, card.accent_color)
	kit.build(self)
	add_child(ring)
	kit.disc(Vector3.UP * 0.024, 0.85, 0.035, Color("#ffdc6f"))
	kit.build(ring, null, false)
	ring.visible = false
	var scene: PackedScene = load("res://scenes/characters/%s.tscn" % id)
	model = scene.instantiate()
	model.scale = Vector3.ONE * MODEL_SCALE
	model.position.y = 0.14
	add_child(model)
	player = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	animate(&"Idle")


func animate(clip: StringName, duration := 0.0) -> void:
	if player and player.has_animation(clip):
		var rate := player.get_animation(clip).length / duration if duration > 0.0 else 1.0
		player.play(clip, minf(0.1, 0.1 / rate), rate)


func _process(_delta: float) -> void:
	if ring.visible:
		var pulse := sin(Time.get_ticks_msec() * 0.004)
		ring.scale = Vector3.ONE * (1.0 + pulse * 0.09)
		model.position.y = 0.17 + pulse * 0.03 + _step_height
	else:
		model.position.y = 0.14 + _step_height


func face(point: Vector3) -> void:
	var delta := point - position
	if delta.length_squared() > 0.001:
		rotation.y = atan2(-delta.x, -delta.z)


func walk(point: Vector3, duration: float) -> Tween:
	face(point)
	# Each tile is half a stride. Keep the cycle continuous between tiles.
	animate(&"Walk", 2.0 * duration)
	var tween := create_tween()
	tween.tween_property(self, "position", point, duration)
	tween.parallel().tween_callback(AudioManager.step).set_delay(duration * 0.8)
	tween.parallel().tween_method(_lift_step, 0.0, 1.0, duration)
	return tween


func _lift_step(progress: float) -> void:
	_step_height = 0.025 * sin(PI * progress) if progress < 1.0 else 0.0
