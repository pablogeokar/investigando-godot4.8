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
var _stacked := false
var _last_size := Vector2.ZERO
var _card_w := 152.0


func configure(state: MatchState, accusation: bool) -> void:
	U.fill(self)
	_accuse = accusation
	_notes = state.active().notepad
	_groups = _notes.groups
	_previous = state.active().last_suggestion_key if state.config.prevent_repeat_suggestion else ""
	for i in 3:
		selected.append(state.room() if i == 2 and not accusation else _groups[i][0])
	get_viewport().size_changed.connect(_resize, CONNECT_DEFERRED)
	_build()


func _resize() -> void:
	if not is_inside_tree() or U.viewport_size(self) == _last_size:
		return
	var reviewing := get_child_count() > 1
	var warning := _warning.text
	U.clear(self)
	_slots.clear()
	_build()
	_warning.text = warning
	if reviewing:
		_confirm()


func _build() -> void:
	_last_size = U.viewport_size(self)
	_compact = U.is_compact(self)
	var area := U.safe_rect(self, 4.0 if _compact else 18.0)
	var frame_w := minf(890.0, area.size.x)
	_stacked = frame_w < 640.0
	var body := U.modal(self, "", 890, Color("#06090fd0"))
	var header := U.box(body, true, 6)
	header.alignment = BoxContainer.ALIGNMENT_CENTER
	var spacer := Control.new()
	spacer.custom_minimum_size.x = 42
	header.add_child(spacer)
	var title := "FAZER ACUSAÇÃO" if _accuse else "FAÇA SEU PALPITE"
	var center := CenterContainer.new()
	center.size_flags_horizontal = SIZE_EXPAND_FILL
	header.add_child(center)
	U.brass_plaque(center, title, (14 if _stacked else 17) if _compact else 25, 16 if _compact else 32, 6 if _compact else 9)
	var close_btn := U.button(header, "×", dismissed.emit, U.WALNUT)
	close_btn.custom_minimum_size = Vector2(44, 44)
	close_btn.add_theme_font_size_override("font_size", 20)
	var row := U.box(body, not _stacked, 8 if _compact else 18)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	if _stacked:
		_card_w = clampf((area.size.y - 244.0) * 0.25, 64, 114)
	elif _compact:
		_card_w = clampf(minf((frame_w - 416.0) / 3.0, (area.size.y - 242) * 0.75), 56, 128)
	else:
		_card_w = clampf((area.size.y - 330.0) * 0.75, 96, 142)
	for i in 3:
		var slot := U.box(row, false, 4)
		slot.size_flags_horizontal = SIZE_EXPAND_FILL
		_slots.append(slot)
		_draw_slot(i)
	_warning = U.paragraph(body,
			"Se errar, você será eliminado da investigação!" if _accuse else "O local corresponde à sala atual.",
			14 if _compact else 16, U.BRASS_LIGHT)
	var actions := U.footer(body)
	U.button(actions, "Revisar acusação" if _accuse else "Confirmar palpite", _confirm, U.GOLD,
			CaseIcons.texture(CaseIcons.Kind.CHECK, 32, U.INK), 20)
	U.button(actions, "Cancelar", dismissed.emit, U.RED,
			null if _stacked else CaseIcons.texture(CaseIcons.Kind.CROSS, 28, U.CREAM), 18)


func _round_arrow(parent: Node, icon_kind: CaseIcons.Kind, action: Callable) -> Button:
	var btn := Button.new()
	btn.focus_mode = Control.FOCUS_NONE
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var d := 44.0 if _compact else 36.0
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

	var card_frame := U.ornate_panel(slot, 8 if _compact else 12, U.PARCHMENT, 14.0 if _compact else 18.0, U.BRASS_DARK)
	var inner := U.box(card_frame, false, 3 if _compact else 6)
	inner.alignment = BoxContainer.ALIGNMENT_CENTER
	var category: String = "LOCAL ATUAL" if locked else ["SUSPEITO", "ARMA", "LOCAL"][i]
	if not _stacked:
		U.label(inner, category, 13 if _compact else 17, U.INK, true)
		if not _compact:
			U.divider(inner, false, 120, 12)
	var mid := U.box(inner, true, 5)
	mid.alignment = BoxContainer.ALIGNMENT_CENTER
	if not locked:
		_round_arrow(mid, CaseIcons.Kind.ARROW_LEFT, _shift.bind(i, -1))
	var art_well := U.panel(mid, 3 if _compact else 5, Color("#241911"))
	art_well.size_flags_vertical = SIZE_SHRINK_CENTER
	var image := U.card(art_well, selected[i], _card_w)
	var details := inner
	if _stacked:
		details = U.box(mid, false, 4)
		details.size_flags_horizontal = SIZE_EXPAND_FILL
		details.alignment = BoxContainer.ALIGNMENT_CENTER
		U.label(details, category, 12, U.SEPIA, true)
	if not locked:
		_round_arrow(mid, CaseIcons.Kind.ARROW_RIGHT, _shift.bind(i, 1))
	if _compact:
		U.paragraph(details, AssetRegistry.cards[selected[i]].display_name, 14, U.INK, true)
	var marks: Array = _notes.marks[selected[i]]
	var hint := "✓ Identificada" if DeductionNotepad.Mark.YES in marks else "? Em aberto"
	var hint_col := Color("#166346") if DeductionNotepad.Mark.YES in marks else U.SEPIA
	if DeductionNotepad.Mark.YES not in marks and marks[_notes.viewer] == DeductionNotepad.Mark.NO:
		hint = "✗ Não tenho"
		hint_col = U.RED
	U.label(details, hint, 12 if _compact else 14, hint_col, false)
	if not locked and (not _compact or _stacked):
		U.label(details, "%d / %d" % [_groups[i].find(selected[i]) + 1, _groups[i].size()], 12 if _compact else 13, U.SEPIA, true)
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
		U.paragraph(list, AssetRegistry.cards[id].display_name, 18 if _compact else 22, U.INK, true)
	U.paragraph(confirm, "Uma acusação incorreta encerra sua investigação.", 17, U.BRASS_LIGHT)
	var buttons := U.footer(confirm)
	U.button(buttons, "Voltar e revisar", func() -> void:
		var node: Node = confirm
		while node and node.get_parent() != self:
			node = node.get_parent()
		if node:
			node.queue_free(), U.WALNUT)
	U.button(buttons, "Acusar agora", submitted.emit.bind(selected), U.RED,
			CaseIcons.texture(CaseIcons.Kind.GAVEL, 34, U.BRASS_LIGHT), 24)
