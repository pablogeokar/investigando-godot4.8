extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
@export var suspect_id: StringName


func _ready() -> void:
	var kit := K.new()
	var color: Color = AssetRegistry.cards[suspect_id].accent_color
	var skin := Color("#dc985f")
	var hair := K.WOOD
	if suspect_id in [&"dona_branca", &"professor_lima", &"coronel_brandao"]:
		hair = Color("#dad2bc")
	for side: int in [-1, 1]:
		kit.disc(Vector3(0.12 * side, 0.29, 0), 0.21, 0.58, K.INK)
		kit.part(K.Shape.BALL, Vector3(0.31 * side, 0.91, 0), Vector3(0.19, 0.65, 0.23), color)
		kit.disc(Vector3(0.31 * side, 0.61, 0), 0.17, 0.19, skin, K.Shape.BALL)
		kit.disc(Vector3(0.09 * side, 1.47, -0.219), 0.052, 0.064, K.INK, K.Shape.BALL)
	kit.disc(Vector3(0, 0.84, 0), 0.59, 0.78, color, K.Shape.CROWN)
	kit.disc(Vector3(0, 1.47, 0), 0.47, 0.52, skin, K.Shape.BALL)
	kit.disc(Vector3(0, 1.62, 0.025), 0.495, 0.295, hair, K.Shape.BALL)
	kit.disc(Vector3(0, 1.22, 0), 0.43, 0.081, K.CREAM)
	match suspect_id:
		&"dona_branca", &"srta_rosa", &"madame_violeta":
			kit.disc(Vector3(0, 0.48, 0), 0.76, 0.79, color, K.Shape.TAPER)
			kit.disc(Vector3(0, 1.64, 0.21), 0.33, 0.32, hair, K.Shape.BALL)
			if suspect_id == &"madame_violeta":
				kit.part(K.Shape.BALL, Vector3(0.23, 1.8, 0), Vector3(0.13, 0.56, 0.17), color, Vector3(0, 0, -0.44))
			elif suspect_id == &"srta_rosa":
				for i: int in range(7):
					kit.disc(Vector3((i - 3) * 0.06, 1.12 + abs(i - 3) * 0.022, -0.26), 0.068, 0.068, Color.WHITE, K.Shape.BALL)
		&"coronel_brandao", &"delegado_moura":
			kit.disc(Vector3(0, 1.62, -0.04), 0.73, 0.051, color)
			kit.disc(Vector3(0, 1.73, 0), 0.5, 0.24, color, K.Shape.TAPER)
			kit.disc(Vector3(0, 1.67, 0), 0.51, 0.06, K.INK)
			if suspect_id == &"coronel_brandao":
				kit.box(Vector3(0.13, 1.09, -0.26), Vector3(0.21, 0.12, 0.05), K.GOLD)
		&"professor_lima", &"dra_verde":
			kit.box(Vector3(0.18, 0.85, -0.29), Vector3(0.39, 0.48, 0.09), K.WINE if suspect_id == &"professor_lima" else K.CREAM)
			for side: int in [-1, 1]:
				kit.box(Vector3(0.09 * side, 1.51, -0.25), Vector3(0.18, 0.034, 0.04), K.GOLD)
		&"sr_marinho":
			kit.box(Vector3(0, 1, -0.26), Vector3(0.1, 0.41, 0.051), Color.SILVER)
	kit.build(self)
