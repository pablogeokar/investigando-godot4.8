class_name InvestigationMenu
extends Control

signal new_match
signal resume_match
signal preferences
signal preview
signal online
const U = preload("res://scripts/ui/case_ui.gd")
var can_continue := false
var dialog := Control.new()


func _ready() -> void:
	theme = U.THEME
	var veil := U.shade(self)
	var material := ShaderMaterial.new()
	material.shader = preload("res://assets/shaders/menu_vignette.gdshader")
	veil.material = material
	var central := U.box(self, false, 14)
	U.anchor(central, PRESET_CENTER, Vector2(0, -18))
	var logo := AtlasTexture.new()
	logo.atlas = preload("res://assets/images/logo.png")
	logo.region = Rect2(0, 0, 1344, 599)
	U.picture(central, logo, Vector2(648, 289))
	var plaque := U.brass_plaque(central, "◆   EDIÇÃO  •  8 SUSPEITOS   ◆", 15, 26, 7)
	plaque.size_flags_horizontal = SIZE_SHRINK_CENTER
	var menu := U.ornate_panel(central, 20, Color("#26180ff6"), 26.0, U.BRASS)
	menu.size_flags_horizontal = SIZE_SHRINK_CENTER
	var buttons := U.box(menu, false, 9)
	buttons.custom_minimum_size.x = 365
	U.button(buttons, "Nova partida", new_match.emit, U.GOLD, U.sprite("icon_magnifier"), 22)
	U.button(buttons, "Multiplayer", online.emit, U.TEAL, U.sprite("icon_handcuffs"), 22)
	U.button(buttons, "Continuar", resume_match.emit, U.WALNUT, U.sprite("icon_dossier"), 22).disabled = not can_continue
	U.button(buttons, "Como jogar", _help.bind(0), U.WALNUT, U.sprite("icon_notepad"), 22)
	U.button(buttons, "Explorar mansão", preview.emit, U.WALNUT, CaseIcons.texture(CaseIcons.Kind.EYE, 30, U.BRASS_LIGHT), 22)
	U.button(buttons, "Configurações", preferences.emit, U.WALNUT, U.sprite("icon_key"), 20)
	U.button(buttons, "Sair", AudioManager.quit, U.RED)
	add_child(dialog)
	U.fill(dialog)
	dialog.mouse_filter = MOUSE_FILTER_IGNORE


func _help(index: int) -> void:
	U.clear(dialog)
	var body := U.modal(dialog, "Como jogar", 800)
	var tabs := U.box(body, true, 8)
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	var names := ["O caso", "Movimento", "Palpites", "Acusação"]
	var info := [
		"Descubra quem cometeu o crime, com qual arma e em qual local. Uma carta de cada grupo fica no envelope. As demais são distribuídas entre os jogadores. Elimine da investigação as cartas que você já conhece.",
		"Jogue os dados e escolha uma casa destacada ou uma sala acessível. O caminho é ortogonal. Peões bloqueiam corredores. Entrar em uma sala encerra os passos. Uma passagem secreta substitui a rolagem.",
		"Na sala, escolha um suspeito e uma arma. Em sentido horário, o primeiro adversário com uma carta compatível mostra apenas uma em segredo. Anote as pistas no bloco. Quem foi convocado pode ficar e palpitar se a regra estiver ativa.",
		"Faça uma acusação quando tiver certeza das três cartas. Se errar, você perde seus turnos, mas continua contestando. A primeira acusação correta vence. Se todos errarem, o crime fica sem solução."
	]
	for i: int in range(4):
		U.button(tabs, names[i], _help.bind(i), U.GOLD if i == index else U.WALNUT)
	var cards := U.box(body, true, 16)
	cards.alignment = BoxContainer.ALIGNMENT_CENTER
	var illustrations := [[&"srta_rosa", &"corda", &"biblioteca"], [&"adega", &"area_da_piscina"],
			[&"dra_verde", &"chave_inglesa", &"escritorio"], [&"coronel_brandao", &"castical", &"hall_central"]]
	for id: StringName in illustrations[index]:
		var card_well := U.panel(cards, 6, U.PARCHMENT)
		U.card(card_well, id, 134)
	var text := U.label(body, info[index], 18, U.CREAM)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	U.label(body, "Tab   Vista      •      B   Bloco      •      Espaço   Jogar dados      •      Esc   Pausa", 15, U.BRASS_LIGHT, true)
	U.button(body, "Voltar ao menu", U.clear.bind(dialog), U.WALNUT)
