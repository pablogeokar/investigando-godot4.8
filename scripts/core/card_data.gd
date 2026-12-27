class_name CardData
extends Resource

enum Category { SUSPECT, WEAPON, ROOM }

@export var id: StringName
@export var display_name: String
@export var category: Category
@export var texture: Texture2D
@export var accent_color: Color = Color.WHITE
@export var classic_six: bool = true
