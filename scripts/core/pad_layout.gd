class_name PadLayout
extends RefCounted
## What every button of a controller does: the two presets (an Xbox style and a PlayStation style controller) and the
## changes a player made to them on the Controls page (PauseControls).
##
## A button is named by its place, with the Xbox style's names: "a" is the lowest of the four, whatever is painted on it.
## JOBS says what each does in town, in a fight and in the menus, and those three go together: a change always swaps two
## buttons with all they do. So no button is ever without a job, and no job (Pick, Back and Pause above all) without a
## button. Each family of controllers has changes of its own, as a PlayStation controller has one button more (TOUCH), and
## ESSENTIAL jobs never go on that one: another controller would have no way to pick or go back.
##
## Screens go on using actions ("ui_accept", StoryControls.RIDE); fit() writes the player's buttons into Godot's input map
## for all of them. What makes a new action calls fit() after it. The two triggers are also buttons (GameInput sends
## TRIGGER_LEFT and TRIGGER_RIGHT as they go down and up), so every job can sit on them.
## To show a button, never write "A": name_of("a") is the word and PadGlyph the picture of the button that does that job now.

const XBOX: String = "xbox"
const PLAYSTATION: String = "playstation"
const FAMILIES: Array[String] = [XBOX, PLAYSTATION]
## What the player picked: one of FAMILIES, or the controller in use says it.
const AUTO: String = "auto"

const TOUCH: String = "touch"
## Buttons of our own for the triggers, past every one Godot knows.
const TRIGGER_LEFT: JoyButton = 100 as JoyButton
const TRIGGER_RIGHT: JoyButton = 101 as JoyButton
const CODES: Dictionary[String, JoyButton] = {
	"a": JOY_BUTTON_A, "b": JOY_BUTTON_B, "x": JOY_BUTTON_X, "y": JOY_BUTTON_Y,
	"lb": JOY_BUTTON_LEFT_SHOULDER, "rb": JOY_BUTTON_RIGHT_SHOULDER, "lt": TRIGGER_LEFT, "rt": TRIGGER_RIGHT,
	"ls": JOY_BUTTON_LEFT_STICK, "rs": JOY_BUTTON_RIGHT_STICK,
	"up": JOY_BUTTON_DPAD_UP, "down": JOY_BUTTON_DPAD_DOWN, "left": JOY_BUTTON_DPAD_LEFT, "right": JOY_BUTTON_DPAD_RIGHT,
	"view": JOY_BUTTON_BACK, "menu": JOY_BUTTON_START, "touch": JOY_BUTTON_TOUCHPAD,
}
const TRIGGERS: Dictionary[String, JoyAxis] = {"lt": JOY_AXIS_TRIGGER_LEFT, "rt": JOY_AXIS_TRIGGER_RIGHT}
## The jobs a player cannot do without.
const ESSENTIAL: Array[String] = ["a", "b", "menu"]

