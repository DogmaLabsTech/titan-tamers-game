class_name BadgeCard
extends Control
## The badge screen after a gym leader is beaten for the first time: the screen dims, the badge's 3D
## model (ItemPicture, GameGyms "model") grows in with gold sparkles and keeps turning, with its name,
## who gave it and the prize in coins. The "Go on" button (tap or click it), A, Enter, B or Escape close it; it takes
## no press for SETTLE seconds, so a button mashed at the end of the fight does not skip it.
##   var card := BadgeCard.make(GameGyms.of("first"), 100)
##   card.closed.connect(...)
## A gym whose badge has no model yet shows the card without the picture.

signal closed

const SETTLE: float = 0.6
const PICTURE: int = 300
const GROW_TIME: float = 0.7

var gym: Dictionary
var prize: int = 0
var panel: PanelContainer
var picture: ItemPicture
var title: Label
var words: Label
var prize_label: Label
var go_on: Button
var sparkles: CPUParticles2D
var _settle: float = SETTLE


static func make(of_gym: Dictionary, coins: int) -> BadgeCard:
	var card := BadgeCard.new()
	card.gym = of_gym
	card.prize = coins
	card._build()
	return card


func _build() -> void:
	name = "BadgeCard"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.name = "Dim"
	dim.color = Color(GameTheme.NIGHT, 0.75)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	panel = PanelContainer.new()
	panel.name = "Panel"
	panel.add_theme_stylebox_override("panel", GameTheme.box(Color(GameTheme.NIGHT, 0.96), GameTheme.SUN, 6))
	panel.custom_minimum_size = Vector2(760.0, 0.0)
	center.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	panel.add_child(column)
	var heading := Label.new()
	heading.name = "Heading"
	heading.text = "You won a badge!"
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(heading)
	var stage := CenterContainer.new()
	stage.name = "Stage"
	stage.custom_minimum_size = Vector2(0.0, PICTURE)
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(stage)
	sparkles = CPUParticles2D.new()
	sparkles.name = "Sparkles"
	sparkles.emitting = false
	sparkles.one_shot = true
	sparkles.amount = 40
	sparkles.lifetime = 1.2
	sparkles.explosiveness = 0.9
	sparkles.direction = Vector2.UP
	sparkles.spread = 180.0
	sparkles.initial_velocity_min = 160.0
	sparkles.initial_velocity_max = 320.0
	sparkles.gravity = Vector2(0.0, 260.0)
	sparkles.scale_amount_min = 6.0
	sparkles.scale_amount_max = 12.0
	sparkles.color = GameTheme.SUN
	var fade := Gradient.new()
	fade.set_color(0, Color(1.0, 1.0, 1.0, 1.0))
	fade.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	sparkles.color_ramp = fade
	var model_id: String = str(gym.get("model", ""))
	if ItemModel.has_model(model_id):
		picture = ItemPicture.make(model_id, PICTURE, 1.2, 0.7)
		picture.name = "Badge"
		stage.add_child(picture)
		picture.add_child(sparkles)
		sparkles.position = Vector2(PICTURE / 2.0, PICTURE / 2.0)
	else:
		# No picture: the sparkles burst from a point in the middle of the card.
		stage.custom_minimum_size = Vector2(0.0, 40.0)
		var middle := Control.new()
		middle.name = "Middle"
		middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
		stage.add_child(middle)
		middle.add_child(sparkles)
	title = Label.new()
	title.name = "BadgeName"
	title.text = str(gym.get("badge_name", "Badge"))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", GameTheme.HEADING_SIZE)
	title.add_theme_color_override("font_color", GameTheme.SUN)
	column.add_child(title)
	words = Label.new()
	words.name = "Words"
	var leader: String = str(gym.get("leader", ""))
	words.text = "%s gives you the %s." % [leader, title.text] if not leader.is_empty() else "The %s is yours." % title.text
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.custom_minimum_size = Vector2(700.0, 0.0)
	column.add_child(words)
	var money := HBoxContainer.new()
	money.name = "Prize"
	money.alignment = BoxContainer.ALIGNMENT_CENTER
	money.mouse_filter = Control.MOUSE_FILTER_IGNORE
	money.visible = prize > 0
	money.add_child(ItemPicture.make("coin", 64, 1.6, 0.9))
	prize_label = Label.new()
	prize_label.name = "Coins"
	prize_label.text = "+%d coins" % prize
	prize_label.add_theme_color_override("font_color", GameTheme.SUN)
	money.add_child(prize_label)
	column.add_child(money)
	go_on = Button.new()
	go_on.name = "GoOn"
	go_on.text = "Go on"
	go_on.custom_minimum_size = Vector2(0.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	go_on.disabled = true
	go_on.add_theme_color_override("font_disabled_color", Color(0.3, 0.32, 0.4))
	go_on.pressed.connect(close)
	column.add_child(go_on)


func _ready() -> void:
	if picture != null and picture.model != null:
		picture.model.scale = Vector3.ONE * 0.01
		var grow: Tween = create_tween()
		grow.tween_property(picture.model, "scale", Vector3.ONE, GROW_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	sparkles.emitting = true
	GameAudio.of(self).sfx("heal", 1.25)


func _process(delta: float) -> void:
	if _settle > 0.0:
		_settle -= delta
		if _settle <= 0.0:
			go_on.disabled = false
			ScreenKit.highlight_when_wanted(go_on)


## True once it takes presses.
func ready_for_press() -> bool:
	return _settle <= 0.0


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_cancel") or (event.is_action_pressed("ui_accept") and get_viewport().gui_get_focus_owner() != go_on):
		get_viewport().set_input_as_handled()
		if ready_for_press():
			close()


func close() -> void:
	if not ready_for_press() or not visible:
		return
	visible = false
	closed.emit()
