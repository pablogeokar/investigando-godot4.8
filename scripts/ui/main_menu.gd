class_name InvestigationMenu
extends Control

signal new_match
signal resume_match
signal preferences
signal preview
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
	U.anchor(central, PRESET_CENTER, Vector2(0, -19))
	var logo := AtlasTexture.new()
	logo.atlas = preload("res://assets/images/logo.png")
	logo.region = Rect2(0, 0, 1344, 599)
	U.picture(central, logo, Vector2(658, 293))
	var plaque := U.panel(central, 9, Color("#101a29fa"))
	plaque.size_flags_horizontal = SIZE_SHRINK_CENTER
	U.label(plaque, "   ◆    EDIÇÃO    •    8 SUSPEITOS    ◆   ", 16, U.GOLD, true)
	var menu := U.panel(central, 18)
	menu.size_flags_horizontal = SIZE_SHRINK_CENTER
	var buttons := U.box(menu, false, 9)
	buttons.custom_minimum_size.x = 355
	U.button(buttons, "Nova partida", new_match.emit, U.GOLD)
	U.button(buttons, "Continuar", resume_match.emit).disabled = not can_continue
	U.button(buttons, "Como jogar", _help.bind(0))
	U.button(buttons, "Explorar mansão", preview.emit)
	U.button(buttons, "Configurações", preferences.emit)
	U.button(buttons, "Sair", AudioManager.quit)
	add_child(dialog)
	U.fill(dialog)
	dialog.mouse_filter = MOUSE_FILTER_IGNORE


func _help(index: int) -> void:
	U.clear(dialog)
	var body := U.modal(dialog, "Como jogar", 780)
	var tabs := U.box(body, true)
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	var names := ["O caso", "Movimento", "Palpites", "Acusação"]
	var info := [
		"Descubra quem cometeu o crime, com qual arma e em qual local. Uma carta de cada grupo fica no envelope. As demais são distribuídas entre os jogadores. Elimine da investigação as cartas que você já conhece.",
		"Jogue os dados e escolha uma casa destacada ou uma sala acessível. O caminho é ortogonal. Peões bloqueiam corredores. Entrar em uma sala encerra os passos. Uma passagem secreta substitui a rolagem.",
		"Na sala, escolha um suspeito e uma arma. Em sentido horário, o primeiro adversário com uma carta compatível mostra apenas uma em segredo. Anote as pistas no bloco. Quem foi convocado pode ficar e palpitar se a regra estiver ativa.",
		"Faça uma acusação quando tiver certeza das três cartas. Se errar, você perde seus turnos, mas continua contestando. A primeira acusação correta vence. Se todos errarem, o crime fica sem solução."
	]
	for i: int in range(4):
		U.button(tabs, names[i], _help.bind(i), U.GOLD if i == index else U.BLUE)
	var cards := U.box(body, true)
	cards.alignment = BoxContainer.ALIGNMENT_CENTER
	var illustrations := [[&"srta_rosa", &"corda", &"biblioteca"], [&"adega", &"area_da_piscina"],
			[&"dra_verde", &"chave_inglesa", &"escritorio"], [&"coronel_brandao", &"castical", &"hall_central"]]
	for id: StringName in illustrations[index]:
		U.card(cards, id, 139)
	var text := U.label(body, info[index], 20)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	U.label(body, "Tab   Vista      •      B   Bloco      •      Espaço   Jogar dados      •      Esc   Pausa", 16, U.GOLD)
	U.button(body, "Voltar ao menu", U.clear.bind(dialog))
