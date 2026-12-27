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


func configure(state: MatchState, accusation: bool) -> void:
	U.fill(self)
	_accuse = accusation
	_notes = state.active().notepad
	_groups = _notes.groups
	_previous = state.active().last_suggestion_key if state.config.prevent_repeat_suggestion else ""
	var body := U.modal(self, "Acusação final" if accusation else "Faça seu palpite", 830)
	var row := U.box(body, true, 25)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	for i: int in range(3):
		selected.append(state.room() if i == 2 and not accusation else _groups[i][0])
		_slots.append(U.box(row))
		_draw_slot(i)
	_warning = U.label(body, "Se errar, você será eliminado da investigação!" if accusation else "O local corresponde à sala atual.", 17, U.GOLD)
	var actions := U.box(body, true)
	actions.alignment = BoxContainer.ALIGNMENT_CENTER
	U.button(actions, "Cancelar", dismissed.emit)
	U.button(actions, "Revisar acusação" if accusation else "Confirmar palpite", _confirm, U.RED if accusation else U.GOLD)


func _draw_slot(i: int) -> void:
	var slot := _slots[i]
	U.clear(slot)
	var locked := i == 2 and not _accuse
	U.label(slot, "LOCAL ATUAL" if locked else ["SUSPEITO", "ARMA", "LOCAL"][i], 16, U.GOLD)
	var image := U.card(slot, selected[i], 194)
	var marks: Array = _notes.marks[selected[i]]
	var hint := "✓ Identificada" if DeductionNotepad.Mark.YES in marks else "? Em aberto"
	if DeductionNotepad.Mark.YES not in marks and marks[_notes.viewer] == DeductionNotepad.Mark.NO:
		hint = "✗ Não tenho"
	U.label(slot, hint, 16)
	if not locked:
		var nav := U.box(slot, true)
		nav.alignment = BoxContainer.ALIGNMENT_CENTER
		U.button(nav, "‹", _shift.bind(i, -1))
		U.label(nav, "%d / %d" % [_groups[i].find(selected[i]) + 1, _groups[i].size()], 16)
		U.button(nav, "›", _shift.bind(i, 1))
	image.modulate.a = 0.55
	image.create_tween().tween_property(image, "modulate:a", 1.0, 0.15)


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
	var confirm := U.modal(self, "Confirmar acusação?", 640, Color("#101624fa"))
	for id: StringName in selected:
		U.label(confirm, AssetRegistry.cards[id].display_name, 24)
	U.label(confirm, "Uma acusação incorreta encerra sua investigação.", 18, U.GOLD)
	U.button(confirm, "Voltar e revisar", confirm.get_parent().get_parent().queue_free)
	U.button(confirm, "Acusar agora", submitted.emit.bind(selected), U.RED)
