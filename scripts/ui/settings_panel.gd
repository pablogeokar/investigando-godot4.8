class_name InvestigationSettings
extends RefCounted

const U = preload("res://scripts/ui/case_ui.gd")
const FILE := "user://preferences.cfg"
var config := ConfigFile.new()


func _init() -> void:
	config.load(FILE)
	for bus: String in AudioManager.CHANNELS:
		AudioManager.volume(bus, get_value(bus, 0.72))


func get_value(key: String, fallback: Variant) -> Variant:
	return config.get_value("settings", key, fallback)


func apply(world: BoardWorld) -> void:
	world.reduce_motion = get_value("reduce", false)
	world.animation_speed = 3.0 if world.reduce_motion else 1.0
	world.rig.response = 1000.0 if world.reduce_motion else get_value("camera", 6.0)
	world.get_viewport().msaa_3d = Viewport.MSAA_4X if get_value("quality", true) else Viewport.MSAA_DISABLED
	world.get_node("Moon").shadow_enabled = get_value("quality", true)


func show_panel(parent: Node, done: Callable) -> void:
	var body := U.modal(parent, "Configurações", 570)
	for bus: String in AudioManager.CHANNELS:
		var names := {"Master": "Volume geral", "SFX": "Efeitos", "Ambience": "Ambiente", "Music": "Música"}
		_slider(body, names[bus], bus, 0.0, 1.0, 0.72)
	_slider(body, "Velocidade da câmera", "camera", 3.0, 12.0, 6.0)
	_slider(body, "Velocidade da IA", "ai", 0.5, 3.0, 1.0)
	var quality := U.toggle(body, "Sombras e suavização de bordas", get_value("quality", true))
	var reduce := U.toggle(body, "Reduzir movimentos de câmera", get_value("reduce", false))
	var debug := U.toggle(body, "Modo debug (servidor na rede local)", get_value("debug", false))
	U.label(body, "IP do servidor local (modo debug)", 15, U.BRASS_LIGHT, true).horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var host := U.text_field(str(get_value("debug_host", NetClient.LOCAL_HOST)), 64, NetClient.LOCAL_HOST)
	host.custom_minimum_size.y = 44
	host.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(host)
	for option: CheckButton in [quality, reduce, debug]:
		option.add_theme_font_size_override("font_size", 14)
		option.custom_minimum_size.y = 44
	U.button(U.footer(body), "Aplicar", func() -> void:
		config.set_value("settings", "quality", quality.button_pressed)
		config.set_value("settings", "reduce", reduce.button_pressed)
		config.set_value("settings", "debug", debug.button_pressed)
		config.set_value("settings", "debug_host", NetClient.normalize_local_host(host.text))
		config.save(FILE)
		NetClient.apply_default_url()
		done.call(), U.GOLD)


func _slider(parent: Node, title: String, key: String, low: float, high: float, initial: float) -> void:
	var compact := U.is_compact(parent)
	var narrow := U.safe_rect(parent).size.x < 510
	var row := BoxContainer.new()
	row.vertical = narrow
	row.add_theme_constant_override("separation", 6)
	parent.add_child(row)
	var name := U.paragraph(row, title, 15 if compact else 17, U.CREAM)
	name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	var slider := HSlider.new()
	slider.custom_minimum_size = Vector2(0 if narrow else (155 if compact else 235), 40 if compact else 0)
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL if narrow else Control.SIZE_FILL
	slider.min_value = low
	slider.max_value = high
	slider.step = 0.05
	slider.value = get_value(key, initial)
	slider.value_changed.connect(func(value: float) -> void:
		config.set_value("settings", key, value)
		if key in AudioManager.CHANNELS:
			AudioManager.volume(key, value))
	row.add_child(slider)
	parent.resized.connect(func() -> void:
		row.vertical = parent.size.x < 446
		slider.custom_minimum_size.x = 0.0 if row.vertical else parent.size.x * 0.44
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL if row.vertical else Control.SIZE_FILL)
