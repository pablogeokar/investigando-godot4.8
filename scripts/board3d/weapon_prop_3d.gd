class_name WeaponProp3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const STEEL := Color("#94acba")
const OAK := Color("#9f5530")

@export var weapon_id: StringName


func _ready() -> void:
	var kit := K.new()
	match weapon_id:
		&"cachimbo":
			kit.disc(Vector3(-0.17, 0.125, 0), 0.21, 0.25, OAK, K.Shape.CROWN)
			kit.disc(Vector3(-0.17, 0.25, 0), 0.16, 0.012, K.INK)
			kit.beam(Vector3(-0.17, 0.05, 0), Vector3(0.075, 0.1, 0), 0.076, OAK)
			kit.beam(Vector3(0.065, 0.1, 0), Vector3(0.31, 0.23, 0), 0.056, K.INK)
			kit.disc(Vector3(0.07, 0.1, 0), 0.1, 0.1, K.GOLD, K.Shape.BALL)
		&"castical":
			Atmosphere.halo(self, Vector3.UP * 0.61, Vector2.ONE * 0.46, Color(Atmosphere.AMBER, 0.67), 0.18)
			kit.disc(Vector3.UP * 0.035, 0.33, 0.07, K.BRASS, K.Shape.TAPER)
			kit.disc(Vector3.UP * 0.19, 0.078, 0.3, K.GOLD)
			for y: float in [0.1, 0.29, 0.35]:
				kit.disc(Vector3.UP * y, 0.19, 0.08, K.GOLD, K.Shape.CROWN)
			kit.disc(Vector3.UP * 0.47, 0.092, 0.19, K.CREAM)
			kit.disc(Vector3.UP * 0.61, 0.057, 0.11, K.GLOW, K.Shape.CONE)
		&"chave_inglesa":
			kit.box(Vector3(0, 0.055, 0), Vector3(0.57, 0.087, 0.079), STEEL)
			kit.box(Vector3(0.13, 0.09, 0), Vector3(0.08, 0.18, 0.12), STEEL)
			kit.box(Vector3(0.21, 0.205, 0), Vector3(0.25, 0.061, 0.12), STEEL)
			kit.box(Vector3(0.13, 0.121, 0), Vector3(0.06, 0.076, 0.13), K.INK)
		&"corda":
			for i: int in range(96):
				var a := i * PI / 12
				kit.beam(_coil(a), _coil(a + PI / 12), 0.058, Color("#d39d65"))
		&"faca", &"punhal":
			var dagger := weapon_id == &"punhal"
			kit.box(Vector3(-0.198, 0.077, 0), Vector3(0.21, 0.062, 0.056), OAK)
			kit.box(Vector3(-0.09, 0.077, 0), Vector3(0.032, 0.154, 0.074), K.GOLD)
			kit.part(K.Shape.CONE if dagger else K.Shape.TAPER, Vector3(0.116, 0.08, 0),
					Vector3(0.116, 0.41, 0.033), STEEL, Vector3(0, 0, -PI / 2))
		&"revolver":
			kit.box(Vector3(-0.19, 0.13, 0), Vector3(0.112, 0.25, 0.08), OAK, Vector3(0, 0, -0.39))
			kit.box(Vector3(0.061, 0.27, 0), Vector3(0.5, 0.075, 0.075), K.INK)
			kit.part(K.Shape.DRUM, Vector3(-0.061, 0.23, 0), Vector3(0.159, 0.19, 0.159), STEEL, Vector3(0, 0, PI / 2))
		&"veneno":
			kit.disc(Vector3.UP * 0.14, 0.22, 0.28, Color("#6f2a18"))
			kit.disc(Vector3.UP * 0.14, 0.224, 0.146, K.CREAM)
			kit.disc(Vector3.UP * 0.31, 0.113, 0.12, OAK)
			kit.disc(Vector3.UP * 0.39, 0.09, 0.06, K.BRASS)
			K.label(self, "☠", Vector3(0, 0.14, 0.114), 0.097, K.INK, 0)
	kit.build(self)


func _coil(a: float) -> Vector3:
	return Vector3(0.2 * cos(a), 0.033 + a * 0.009, 0.16 * sin(a))
