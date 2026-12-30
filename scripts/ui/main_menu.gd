class_name InvestigationMenu
extends Control

signal new_match
signal resume_match
signal preferences
signal preview
signal online
const U = preload("res://scripts/ui/case_ui.gd")
var can_continue := false
var dialog: Control


func _ready() -> void:
	theme = U.THEME
	U.fill(self)
	_build()
	get_viewport().size_changed.connect(_on_resized)


func _on_resized() -> void:
	if dialog.get_child_count() > 0:
		return
	U.clear(self)
	_build()


func _build() -> void:
	var vp := U.viewport_size(self)
	var compact := U.is_compact(self)
	var margins := U.safe_margins(self)
	var veil := U.shade(self)
	var material := ShaderMaterial.new()
	material.shader = preload("res://assets/shaders/menu_vignette.gdshader")
	veil.material = material
	var logo := AtlasTexture.new()
	logo.atlas = preload("res://assets/images/logo.png")
	logo.region = Rect2(0, 0, 1344, 599)

	var content_parent: Node = self
	var central: BoxContainer
	if compact:
		var scroll := ScrollContainer.new()
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		add_child(scroll)
		scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		scroll.offset_left = margins.x
		scroll.offset_right = -margins.z
		scroll.offset_top = margins.y
		scroll.offset_bottom = -margins.w
		var center_wrap := CenterContainer.new()
		center_wrap.size_flags_horizontal = SIZE_EXPAND_FILL
		center_wrap.size_flags_vertical = SIZE_EXPAND_FILL
		scroll.add_child(center_wrap)
		central = U.box(center_wrap, false, 10)
		central.alignment = BoxContainer.ALIGNMENT_CENTER
	else:
		central = U.box(content_parent, false, 14)
		U.anchor(central, PRESET_CENTER, Vector2(0, -18))

	var max_logo_w := minf(648.0, vp.x - margins.x - margins.z - 32.0)
	if compact and vp.y < 520.0:
		max_logo_w = minf(max_logo_w, 300.0)
	var logo_pic := U.picture(central, logo, Vector2(max_logo_w, max_logo_w * (289.0 / 648.0)))
	logo_pic.size_flags_horizontal = SIZE_SHRINK_CENTER
	var plaque := U.brass_plaque(central, "◆   EDIÇÃO  •  8 SUSPEITOS   ◆", 12 if compact else 15, 16 if compact else 26, 5 if compact else 7)
	plaque.size_flags_horizontal = SIZE_SHRINK_CENTER
	var menu := U.ornate_panel(central, 14 if compact else 20, Color("#26180ff6"), 18.0 if compact else 26.0, U.BRASS)
	menu.size_flags_horizontal = SIZE_SHRINK_CENTER
	var buttons_w := minf(365.0, vp.x - margins.x - margins.z - 52.0)
	var buttons := U.box(menu, false, 7 if compact else 9)
	buttons.custom_minimum_size.x = buttons_w
	if compact and vp.y < 520.0:
		# Em paisagem de celular organiza os botões em grade de 2 colunas para caber sem rolar.
		var grid := GridContainer.new()
		grid.columns = 2
		grid.add_theme_constant_override("h_separation", 8)
		grid.add_theme_constant_override("v_separation", 8)
		buttons.custom_minimum_size.x = minf(600.0, vp.x - margins.x - margins.z - 52.0)
		buttons.add_child(grid)
		U.button(grid, "Nova partida", new_match.emit, U.GOLD, U.sprite("icon_magnifier"), 20).size_flags_horizontal = SIZE_EXPAND_FILL
		U.button(grid, "Multiplayer", online.emit, U.TEAL, U.sprite("icon_handcuffs"), 20).size_flags_horizontal = SIZE_EXPAND_FILL
		var cont := U.button(grid, "Continuar", resume_match.emit, U.WALNUT, U.sprite("icon_dossier"), 20)
		cont.disabled = not can_continue
		cont.size_flags_horizontal = SIZE_EXPAND_FILL
		U.button(grid, "Como jogar", _help.bind(0), U.WALNUT, U.sprite("icon_notepad"), 20).size_flags_horizontal = SIZE_EXPAND_FILL
		U.button(grid, "Explorar mansão", preview.emit, U.WALNUT, CaseIcons.texture(CaseIcons.Kind.EYE, 30, U.BRASS_LIGHT), 20).size_flags_horizontal = SIZE_EXPAND_FILL
		U.button(grid, "Configurações", preferences.emit, U.WALNUT, U.sprite("icon_key"), 18).size_flags_horizontal = SIZE_EXPAND_FILL
		if not OS.has_feature("web"):
			U.button(buttons, "Sair", AudioManager.quit, U.RED)
	else:
		U.button(buttons, "Nova partida", new_match.emit, U.GOLD, U.sprite("icon_magnifier"), 22)
		U.button(buttons, "Multiplayer", online.emit, U.TEAL, U.sprite("icon_handcuffs"), 22)
		U.button(buttons, "Continuar", resume_match.emit, U.WALNUT, U.sprite("icon_dossier"), 22).disabled = not can_continue
		U.button(buttons, "Como jogar", _help.bind(0), U.WALNUT, U.sprite("icon_notepad"), 22)
		U.button(buttons, "Explorar mansão", preview.emit, U.WALNUT, CaseIcons.texture(CaseIcons.Kind.EYE, 30, U.BRASS_LIGHT), 22)
		U.button(buttons, "Configurações", preferences.emit, U.WALNUT, U.sprite("icon_key"), 20)
		U.button(buttons, "Sair", AudioManager.quit, U.RED)
	dialog = Control.new()
	add_child(dialog)
	U.fill(dialog)
	dialog.mouse_filter = MOUSE_FILTER_IGNORE


