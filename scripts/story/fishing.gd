class_name Fishing
extends CanvasLayer
## At the post by Shellport's dock. The story holds the walk and gives it back before the wild fight.

signal finished(caught: bool)

const POST: Vector2 = preload("res://assets/story/places/shellport/place.gd").FISHING_POST
const WATER: Vector2 = Vector2(-7.65, -47.96)
## Seconds to answer the dip. Pressing before it costs nothing.
const BITE: float = 3.2

enum Step { WAIT, DIP, MISSED, DONE }

var story: StoryLife
var line: FishingLine
var pull: FishingArt.Tile
var stop: FishingArt.Tile
var hint: TextureRect
var step: Step
var time: float
var dip_at: float
var window: float


static func by_post(s: StoryLife) -> bool:
	if s.area() != "shellport" or s.tamer.held or s.tamer.indoors or s.tamer.is_riding() or s.quests.shot != null:
		return false
	var bank: Vector3 = s.travel.place.at(POST)
	var feet: Vector3 = s.tamer.global_position
	return feet.z > bank.z + 0.2 and feet.distance_to(bank) < StoryLife.TALK_REACH \
			and not water_titans(s.travel.place.wild).is_empty()


## As for the wanderers, each entry in the place's pool gets one chance.
static func water_titans(wild: WildLife) -> Array[String]:
	var here: Array[String] = []
	for id: String in wild.pool:
		var titan := wild.titans.get_titan(id)
		if titan != null and titan.type == "water":
			here.append(id)
	return here


static func prompt(s: StoryLife) -> Button:
	var button := FishingArt.Tile.new()
	button.name = "Fish"
	button.caption = "Fish"
	button.pressed.connect(s.talk_to_near)
	s.talk_button.get_parent().add_child(button)
	s.life._place(button, 0)
	return button


static func play(s: StoryLife) -> void:
	var wild: WildLife = s.travel.place.wild
	var here: Array[String] = water_titans(wild)
	if here.is_empty():
		return
	s._hold()
	var game := Fishing.new()
	game.name = "Fishing"
	game.layer = 11
	game.story = s
	s.add_child(game)
	var caught: bool = await game.finished
	await s.quests.end_shot()
	s.goal_label.visible = true
	s.show_goal()
	game.queue_free()
	s._release()
	if caught:
		var species: String = here[wild.rng.randi() % here.size()]
		wild.met.emit(species, wild.level_for(false, species), false)


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_keep_walk_away)
	var water: Vector3 = story.travel.place.at(WATER) + Vector3.UP * PlaceTerrain.WATER_LIFT
	story.tamer.turn_to(water)
	# Look down the side of the dock, clear of the trestle and the floating lantern.
	var middle: Vector3 = story.travel.place.at(Vector2(-6.7, -48.1))
	story.quests.begin_shot(middle + Vector3(0.0, 4.2, 4.5), middle + Vector3.UP * 0.38, 46.0)
	line = FishingLine.make(story.tamer, water)
	story.travel.place.add_child(line)
	pull = FishingArt.Tile.new()
	add_child(pull)
	pull.pressed.connect(_press)
	stop = FishingArt.Tile.new()
	stop.job = "b"
	stop.caption = "Stop"
	add_child(stop)
	# The walking stick and bike are away. Leave the middle clear for the float.
	stop.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	pull.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	stop.offset_left = ScreenKit.MARGIN
	stop.offset_right = ScreenKit.MARGIN + stop.custom_minimum_size.x
	pull.offset_left = -ScreenKit.MARGIN - pull.custom_minimum_size.x
	pull.offset_right = -ScreenKit.MARGIN
	for button: Button in [stop, pull]:
		button.offset_bottom = -ScreenKit.MARGIN
		button.offset_top = -ScreenKit.MARGIN - button.custom_minimum_size.y
	stop.pressed.connect(_finish.bind(false))
	story.goal_label.visible = false
	hint = TextureRect.new()
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(hint)
	hint.set_anchors_preset(Control.PRESET_CENTER_TOP)
	hint.offset_left = -256
	hint.offset_top = 59
	window = BITE * (BattleRules.EASY_TIMING if GameAudio.of(self).settings.easy_timing else 1.0)
	_cast(QuestLife.SHOT_TIME)


## A first touch brings these back, even if the cast began with a mouse.
func _keep_walk_away(kind: String) -> void:
	if kind == GameInput.TOUCH:
		for path: NodePath in [^"TouchStick", ^"RideButton"]:
			var item := story.screen.get_node(path) as CanvasItem
			item.visible = false
			if not story._hidden.has(item):
				story._hidden.append(item)


func _cast(delay: float) -> void:
	time = -delay
	dip_at = FishingLine.CAST + randf_range(1.3, 2.4)
	step = Step.WAIT
	_say("Pull when the float dips.", "Wait...")


func _say(text: String, button: String) -> void:
	var picture := AtlasTexture.new()
	picture.atlas = pull.sheet
	picture.region = FishingArt.words(text)
	hint.texture = picture
	hint.accessibility_name = text
	pull.caption = button


func _process(delta: float) -> void:
	if step == Step.DONE or step == Step.MISSED:
		return
	time += delta
	if time < 0.0:
		return
	if step == Step.WAIT and time >= dip_at:
		step = Step.DIP
		_say("A bite!", "Pull!")
	if time >= dip_at + window:
		step = Step.MISSED
		line.visible = false
		_say("It got away. Try again?", "Try again")
		return
	line.draw_cast(time, time - dip_at)


func _input(event: InputEvent) -> void:
	if event.is_echo() or step == Step.DONE:
		return
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed(PauseMenu.PAUSE_ACTION):
		get_viewport().set_input_as_handled()
		_finish(false)
	elif event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		_press()


func _press() -> void:
	if step == Step.DIP:
		_finish(true)
	elif step == Step.MISSED:
		_cast(0.0)


func _finish(caught: bool) -> void:
	step = Step.DONE
	visible = false
	line.queue_free()
	finished.emit(caught)
