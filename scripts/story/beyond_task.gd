class_name BeyondTask
extends Node3D
## What there is to do in a place behind a star gate, with the feet alone: a few things to walk up to (HollowLanterns'
## lantern flowers, TideShells' shells), each kept in the save once done (the flags "<place>_<kind>_<i>"), a note that
## counts them, and with the last one the place's guardian comes out (its "guardian" key: a big wild titan that is there
## from then on) and the story hears its "flag" (data/story/chapter6.json).

## How long the "2 of 5" over the one just done stays (s).
const COUNT_TIME: float = 2.6
## How long the guardian takes to rise (s).
const RISE_TIME: float = 1.6

var area: PlaceArea
## Each thing: {node, on, lit (0 to 1), words, wait} and what its own kind adds.
var things: Array[Dictionary] = []
## What the save calls one ("lantern").
var kind: String = ""
## Being this close (m) does one, and how long it takes to show it (s).
var reach: float = 1.0
var show_time: float = 1.0
var _screen: StoryScreen
var _clock: float = 0.0
var _woke: bool = false


## The save's flag for thing `index` of `kind_of` in place `id`.
static func flag_name(id: String, kind_of: String, index: int) -> String:
	return "%s_%s_%d" % [id, kind_of, index]


## Takes thing `node` in; its count is written `high` over it.
func _take(node: Node3D, high: float, more: Dictionary) -> void:
	var words := Label3D.new()
	words.name = "Count"
	words.font_size = 72
	words.pixel_size = 0.007
	words.outline_size = 20
	words.modulate = Color(1.0, 0.95, 0.75)
	words.outline_modulate = Color(0.16, 0.1, 0.2)
	words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	words.position = Vector3(0.0, high, 0.0)
	words.visible = false
	node.add_child(words)
	add_child(node)
	var thing: Dictionary = {"node": node, "lit": 0.0, "on": false, "words": words, "wait": 0.0}
	thing.merge(more)
	things.append(thing)


func _ready() -> void:
	var node: Node = self
	while node != null and not node is StoryScreen:
		node = node.get_parent()
	_screen = node as StoryScreen
	for i: int in things.size():
		if _party() != null and _party().has_flag(flag_name(area.id, kind, i)):
			things[i]["on"] = true
			things[i]["lit"] = 1.0
	_settle()
	for i: int in things.size():
		_show(i)
	if all_lit():
		wake_guardian()


func _party() -> Party:
	var life: BattleLife = _screen.get_node_or_null("BattleLife") as BattleLife if _screen != null else null
	return life.party if life != null else null


func count_lit() -> int:
	return things.filter(func(t: Dictionary) -> bool: return t["on"]).size()


func all_lit() -> bool:
	return not things.is_empty() and count_lit() == things.size()


func _physics_process(delta: float) -> void:
	_clock += delta
	var feet: Vector3 = area.tamer.global_position
	var story: StoryLife = _screen.get_node_or_null("StoryLife") as StoryLife if _screen != null else null
	var free: bool = story != null and not story.busy() and not area.tamer.held
	for i: int in things.size():
		var t: Dictionary = things[i]
		var at: Vector3 = (t["node"] as Node3D).global_position
		if free and not bool(t["on"]) and Vector2(feet.x - at.x, feet.z - at.z).length() <= reach:
			light(i, story)
			free = not story.busy()
		if bool(t["on"]) and float(t["lit"]) < 1.0:
			t["lit"] = move_toward(float(t["lit"]), 1.0, delta / show_time)
		if float(t["wait"]) > 0.0:
			t["wait"] = float(t["wait"]) - delta
			var words: Label3D = t["words"]
			words.visible = float(t["wait"]) > 0.0
			words.modulate.a = clampf(float(t["wait"]) / 0.5, 0.0, 1.0)
			words.outline_modulate.a = words.modulate.a
		_show(i)


## Does thing `index` for good: saved, with a note that climbs with each one. The last wakes the guardian.
func light(index: int, story: StoryLife) -> void:
	var t: Dictionary = things[index]
	t["on"] = true
	t["wait"] = COUNT_TIME
	(t["words"] as Label3D).text = "%d of %d" % [count_lit(), things.size()]
	var party: Party = story.life.party
	party.set_flag(flag_name(area.id, kind, index))
	GameAudio.of(self).sfx("beat_good", 0.8 + 0.12 * count_lit())
	if not all_lit():
		party.persist()
		return
	var flag: String = str((area.data.get("guardian", {}) as Dictionary).get("flag", ""))
	party.set_flag(flag)
	party.persist()
	wake_guardian(true)
	if not flag.is_empty():
		story.hook("flag:" + flag)


## The place's big titan comes out: a wild one like the others, met by walking up to it. `rising`: it grows out of the
## ground now (the last thing was just done); else it is simply there.
func wake_guardian(rising: bool = false) -> void:
	var who: Dictionary = area.data.get("guardian", {})
	if _woke or who.is_empty() or area.wild == null:
		return
	_woke = true
	var at: Vector3 = area.at(who["at"])
	var entry: Dictionary = area.wild.place_wanderer(str(who["titan"]), Vector2(at.x, at.z), int(who["level"]), float(who.get("tall", WildLife.TALL)))
	if not rising:
		return
	_turn_view(at)  # It often comes up behind the tamer's back.
	var figure: Node3D = entry["node"]
	entry["wait"] = RISE_TIME + 4.0  # It stands and looks before it strolls.
	figure.scale = Vector3(0.6, 0.05, 0.6)
	var rise: Tween = figure.create_tween()
	rise.tween_property(figure, "scale", Vector3.ONE, RISE_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(0.5)
	rise.parallel().tween_callback(GameAudio.of(self).cry.bind(str(who["titan"]))).set_delay(1.0)


## Turns the player's view, at its own pace, to `at` (the world): what they just did shows there.
func _turn_view(at: Vector3) -> void:
	var rig: ShoulderRig = _screen.camera().rig if _screen != null else null
	if rig != null:
		var way: Vector3 = at - area.tamer.global_position
		rig.turn_to(atan2(-way.x, -way.z))


## Once the save's things are known, before anything is drawn.
func _settle() -> void:
	pass


## Draws thing `index` as far as it is done (its "lit").
func _show(_index: int) -> void:
	pass