func _help(index: int) -> void:
	U.clear(dialog)
	var compact := U.is_compact(dialog)
	var body := U.modal(dialog, "Como jogar", 800)
	var tabs: Container = U.flow(body, 6, 6) if compact else U.box(body, true, 8)
	if tabs is BoxContainer:
		(tabs as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	var names := ["O caso", "Movimento", "Palpites", "Acusação"]
	var info := [
		"Descubra quem cometeu o crime, com qual arma e em qual local. Uma carta de cada grupo fica no envelope. As demais são distribuídas entre os jogadores. Elimine da investigação as cartas que você já conhece.",
		"Jogue os dados e escolha uma casa destacada ou uma sala acessível. O caminho é ortogonal. Peões bloqueiam corredores. Entrar em uma sala encerra os passos. Uma passagem secreta substitui a rolagem.",
		"Na sala, escolha um suspeito e uma arma. Em sentido horário, o primeiro adversário com uma carta compatível mostra apenas uma em segredo. Anote as pistas no bloco. Quem foi convocado pode ficar e palpitar se a regra estiver ativa.",
		"Faça uma acusação quando tiver certeza das três cartas. Se errar, você perde seus turnos, mas continua contestando. A primeira acusação correta vence. Se todos errarem, o crime fica sem solução."
	]
	for i: int in range(4):
		U.button(tabs, names[i], _help.bind(i), U.GOLD if i == index else U.WALNUT)
	var cards: Container = U.flow(body, 10, 10) if compact else U.box(body, true, 16)
	if cards is BoxContainer:
		(cards as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	var illustrations := [[&"srta_rosa", &"corda", &"biblioteca"], [&"adega", &"area_da_piscina"],
			[&"dra_verde", &"chave_inglesa", &"escritorio"], [&"coronel_brandao", &"castical", &"hall_central"]]
	var cw := 92.0 if compact else 134.0
	for id: StringName in illustrations[index]:
		var card_well := U.panel(cards, 4 if compact else 6, U.PARCHMENT)
		U.card(card_well, id, cw)
	var text := U.label(body, info[index], 15 if compact else 18, U.CREAM)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var tip_text := "1 dedo  ·  Mover câmera    •    2 dedos  ·  Zoom / Girar    •    Toque na casa para ver rota" if (compact or U.is_touch_device()) else \
			"Tab   Vista      •      B   Bloco      •      Espaço   Jogar dados      •      Esc   Pausa"
	var tips := U.label(body, tip_text, 13 if compact else 15, U.BRASS_LIGHT, true)
	tips.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	U.button(body, "Voltar ao menu", U.clear.bind(dialog), U.WALNUT)