const TOWN: String = "town"
const FIGHT: String = "fight"
const MENU: String = "menu"
const PLACES: Array[Array] = [[TOWN, "In town"], [FIGHT, "In a fight"], [MENU, "In menus"]]
const JOBS: Dictionary[String, Dictionary] = {
	"a": {TOWN: "Talk, heal, open", FIGHT: "Pick, dodge, catch", MENU: "Pick"},
	"b": {TOWN: "Wave, or hop off", FIGHT: "Back, or run away", MENU: "Back"},
	"x": {TOWN: "Call titan, or shop", FIGHT: "Bag", MENU: "Titan-dex"},
	"y": {TOWN: "Bike", FIGHT: "Swap titans", MENU: "Show the buttons"},
	"lb": {TOWN: "Hold: walk slowly", FIGHT: "Use a potion", MENU: "Page before"},
	"rb": {TOWN: "Your team", FIGHT: "Throw a Tamer Ball", MENU: "Next page"},
	"lt": {TOWN: "Hold: see more", FIGHT: "Show a good move", MENU: "Map: see more"},
	"rt": {TOWN: "Hold: look closer", FIGHT: "Dodge or catch", MENU: "Map: look closer"},
	"ls": {TOWN: "What do I do next?", FIGHT: "What happened?", MENU: "To the first card"},
	"rs": {TOWN: "Look straight ahead", FIGHT: "Cheer for your titan", MENU: "Map: where am I?"},
	"up": {TOWN: "Walk up", FIGHT: "Move up", MENU: "Move up"},
	"down": {TOWN: "Walk down", FIGHT: "Move down", MENU: "Move down"},
	"left": {TOWN: "Walk left", FIGHT: "Move left", MENU: "Move left"},
	"right": {TOWN: "Walk right", FIGHT: "Move right", MENU: "Move right"},
	"view": {TOWN: "Map", FIGHT: "What beats what?", MENU: "Map"},
	"menu": {TOWN: "Pause", FIGHT: "Pause", MENU: "Close the menu"},
	"touch": {TOWN: "Titan-dex", FIGHT: "What beats what?", MENU: "Titan-dex"},
}
## The sticks themselves stay as they are.
const STICKS: Dictionary[String, Dictionary] = {
	"left_stick": {TOWN: "Walk and run", FIGHT: "Move", MENU: "Move"},
	"right_stick": {TOWN: "Look around", FIGHT: "Look around", MENU: "Slide map, turn titan"},
}
## What is written on a button, or said of it: [on the button, in a sentence].
const NAMES: Dictionary[String, Dictionary] = {
	XBOX: {
		"a": ["A", "A"], "b": ["B", "B"], "x": ["X", "X"], "y": ["Y", "Y"], "lb": ["LB", "LB"], "rb": ["RB", "RB"],
		"lt": ["LT", "LT"], "rt": ["RT", "RT"], "ls": ["L", "the left stick's click"], "rs": ["R", "the right stick's click"],
		"up": ["", "D-pad up"], "down": ["", "D-pad down"], "left": ["", "D-pad left"], "right": ["", "D-pad right"],
		"view": ["", "View"], "menu": ["", "Menu"], "touch": ["", "the touchpad"],
	},
	PLAYSTATION: {
		"a": ["", "Cross"], "b": ["", "Circle"], "x": ["", "Square"], "y": ["", "Triangle"], "lb": ["L1", "L1"], "rb": ["R1", "R1"],
		"lt": ["L2", "L2"], "rt": ["R2", "R2"], "ls": ["L3", "L3"], "rs": ["R3", "R3"],
		"up": ["", "D-pad up"], "down": ["", "D-pad down"], "left": ["", "D-pad left"], "right": ["", "D-pad right"],
		"view": ["", "Create"], "menu": ["", "Options"], "touch": ["", "the touchpad"],
	},
}
## The save's field with a player's own changes: {"look": AUTO, XBOX: {job: button, ...}, PLAYSTATION: {...}}. A save
## without it has the presets.
const FIELD: String = "controller_buttons"
const SONY: int = 0x054C
const NOT_ON_TOUCH: String = "Pick, Back and Pause need a button\nthat every controller has."

static var look: String = AUTO
## The family of the controller used last, and whether it is a PlayStation 4 one (its small button says Share).
static var seen: String = XBOX
static var seen_ps4: bool = false
## Family -> job -> the button it was moved to (only the ones that moved).
static var changes: Dictionary[String, Dictionary] = {XBOX: {}, PLAYSTATION: {}}
## Action -> its buttons as the game made it: [[button, reads how far a trigger is pulled], ...].
static var _homes: Dictionary[StringName, Array] = {}


static func family() -> String:
	return seen if look == AUTO else look


## The family of a controller by what the system says of it: the maker's number, else its name.
static func family_of(name: String, maker: int = 0) -> String:
	if maker == SONY:
		return PLAYSTATION
	var words: String = name.to_lower()
	for mark: String in ["playstation", "dualsense", "dualshock", "sony", "ps3", "ps4", "ps5"]:
		if words.contains(mark):
			return PLAYSTATION
	# What Linux calls a PlayStation 4 controller on its own.
	return PLAYSTATION if words.strip_edges() == "wireless controller" else XBOX


static func is_ps4(name: String, product: int = 0) -> bool:
	return product in [0x05C4, 0x09CC, 0x0BA0] or name.to_lower().contains("ps4") or name.to_lower().contains("dualshock 4")


## The buttons a family has.
static func buttons(of_family: String = family()) -> Array[String]:
	var all: Array[String] = CODES.keys()
	if of_family != PLAYSTATION:
		all.erase(TOUCH)
	return all


## The button that does `job` now, and the job that `button` does now.
static func button_of(job: String, of_family: String = family()) -> String:
	return str(changes[of_family].get(job, job))


static func job_of(button: String, of_family: String = family()) -> String:
	for job: String in changes[of_family]:
		if changes[of_family][job] == button:
			return job
	return button


## What `button` does now in `place` (TOWN, FIGHT or MENU).
static func does(button: String, place: String, of_family: String = family()) -> String:
	return str(JOBS[job_of(button, of_family)][place])


## The button that does `job` now, in words: "press %s".
static func name_of(job: String) -> String:
	return button_name(button_of(job))


static func button_name(button: String, of_family: String = family()) -> String:
	if button == "view" and of_family == PLAYSTATION and seen_ps4:
		return "Share"
	return NAMES[of_family][button][1]


