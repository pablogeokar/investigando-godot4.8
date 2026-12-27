class_name PlayerSetup
extends Resource

enum Difficulty { NOVICE, DETECTIVE, MASTER }

@export var name: String
@export var suspect_id: StringName
@export var is_ai: bool = false
@export var ai_difficulty: Difficulty = Difficulty.DETECTIVE
