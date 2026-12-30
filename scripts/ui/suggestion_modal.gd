class_name SuggestionModal
extends Control

signal submitted(ids: Array[StringName])
signal dismissed
const U = preload("res://scripts/ui/case_ui.gd")
var selected: Array[StringName] = []
var _groups: Array
var _notes: DeductionNotepad
var _slots: Array[BoxContainer] = []
var _accuse: bool
var _previous: String
var _warning: Label
var _compact := false
var _card_w := 152.0


func configure(state: MatchState, accusation: bool) -> void:
	U.fill(self)
	_accuse = accusation
	_notes = state.active().notepad
	_groups = _notes.groups
	_previous = state.active().last_suggestion_key if state.config.prevent_repeat_suggestion else ""
	var vp := U.viewport_size(self)
	var margins := U.safe_margins(self)
	_compact = U.is_compact(self)
	var avail_w := maxf(vp.x - margins.x - margins.z - (16.0 if _compact else 48.0), 260.0)
	var avail_h := maxf(vp.y - margins.y - margins.w - (16.0 if _compact else 48.0), 240.0)
	var frame_w := minf(890.0, avail_w)
	var stack_vertical := frame_w < 610.0
	var pad := 14 if _compact else 26
	# Altura das partes fixas: cabeçalho, aviso e botões. As cartas encolhem para caber no que sobra,
	# assim os botões ficam sempre visíveis sem rolar.
	var fixed_h := 150.0 if _compact else 190.0
	var slot_extra := 88.0 if _compact else 110.0
	var rows := 3.0 if stack_vertical else 1.0
	var room_h := avail_h - pad * 2.0 - fixed_h
	var fit_w := ((room_h - 10.0 * (rows - 1.0)) / rows - slot_extra) * 0.75
	if stack_vertical:
		_card_w = clampf(minf(frame_w - 170.0, fit_w), 64.0, 148.0)
	elif _compact:
		_card_w = clampf(minf((frame_w - 290.0) / 3.0, fit_w), 64.0, 126.0)
	else:
		_card_w = clampf(fit_w, 96.0, 152.0)
	var layer := U.shade(self, Color("#06090fd0"))
	var frame := U.ornate_panel(layer, pad, Color("#2b1c12fa"), 20.0 if _compact else 34.0, U.BRASS)
	frame.custom_minimum_size.x = frame_w
	if not _compact:
		frame.draw.connect(func() -> void:
			var m_rect := Rect2(Vector2(6, 6), Vector2(frame.size.x - 12, 54))
			frame.draw_rect(m_rect, Color(0.10, 0.12, 0.14, 0.88))
			frame.draw_line(Vector2(6, 60), Vector2(frame.size.x - 6, 60), U.BRASS_DARK, 2.0)
			frame.draw_line(Vector2(6, 62), Vector2(frame.size.x - 6, 62), Color(U.BRASS_LIGHT.r, U.BRASS_LIGHT.g, U.BRASS_LIGHT.b, 0.45), 1.0))
	var body := U.box(frame, false, 8 if _compact else 14)
	# Top bar with protruding brass title plaque and corner close button.
	var header := U.box(body, true, 8 if _compact else 12)
	header.alignment = BoxContainer.ALIGNMENT_CENTER
	var spacer_l := Control.new()
	spacer_l.custom_minimum_size.x = 32 if _compact else 40
	header.add_child(spacer_l)
	var title_stack := U.box(header, false, 2)
	title_stack.size_flags_horizontal = SIZE_EXPAND_FILL
	title_stack.alignment = BoxContainer.ALIGNMENT_CENTER
	var plaque := U.brass_plaque(title_stack, "FAZER ACUSAÇÃO" if accusation else "FAÇA SEU PALPITE",
			17 if _compact else 26, 18 if _compact else 36, 5 if _compact else 9)
	plaque.size_flags_horizontal = SIZE_SHRINK_CENTER
	if not _compact:
		var emblem_row := U.box(title_stack, true, 8)
		emblem_row.alignment = BoxContainer.ALIGNMENT_CENTER
		U.picture(emblem_row, CaseIcons.texture(CaseIcons.Kind.SCALES if accusation else CaseIcons.Kind.MAGNIFIER, 36, U.BRASS_LIGHT), Vector2(22, 22))
		if accusation:
			U.picture(emblem_row, U.sprite("icon_wax_seal"), Vector2(24, 24))
	var close_btn := U.button(header, "×", dismissed.emit, U.WALNUT)
	close_btn.custom_minimum_size = Vector2(40, 40) if _compact else Vector2(40, 38)
	close_btn.add_theme_font_size_override("font_size", 22)
	# Só as cartas rolam (rede de segurança em telas muito baixas); cabeçalho e botões ficam fixos.
	var row_parent: Node = body
	var scroll: ScrollContainer = null
	if _compact:
		scroll = ScrollContainer.new()
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		scroll.size_flags_vertical = SIZE_EXPAND_FILL
		body.add_child(scroll)
		var center := CenterContainer.new()
		center.size_flags_horizontal = SIZE_EXPAND_FILL
		scroll.add_child(center)
		row_parent = center
	# Three aged-parchment card selector frames (stacked vertically on narrow portrait phones).
	var row := U.box(row_parent, not stack_vertical, 10 if _compact else 22)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	for i: int in range(3):
		selected.append(state.room() if i == 2 and not accusation else _groups[i][0])
		var slot := U.box(row, false, 4 if _compact else 6)
		slot.size_flags_horizontal = SIZE_SHRINK_CENTER
		_slots.append(slot)
		_draw_slot(i)
	_warning = U.label(body,
			"Se errar, você será eliminado da investigação!" if accusation else "O local corresponde à sala atual.",
			14 if _compact else 16, U.BRASS_LIGHT, false)
	_warning.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var actions: Container = U.flow(body, 10, 8) if _compact else U.box(body, true, 16)
	if actions is BoxContainer:
		(actions as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(actions, "Revisar acusação" if accusation else "Confirmar palpite", _confirm, U.GOLD,
			CaseIcons.texture(CaseIcons.Kind.CHECK, 32, U.INK), 20)
	U.button(actions, "Cancelar", dismissed.emit, U.RED,
			CaseIcons.texture(CaseIcons.Kind.CROSS, 28, U.CREAM), 18)
	if scroll:
		var clamp_height := func() -> void:
			if not is_instance_valid(frame) or not is_instance_valid(scroll):
				return
			var cards_h := row.get_combined_minimum_size().y
			var others := body.get_combined_minimum_size().y - scroll.get_combined_minimum_size().y
			var final_h := minf(cards_h + others + pad * 2.0, avail_h)
			scroll.custom_minimum_size.y = maxf(final_h - others - pad * 2.0, 80.0)
			frame.offset_left = -frame_w * 0.5
			frame.offset_right = frame_w * 0.5
			frame.offset_top = -final_h * 0.5
			frame.offset_bottom = final_h * 0.5
		row.minimum_size_changed.connect(clamp_height)
		U.anchor(frame, Control.PRESET_CENTER)
		clamp_height.call_deferred()
	else:
		U.anchor(frame, Control.PRESET_CENTER)
func _round_arrow(parent: Node, icon_kind: CaseIcons.Kind, action: Callable) -> Button:
	var btn := Button.new()
	btn.focus_mode = Control.FOCUS_NONE
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var d := 42.0 if _compact else 36.0
	btn.custom_minimum_size = Vector2(d, d)
	btn.size_flags_vertical = SIZE_SHRINK_CENTER
	var n := U.style_box(Color("#1f1b18"), U.BRASS, 2, int(d * 0.5), Color(0, 0, 0, 0.45), 4, 0, 0)
	var h := U.style_box(Color("#3a2b1d"), U.BRASS_LIGHT, 2, int(d * 0.5), Color(0.95, 0.78, 0.35, 0.48), 8, 0, 0)
	var p := U.style_box(Color("#14100d"), U.BRASS_DARK, 2, int(d * 0.5), Color.TRANSPARENT, 0, 0, 0)
	btn.add_theme_stylebox_override("normal", n)
	btn.add_theme_stylebox_override("hover", h)
	btn.add_theme_stylebox_override("pressed", p)
	btn.icon = CaseIcons.texture(icon_kind, 28, U.BRASS_LIGHT)
	btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	btn.expand_icon = true
	btn.pressed.connect(action)
	parent.add_child(btn)
	return btn


func _draw_slot(i: int) -> void:
	var slot := _slots[i]
	U.clear(slot)
	var locked := i == 2 and not _accuse

	# Aged parchment card panel with brass corner brackets matching fazer_acusacao.png.
	var card_frame := U.ornate_panel(slot, 9 if _compact else 14, U.PARCHMENT, 14.0 if _compact else 18.0, U.BRASS_DARK)
	var inner := U.box(card_frame, false, 4 if _compact else 6)
	inner.alignment = BoxContainer.ALIGNMENT_CENTER
	U.label(inner, "LOCAL ATUAL" if locked else ["SUSPEITO", "ARMA", "LOCAL"][i], 14 if _compact else 17, U.INK, true)
	U.divider(inner, false, minf(128.0, _card_w * 0.85), 10.0 if _compact else 14.0)

	# Dark inner picture frame with card art flanked by circular ‹ › controls.
	var mid := U.box(inner, true, 6)
	mid.alignment = BoxContainer.ALIGNMENT_CENTER
	if not locked:
		_round_arrow(mid, CaseIcons.Kind.ARROW_LEFT, _shift.bind(i, -1))
	var art_well := U.panel(mid, 4 if _compact else 5, Color("#241911"))
	var well_style: StyleBoxFlat = art_well.get_theme_stylebox("panel").duplicate()
	well_style.border_color = U.BRASS
	well_style.set_border_width_all(2)
	well_style.set_corner_radius_all(4)
	art_well.add_theme_stylebox_override("panel", well_style)
	var image := U.card(art_well, selected[i], _card_w)
	if not locked:
		_round_arrow(mid, CaseIcons.Kind.ARROW_RIGHT, _shift.bind(i, 1))

	var marks: Array = _notes.marks[selected[i]]
	var hint := "✓ Identificada" if DeductionNotepad.Mark.YES in marks else "? Em aberto"
	var hint_col := Color("#166346") if DeductionNotepad.Mark.YES in marks else U.SEPIA
	if DeductionNotepad.Mark.YES not in marks and marks[_notes.viewer] == DeductionNotepad.Mark.NO:
		hint = "✗ Não tenho"
		hint_col = U.RED
	U.label(inner, hint, 12 if _compact else 14, hint_col, false)
	if not locked:
		U.label(inner, "%d / %d" % [_groups[i].find(selected[i]) + 1, _groups[i].size()], 12 if _compact else 13, U.SEPIA, true)
	image.modulate.a = 0.52
	image.create_tween().tween_property(image, "modulate:a", 1.0, 0.16)


func _shift(category: int, amount: int) -> void:
	var group: Array = _groups[category]
	selected[category] = group[posmod(group.find(selected[category]) + amount, group.size())]
	_draw_slot(category)


func _confirm() -> void:
	if not _accuse and "|".join(selected) == _previous:
		_warning.text = "Seu último palpite foi igual. Troque o suspeito ou a arma."
		return
	if not _accuse:
		submitted.emit(selected)
		return
	var confirm := U.modal(self, "Confirmar acusação?", 620, Color("#0a0d16ee"))
	var seal_row := U.box(confirm, true, 12)
	seal_row.alignment = BoxContainer.ALIGNMENT_CENTER
	U.picture(seal_row, U.sprite("icon_wax_seal"), Vector2(44, 44))
	var summary := U.panel(confirm, 14, U.PARCHMENT)
	var list := U.box(summary, false, 6)
	for id: StringName in selected:
		U.label(list, AssetRegistry.cards[id].display_name, 22, U.INK, true)
	U.label(confirm, "Uma acusação incorreta encerra sua investigação.", 17, U.BRASS_LIGHT)
	var buttons: Container = U.flow(confirm, 10, 8) if _compact else U.box(confirm, true, 14)
	if buttons is BoxContainer:
		(buttons as BoxContainer).alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(buttons, "Voltar e revisar", func() -> void:
		var node: Node = confirm
		while node and node.get_parent() != self:
			node = node.get_parent()
		if node:
			node.queue_free(), U.WALNUT)
	U.button(buttons, "Acusar agora", submitted.emit.bind(selected), U.RED,
			CaseIcons.texture(CaseIcons.Kind.GAVEL, 34, U.BRASS_LIGHT), 24)
