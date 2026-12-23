class_name LandmarkLife
extends Node3D
## Brings Hearthfield's landmarks (this node's children, built by scenes/story/build_story.gd from
## HearthTown) to life when the town opens: each wild landmark's separate parts ("Part*" meshes: the
## dig's tent, sieve table, tarp and mastodon) stand on the rolling ground where they are; every
## landmark casts its shadow from a cheap copy (BuildingList.cheap_shadows; HearthScenery merges them into
## one shadow mesh; the clock's hands cast none); and the clock tower's
## hands show the game's time (DayCycle beside this node), turning only when the shown minute changes.
## The windows', lanterns' and clock faces' glow is DayCycle's (it finds the "Glow" materials here).

## The clock tower's node; its hands (HourHand0..3, MinuteHand0..3) are ClockHands'.
const CLOCK: String = "ClockTower"
## Wild parts are named so.
const PART_PREFIX: String = "Part"

var _day: DayCycle
var _clock: ClockHands


func _ready() -> void:
	_day = get_node_or_null("../DayCycle") as DayCycle
	for landmark: Node in get_children():
		# The clock's hands lie flat on its faces: their shadow is never seen, each would cost a draw per split.
		for pattern: String in ["HourHand*", "MinuteHand*"]:
			for hand: Node in landmark.find_children(pattern, "MeshInstance3D", true, false):
				(hand as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		BuildingList.cheap_shadows(landmark)
		# Only the wild area's ground rolls (WildLayout); a town landmark's parts stay where they were drawn.
		if (landmark as Node3D).global_position.z >= -TownLayout.HALF:
			continue
		for found: Node in landmark.find_children(PART_PREFIX + "*", "MeshInstance3D", true, false):
			var piece: MeshInstance3D = found as MeshInstance3D
			var foot: Vector3 = piece.global_position
			piece.global_position.y = WildLayout.height(foot.x, foot.z)
	var clock: Node = get_node_or_null(CLOCK)
	if clock != null:
		_clock = ClockHands.of(clock)
	show_time(_day.time if _day != null else 0.5)


func _process(_delta: float) -> void:
	if _day != null:
		show_time(_day.time)


## Sets every face's hands to `day_time` (DayCycle's: 0 midnight, 0.5 noon).
func show_time(day_time: float) -> void:
	if _clock != null:
		_clock.show_time(day_time)


## The minute of the day the hands show (tests read this; -1 before the first or without a clock).
func shown_minute() -> int:
	return _clock.shown_minute() if _clock != null else -1
