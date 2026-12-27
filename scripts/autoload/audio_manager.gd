extends Node

const CHANNELS := ["Master", "Music", "Ambience", "SFX"]
var _player := AudioStreamPlayer.new()
var _sounds: Dictionary = {}


func _ready() -> void:
	for channel: String in CHANNELS:
		if AudioServer.get_bus_index(channel) == -1:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, channel)
	add_child(_player)
	_player.bus = "SFX"
	_player.max_polyphony = 6
	for sound: String in ["click", "paper", "dice", "stamp", "pencil"]:
		_sounds[sound] = _sample(sound)
	get_tree().node_added.connect(_bind)


func _bind(node: Node) -> void:
	if node is BaseButton:
		node.button_down.connect(play.bind("click"))


func volume(channel: String, linear: float) -> void:
	var index := AudioServer.get_bus_index(channel)
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(linear, 0.0001)))
	AudioServer.set_bus_mute(index, linear <= 0.0)


func play(sound: String, strength: float = 0.65) -> void:
	if DisplayServer.get_name() == "headless" or not _sounds.has(sound):
		return
	_player.stream = _sounds[sound]
	_player.volume_db = linear_to_db(clampf(strength, 0.01, 1.0)) - 12
	_player.play()


func _sample(kind: String) -> AudioStreamWAV:
	var clip := AudioStreamWAV.new()
	clip.mix_rate = 22050
	clip.format = AudioStreamWAV.FORMAT_16_BITS
	var data := PackedByteArray()
	var length := 4200 if kind in ["paper", "stamp"] else 2100
	data.resize(2 * length)
	var noise := RandomNumberGenerator.new()
	noise.seed = 18
	var low := 0.0
	for i: int in range(length):
		var t := float(i) / length
		var raw := noise.randf_range(-1, 1)
		low = lerpf(low, raw, 0.26)
		var sample := low * exp(-t * 19.0)
		match kind:
			"stamp": sample = 2.4 * low * exp(-t * 8.0) + 0.35 * sin(t * 120) * exp(-t * 10.0)
			"paper": sample = low * sin(PI * t) * (0.51 + 0.32 * sin(16 * t))
			"pencil": sample = (raw - low) * 0.23 * sin(PI * t)
			"dice": sample = (raw + 0.54 * sin(880 * t)) * exp(-t * 28)
		data.encode_s16(i * 2, int(clampf(sample, -1, 1) * 29000))
	clip.data = data
	return clip
