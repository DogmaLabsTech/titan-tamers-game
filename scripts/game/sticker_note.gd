class_name StickerNote
extends CanvasLayer
## A little painted card (TextLook). Wait for the fight or the reveal to finish.
## Two stickers won together give one note. Nothing here takes a press.


static func show_for(save: GameSave) -> void:
	if not save.is_inside_tree() or not GameAudio.of(save).settings.sticker_notes:
		return
	var screen: Node = save.get_tree().current_scene
	if not (screen is StoryScreen or screen is PackScreen or screen is FusionScreen or screen is MultiplayerScreen or screen is ClothesShop):
		return
	if screen.has_node("StickerNote"):
		return
	var note := StickerNote.new()
	note.name = "StickerNote"
	note.layer = 25
	screen.add_child(note)


func _process(_delta: float) -> void:
	if not GameAudio.of(self).settings.sticker_notes:
		queue_free()
		return
	var screen: Node = get_parent()
	if screen is StoryScreen:
		var menu := screen.get_node_or_null("PauseMenu") as PauseMenu
		if menu == null or not menu.can_open():
			return
		var quests := screen.get_node_or_null("StoryLife/QuestLife") as QuestLife
		if quests != null and (is_instance_valid(quests.note) or not quests.notes.is_empty()):
			return
	elif screen is PackScreen and screen.stage != PackScreen.Stage.DONE:
		return
	elif screen is FusionScreen and screen.show != null:
		return
	set_process(false)
	var plate := PanelContainer.new()
	plate.theme = MenuLook.theme()
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	TextLook.card(plate, TextLook.GOLD, TeamLook.SUN, 12.0)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 12)
	row.add_child(TeamLook.picture("cosmic", 42.0))
	row.add_child(MenuLook.rounded(MenuLook.light("Words", "New sticker!", 30)))
	plate.add_child(row)
	add_child(plate)
	plate.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	var top: float = 0.0
	if screen is StoryScreen:
		var goal := screen.get_node("Title") as Label
		top = goal.get_rect().end.y + 12.0
	elif screen is PackScreen:
		top = screen.size.y - 84.0  # Clear of the end panel's buttons.
	elif screen is FusionScreen:
		top = 20.0
	elif screen is ClothesShop:
		# Between the shop's name and the coins.
		plate.position.x = screen.size.x * 0.65 - plate.size.x * 0.5
		top = ClothesShop.HEAD_TOP
	elif screen is MultiplayerScreen:
		plate.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, ScreenKit.MARGIN)
		top = 66.0
	plate.position.y = top + 20.0
	if not screen is ClothesShop:  # The shop already plays it.
		MenuLook.sound(self, "badge")
	var tween := create_tween()
	tween.tween_property(plate, "position:y", top, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_interval(1.6)
	tween.tween_property(plate, "modulate:a", 0.0, 0.25)
	tween.tween_callback(queue_free)
