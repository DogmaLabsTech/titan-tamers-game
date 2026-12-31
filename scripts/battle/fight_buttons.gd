class_name FightButtons
extends Node
## The controller's quick buttons in a fight (PadLayout says which button is which): the bag, the team, a potion and the
## ball at one press, a good move shown, the last lines read again, what beats what, a cheer, the dodge on a trigger, and
## Pause; and the right stick, which looks round the arena while the player chooses. They press the fight's own buttons and open its own cards, so whatever cannot be done now stays not done.
## BattleLife adds it to a fight.

const BAG: StringName = &"fight_bag"
const TEAM: StringName = &"fight_team"
const POTION: StringName = &"fight_potion"
const BALL: StringName = &"fight_ball"
const TIP: StringName = &"fight_tip"
const DODGE: StringName = &"fight_dodge"
const LINES: StringName = &"fight_lines"
const CHEER: StringName = &"fight_cheer"
const TYPES: StringName = &"fight_types"
const PAUSE: StringName = &"fight_pause"
## Action -> the buttons (PadLayout) whose job it is.
const ACTIONS: Dictionary[StringName, Array] = {
	BAG: ["x"], TEAM: ["y"], POTION: ["lb"], BALL: ["rb"], TIP: ["lt"], DODGE: ["rt"], LINES: ["ls"], CHEER: ["rs"],
	TYPES: ["view", "touch"], PAUSE: ["menu"],
}
const CHEER_AGAIN: float = 2.0

var fight: BattleScreen
var _cheered: float = 0.0
## The right stick's push (-1..1 each way, y down). Tests put theirs here.
var stick: Callable = FollowCamera._look_stick


static func attach(to: BattleScreen) -> FightButtons:
	var buttons := FightButtons.new()
	buttons.name = "FightButtons"
	buttons.fight = to
	to.add_child(buttons)
	return buttons


static func ensure_actions() -> void:
	for action: StringName in ACTIONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action)
		for button: String in ACTIONS[action]:
			var press := InputEventJoypadButton.new()
			press.button_index = PadLayout.CODES[button]
			press.device = -1
			InputMap.action_add_event(action, press)
	PadLayout.fit()


func _ready() -> void:
	ensure_actions()
	# Their own buttons on the fight's buttons.
	for pair: Array in [[fight.bag_button, "x"], [fight.swap_button, "y"], [fight.ball_button, "rb"]]:
		(pair[0] as HudTile).quick = pair[1]


func _process(delta: float) -> void:
	_cheered = maxf(0.0, _cheered - delta)
	if fight.battle == null or fight.camera == null:
		return
	# Let go as soon as the turn is over: a move and a dodge are seen from the fight's own view.
	fight.camera.gaze = _look() if not fight._done and choosing() else Vector2.ZERO


## Up and down as the player has them in town (Settings).
func _look() -> Vector2:
	var push: Vector2 = stick.call()
	var audio: GameAudio = GameAudio.of(self)
	return push * Vector2(1.0, -1.0) if audio != null and audio.settings != null and audio.settings.view_flipped else push


func _unhandled_input(event: InputEvent) -> void:
	if not event is InputEventJoypadButton or not event.is_pressed() or fight.battle == null or fight._done:
		return
	for action: StringName in ACTIONS:
		if event.is_action_pressed(action):
			get_viewport().set_input_as_handled()
			_do(action)
			return


## The player chooses now, with the fight's buttons there to press.
func choosing() -> bool:
	return fight.buttons.visible and not fight.hud.leaving() and not fight.popup.visible and fight._deaf <= 0.0 \
			and fight.battle.phase == Battle.Phase.CHOOSE and fight.show_playing() == null and not fight._ball_busy()


func _do(action: StringName) -> void:
	match action:
		PAUSE:
			FightPause.open(fight)
		DODGE:
			if not fight.popup.visible and fight.show_playing() == null:
				fight._press()
		CHEER:
			_cheer()
		_:
			if choosing():
				_choose(action)


func _choose(action: StringName) -> void:
	match action:
		BAG:
			_push(fight.bag_button)
		TEAM:
			_push(fight.swap_button)
		BALL:
			_push(fight.ball_button)
		POTION:
			_potion()
		TIP:
			var best: Button = fight._best_button()
			if best != null:
				best.grab_focus()
				MenuLook.sound(self, "move")
		LINES:
			_card("What just happened?", "\n".join(fight.told_lines))
		TYPES:
			_card("What beats what?", types_told())


## As a press on the button itself; one that is greyed or not there only says no.
func _push(button: Button) -> void:
	if button.visible and not button.disabled:
		button.pressed.emit()
	else:
		MenuLook.sound(self, "no")


## Asks who gets the smallest potion that helps, the titan that fights first; with none that helps, the bag says why.
func _potion() -> void:
	for item: String in GameItems.bag_items():
		if GameItems.effect(item) != "heal" or fight.battle.party.item_count(item) <= 0 or not fight._usable(item):
			continue
		fight._pick_item(item)
		var mine: Button = fight.popup_buttons.get_node_or_null("Titan%d" % fight.battle.mine_index) as Button
		if mine != null and not mine.disabled:
			ScreenKit.focus_soon(mine)
		return
	fight.open_bag()


func _card(title: String, text: String) -> void:
	fight._open_popup(title, text, [["Back", "Back", fight._close_popup, {"icon": "back"}]], fight._close_popup, false)


## "Water beats Fire." for each type there is.
static func types_told() -> String:
	var lines: Array[String] = []
	for strong: String in BattleRules.BEATS:
		lines.append("%s beats %s." % [strong.capitalize(), str(BattleRules.BEATS[strong]).capitalize()])
	return "\n".join(lines)


## Only for joy: the tamer cheers and the titan answers.
func _cheer() -> void:
	if _cheered > 0.0 or fight.popup.visible or fight.show_playing() != null or fight.battle.phase != Battle.Phase.CHOOSE or not fight.battle.mine().is_up():
		return
	_cheered = CHEER_AGAIN
	fight._kid(FightTamer.CHEER)
	fight.cry(0)