static func is_changed(of_family: String = family()) -> bool:
	return not changes[of_family].is_empty()


## Why two buttons cannot trade places ("" when they can).
static func swap_problem(one: String, other: String, of_family: String = family()) -> String:
	if TOUCH in [one, other] and (job_of(one, of_family) in ESSENTIAL or job_of(other, of_family) in ESSENTIAL):
		return NOT_ON_TOUCH
	return ""


## The two buttons trade all they do. "" when it is done, else why not.
static func swap(one: String, other: String, of_family: String = family()) -> String:
	var problem: String = swap_problem(one, other, of_family)
	if not problem.is_empty() or one == other:
		return problem
	var job_one: String = job_of(one, of_family)
	var job_other: String = job_of(other, of_family)
	_put(job_one, other, of_family)
	_put(job_other, one, of_family)
	return ""


static func _put(job: String, button: String, of_family: String) -> void:
	if job == button:
		changes[of_family].erase(job)
	else:
		changes[of_family][job] = button


## Back to the preset.
static func reset(of_family: String = family()) -> void:
	changes[of_family].clear()


static func to_dict() -> Dictionary:
	var out: Dictionary = {"look": look}
	for one: String in FAMILIES:
		out[one] = changes[one].duplicate()
	return out


## Nothing to keep: a save without the field says the same.
static func is_plain() -> bool:
	return look == AUTO and FAMILIES.all(func(one: String) -> bool: return changes[one].is_empty())


## Takes over what a save says. Anything odd in a family's changes gives that family its preset: a half-read layout could
## leave a player without a way back.
static func read(raw: Variant) -> void:
	look = AUTO
	var data: Dictionary = raw if raw is Dictionary else {}
	if data.get("look") is String and data["look"] in FAMILIES:
		look = data["look"]
	for one: String in FAMILIES:
		changes[one] = _checked(data.get(one), one)


static func _checked(raw: Variant, of_family: String) -> Dictionary:
	if not raw is Dictionary:
		return {}
	var there: Array[String] = buttons(of_family)
	var out: Dictionary = {}
	for job: Variant in raw:
		var button: Variant = raw[job]
		if not (job is String and button is String and there.has(job) and there.has(button)) or out.values().has(button) \
				or (button == TOUCH and job in ESSENTIAL):
			return {}
		if job != button:
			out[job] = button
	# The same buttons on both sides: each that lost its job has another's.
	for job: String in out:
		if not out.values().has(job):
			return {}
	return out


## Writes the buttons into Godot's input map: every action there with a button of the controller gets the one the player has
## for it. Call it after adding an action.
static func fit() -> void:
	for action: StringName in InputMap.get_actions():
		if str(action).begins_with("ui_") and not GameInput.ACTIONS.has(str(action)):
			continue  # Godot's own, which the game does not use.
		if not _homes.has(action):
			_homes[action] = _found(action)
		var homes: Array = _homes[action]
		if homes.is_empty():
			continue
		var wanted: Array[InputEvent] = []
		for home: Array in homes:
			wanted.append(_event(button_of(home[0]), home[1]))
		_give(action, wanted)


static func _found(action: StringName) -> Array:
	var out: Array = []
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventJoypadButton:
			var button: Variant = CODES.find_key((event as InputEventJoypadButton).button_index)
			if button != null:
				out.append([button, false])
		elif event is InputEventJoypadMotion:
			var trigger: Variant = TRIGGERS.find_key((event as InputEventJoypadMotion).axis)
			if trigger != null:
				out.append([trigger, true])
	return out


static func _event(button: String, pulled: bool) -> InputEvent:
	if pulled and TRIGGERS.has(button):
		var motion := InputEventJoypadMotion.new()
		motion.axis = TRIGGERS[button]
		motion.axis_value = 1.0
		motion.device = -1
		return motion
	var press := InputEventJoypadButton.new()
	press.button_index = CODES[button]
	press.device = -1
	return press


## Only touches an action whose buttons are others now: one that is held down is let go by it.
static func _give(action: StringName, wanted: Array[InputEvent]) -> void:
	var old: Array[InputEvent] = []
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventJoypadButton or (event is InputEventJoypadMotion and TRIGGERS.values().has((event as InputEventJoypadMotion).axis)):
			old.append(event)
	if _same(old, wanted):
		return
	for event: InputEvent in old:
		InputMap.action_erase_event(action, event)
	for event: InputEvent in wanted:
		InputMap.action_add_event(action, event)


static func _same(one: Array[InputEvent], other: Array[InputEvent]) -> bool:
	if one.size() != other.size():
		return false
	for i: int in one.size():
		if not one[i].is_match(other[i]):
			return false
	return true
