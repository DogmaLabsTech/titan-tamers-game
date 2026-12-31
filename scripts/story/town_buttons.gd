class_name TownButtons
extends Node
## The controller's quick buttons while the tamer walks about (PadLayout says which button is which): the team and the
## map at one press, the walking titan called over, a wave, what to do next, the view straight ahead again, and the
## triggers to look closer or see more. The keyboard has some of them too (ACTIONS). Talking, the counters, the bike and
## Pause stay with who had them (StoryLife, BattleLife, Tamer, PauseMenu); nothing here works while one of those is busy.
## Added by StoryScreen after PauseMenu, whose pages it opens.

const WAVE: StringName = &"town_wave"
const CALL: StringName = &"town_call"
const TEAM: StringName = &"town_team"
const MAP: StringName = &"town_map"
const DEX: StringName = &"town_dex"
const GOAL: StringName = &"town_goal"
const AHEAD: StringName = &"town_ahead"
const CLOSER: StringName = &"town_closer"
const WIDER: StringName = &"town_wider"
## Action -> [its keys, the button (PadLayout) whose job it is].
const ACTIONS: Dictionary[StringName, Array] = {
	WAVE: [[KEY_V], "b"], CALL: [[KEY_F], "x"], TEAM: [[KEY_T], "rb"], MAP: [[KEY_M], "view"], DEX: [[], "touch"],
	GOAL: [[KEY_G], "ls"], AHEAD: [[KEY_C], "rs"], CLOSER: [[], "rt"], WIDER: [[], "lt"],
}
## A wave is not begun again before this (seconds), and the titan is not called again.
const WAVE_AGAIN: float = 1.2
const CALL_AGAIN: float = 1.0

var screen: StoryScreen
var menu: PauseMenu
var life: BattleLife
var tamer: Tamer
var _waved: float = 0.0
var _called: float = 0.0


static func attach(story: StoryScreen) -> TownButtons:
	var buttons := TownButtons.new()
	buttons.name = "TownButtons"
	buttons.screen = story
	story.add_child(buttons)
	return buttons


static func ensure_actions() -> void:
	for action: StringName in ACTIONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action, 0.2 if action in [CLOSER, WIDER] else 0.5)
		for code: Key in ACTIONS[action][0]:
			var key := InputEventKey.new()
			key.physical_keycode = code
			InputMap.action_add_event(action, key)
		var button: String = ACTIONS[action][1]
		if action in [CLOSER, WIDER]:
			var pull := InputEventJoypadMotion.new()
			pull.axis = PadLayout.TRIGGERS[button]
			pull.axis_value = 1.0
			pull.device = -1
			InputMap.action_add_event(action, pull)
		else:
			var press := InputEventJoypadButton.new()
			press.button_index = PadLayout.CODES[button]
			press.device = -1
			InputMap.action_add_event(action, press)
	PadLayout.fit()


func _ready() -> void:
	ensure_actions()
	menu = screen.get_node("PauseMenu") as PauseMenu
	life = screen.get_node("BattleLife") as BattleLife
	tamer = screen.tamer()


func _process(delta: float) -> void:
	_waved = maxf(0.0, _waved - delta)
	_called = maxf(0.0, _called - delta)
	var rig: ShoulderRig = screen.camera().rig
	if rig != null:
		rig.zoom = Input.get_axis(WIDER, CLOSER) if not tamer.held else 0.0


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	for action: StringName in ACTIONS:
		if action in [CLOSER, WIDER] or not event.is_action_pressed(action):
			continue
		if not menu.can_open():
			return
		if action == CALL and life.at_counter_of() == "shop":
			continue  # The same button buys there (BattleLife).
		get_viewport().set_input_as_handled()
		_do(action)
		return


func _do(action: StringName) -> void:
	match action:
		WAVE:
			_wave()
		CALL:
			_call()
		TEAM:
			menu.open_at("Team")
		MAP:
			menu.open_at("Map")
		DEX:
			# Not at once: the touchpad is easily pressed by mistake, and the Titan-dex is another screen.
			menu.open()
			ScreenKit.focus_soon(menu.main_button("Dex"))
		GOAL:
			_say_goal()
		AHEAD:
			if screen.camera().rig != null:
				screen.camera().rig.look_ahead()


## Hello to whoever is there; on the bike, off it.
func _wave() -> void:
	if tamer.is_riding():
		var off := InputEventAction.new()
		off.action = StoryControls.RIDE
		off.pressed = true
		tamer._unhandled_input(off)
		return
	if _waved > 0.0:
		return
	_waved = WAVE_AGAIN
	tamer.act(Tamer.WAVE)


## The first titan of the team comes to the tamer's side and says hello. One that stayed at home (Settings) walks along again.
func _call() -> void:
	if _called > 0.0 or life.party.fighters.is_empty():
		return
	_called = CALL_AGAIN
	var settings: GameSettings = GameAudio.of(self).settings
	if not settings.walk_with_titan:
		settings.walk_with_titan = true
		settings.write()
	tamer.act(Tamer.TELL)
	if tamer.buddy != null:
		tamer.buddy.come_here()


func _say_goal() -> void:
	var story: StoryLife = screen.get_node_or_null("StoryLife") as StoryLife
	if story == null or story.goal_label == null:
		return
	story.show_goal()
	GameAudio.of(self).sfx("text_blip", 1.2)
	var label: Label = story.goal_label
	label.pivot_offset = label.size / 2.0
	var tween: Tween = label.create_tween()
	tween.tween_property(label, "scale", Vector2.ONE * 1.12, 0.12).set_trans(Tween.TRANS_SINE)
	tween.tween_property(label, "scale", Vector2.ONE, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
