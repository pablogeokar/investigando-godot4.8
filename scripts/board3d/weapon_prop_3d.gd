class_name WeaponProp3D
extends Node3D

const K = preload("res://scripts/board3d/model_kit.gd")
const MODELS := {
	&"cachimbo": preload("res://assets/models/weapons/cachimbo.glb"),
	&"castical": preload("res://assets/models/weapons/castical.glb"),
	&"chave_inglesa": preload("res://assets/models/weapons/chave_inglesa.glb"),
	&"corda": preload("res://assets/models/weapons/corda.glb"),
	&"faca": preload("res://assets/models/weapons/faca.glb"),
	&"punhal": preload("res://assets/models/weapons/punhal.glb"),
	&"revolver": preload("res://assets/models/weapons/revolver.glb"),
	&"veneno": preload("res://assets/models/weapons/veneno.glb"),
}

@export var weapon_id: StringName


func _ready() -> void:
	K.decor(self, MODELS[weapon_id], Vector3.ZERO)
	match weapon_id:
		&"castical":
			Atmosphere.halo(self, Vector3.UP * 0.62, Vector2.ONE * 0.34,
					Color(Atmosphere.AMBER, 0.67), 0.18)
		&"veneno":
			var label := K.label(self, "VENENO", Vector3(0, 0.109, 0.11), 0.027, K.INK, 0)
			label.outline_size = 0
