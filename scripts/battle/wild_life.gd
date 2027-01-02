class_name WildLife
extends Node3D
## Wild titans in the wild area: a few you can see wandering, and tall grass that rustles now and
## then with one hiding in it. At night the dust falls on one of the wanderers and it turns dark (NightDust), and some of
## those in the grass are dark; by day the dust is gone. Walking into either meets it (`met`): a wanderer turns to the tamer
## and hops, a hidden one leaps out of the grass at the tamer, then the fight starts. Riding the
## bike slips past them. Added to Story Mode's World by BattleLife for Hearthfield's wild area
## (WildLayout); another place's (PlaceArea) sets `place` and its own homes, titans, levels and grass
## before it enters the tree, on flat ground.

## The tamer walked into a wild titan: its species (a dark one's with GameTitans.DARK_MARK) and level; `surprise` when it was in the grass.
signal met(species: String, level: int, surprise: bool)

## Where wanderers make their homes (x, z): open ground off the path, clear of the water, rocks,
## logs, trees and the park's statue, shelter and other landmarks (tests/battle/test_wild_life.gd
## checks). Where they roam from there is checked as they go (clear_way).
const HOMES: Array[Vector2] = [
	Vector2(-8.5, -35.5), Vector2(6.5, -25.5), Vector2(-5.5, -49.5), Vector2(7.0, -31.5),
	Vector2(-5.0, -21.0), Vector2(-11.0, -36.5),
]
const WANDERERS: int = 3
const ROAM: float = 1.4
## A wanderer's speed (m/s) when its walk has no feet to keep pace with (a swim, a flat stand-in).
const WALK: float = 0.6
## How much faster or slower than made a walk may play, to bring its pace near WALK.
const WALK_RATES: Vector2 = Vector2(0.7, 1.6)
## How fast a wanderer turns (radians a second); with its way further off its front than
## TURN_ON_SPOT it turns where it stands, else it walks on round a curve.
const TURN_RATE: float = 3.5
const TURN_ON_SPOT: float = PI / 4.0
## A wanderer's size on the floor (m round its middle), kept clear of rocks, logs, trees, water and
## the other wanderers.
const BODY: float = 0.45
## Tries at a clear spot to walk to before it waits and tries again.
const GOAL_TRIES: int = 8
## How far (m) either side of a titan's middle the slope under it is read, to lean it with the ground.
const SLOPE_SPAN: float = 0.35
const TALL: float = 1.2
## How near (m, on the floor) starts a fight, for a tamer standing still: a moving tamer meets it
## further off by the way it needs to stop (it is startled, held still from then on, and brakes over that way).
## A hidden titan leaps out at a tamer coming near its grass, so it starts further off.
const TOUCH_WANDERER: float = 1.1
const TOUCH_GRASS: float = 2.0
## Closest (m, middle to middle on the floor) the tamer comes to a meeting titan: their bodies
## (BODY and the tamer's 0.35 m) and a little air between.
const MEET_GAP: float = 0.95
## Seconds after a fight before anything can start another.
const CALM: float = 3.0
const RUSTLE_EVERY: float = 5.0
const RUSTLE_FOR: float = 4.5
const WANDER_LEVELS: Vector2i = Vector2i(3, 5)
const GRASS_LEVELS: Vector2i = Vector2i(4, 6)
## The rustling blades: how many, how tall (m; the grass is up to 0.94 m) and how far they shake.
const BLADES: int = 7
const BLADE_TALL: float = 1.0
const SHAKE: float = 0.4
## Meeting: a wanderer turns to the tamer and hops (MEET_FOR seconds, HOP m up); one in the grass
## leaps out at the tamer (LEAP_FOR seconds, LEAP_HIGH m up at the top) to land LAND_FROM m in front
## of it, and stands there LANDED_FOR seconds. Then the fight starts. With that spot blocked it lands
## as near it as it can, round the tamer, LAND_TURNS tries a side.
const MEET_FOR: float = 0.6
const HOP: float = 0.3
const LEAP_FOR: float = 0.6
const LEAP_HIGH: float = 0.9
const LAND_FROM: float = 1.25
const LAND_TURNS: int = 6
const LANDED_FOR: float = 0.35

## Scripted runs (tests and the video tours, whose main loop is a script) meet nothing unless they
## ask to, so a walk through the wild stays a walk.
static var meet_in_scripts: bool = false

var tamer: Tamer
var titans: GameTitans
## Another place's wild area ("" for Hearthfield's, WildLayout's): its wanderers' homes, the titans
## met there, their levels (lowest, highest), its tall grass patches ([middle, size]) and where a
## titan may stand, all in the world's x and z; its ground is flat (y = 0).
var place: String = ""
var homes: Array[Vector2] = []
var pool: Array[String] = []
var levels: Vector2i = Vector2i.ZERO
## Rare titans met here now and then (the story adds them after the ending): their ids, the share of
## meetings that are one of them, and their levels (lowest, highest).
var rare: Array[String] = []
var rare_share: float = 0.0
var rare_levels: Vector2i = Vector2i.ZERO
var grass: Array[Array] = []
var bounds: Rect2 = Rect2()
var rng := RandomNumberGenerator.new()
## Each: {node, species, level, home, goal, wait, yaw, speed, rate, reach}. Only those picked by
## _spawn have a mood. Speed and rate are worked out the first time it walks.
var wanderers: Array[Dictionary] = []
var _sleep: WildSleep
## True through met when the tamer walked up to a sleeper.
var met_asleep: bool = false
var rustle: Node3D
## Seconds until the night's dust falls on a wanderer, while none of them is dark.
var _dust_wait: float = NightDust.FIRST
## The titan meeting the tamer now: {node, species, level, surprise, time, from, to}; empty when none.
var meeting: Dictionary = {}
var _rustle_left: float = 0.0
var _rustle_wait: float = 1.5
var _calm: float = CALM
var _clock: float = 0.0
## The ground bodies a wanderer's way test passes over (found in the World once it has them).
var _ground: Array[RID] = []
## Wanderers made so far, for their names (one met leaves a gap in wanderers).
var _made: int = 0


func _ready() -> void:
	name = "WildLife"
	rng.randomize()
	for i: int in WANDERERS:
		_spawn()
	rustle = _make_rustle()
	add_child(rustle)


static func ground(at: Vector2) -> Vector3:
	return Vector3(at.x, WildLayout.height(at.x, at.y), at.y)


## The ground's height under (x, z) in this wild area.
func height(x: float, z: float) -> float:
	return 0.0 if not place.is_empty() else WildLayout.height(x, z)


## The ground under (x, z) in this wild area.
func ground_at(at: Vector2) -> Vector3:
	return Vector3(at.x, height(at.x, at.y), at.y)


## The titans met here.
func titans_here() -> Array[String]:
	return pool if not pool.is_empty() else BattleRules.WILD_POOL


## A titan met here, picked at random from titans_here() (or, rare_share of the time, from rare).
func pick_species() -> String:
	if not rare.is_empty() and rng.randf() < rare_share:
		return rare[rng.randi() % rare.size()]
	var here: Array[String] = titans_here()
	return here[rng.randi() % here.size()]


## The tall grass patches here, [middle, size].
func grass_patches() -> Array[Array]:
	return grass if not place.is_empty() else WildLayout.TALL_GRASS


## A level for a titan met here: a wanderer's or one in the grass (a rare one's: rare_levels).
func level_for(in_grass: bool, species: String = "") -> int:
	if species.ends_with(GameTitans.DARK_MARK):
		return mini(level_for(in_grass, species.trim_suffix(GameTitans.DARK_MARK)) + NightDust.LEVELS_UP, BattleRules.MAX_LEVEL)
	if rare.has(species) and rare_levels != Vector2i.ZERO:
		return rng.randi_range(rare_levels.x, rare_levels.y)
	if levels != Vector2i.ZERO:
		return rng.randi_range(levels.x, levels.y)
	var span: Vector2i = GRASS_LEVELS if in_grass else WANDER_LEVELS
	return rng.randi_range(span.x, span.y)


func _spawn() -> void:
	var taken: Array = wanderers.map(func(w: Dictionary) -> Vector2: return w["home"])
	var free: Array[Vector2] = []
	for home: Vector2 in (homes if not homes.is_empty() else HOMES):
		var far: bool = tamer == null or Vector2(tamer.global_position.x, tamer.global_position.z).distance_to(home) > 8.0
		if far and not taken.has(home):
			free.append(home)
	if free.is_empty():
		return
	var at: Vector2 = free[rng.randi() % free.size()]
	var species: String = pick_species()
	var w: Dictionary = place_wanderer(species, at)
	w["mood"] = WildMood.new(titans.get_titan(species))


## A wanderer of `species` living at `home` (x, z), standing there now: its entry in wanderers.
func place_wanderer(species: String, home: Vector2, level: int = 0, tall: float = TALL) -> Dictionary:
	var figure: TitanFigure = TitanFigure.make(titans.get_titan(species), tall)
	figure.name = "Wild%d" % _made
	_made += 1
	figure.face_camera()
	figure.stand_on_ground(false)
	add_child(figure)
	_light(figure)
	var w: Dictionary = {
		"node": figure, "species": species,
		"level": level if level > 0 else level_for(false, species),
		"home": home, "goal": home, "wait": rng.randf_range(0.5, 2.5), "yaw": rng.randf() * TAU,
		"speed": -1.0, "rate": 1.0, "reach": TOUCH_WANDERER * maxf(tall / TALL, 1.0),
	}
	wanderers.append(w)
	_stand(w, home)
	return w


## The World's day (null: none, as in a test of its own).
func _day() -> DayCycle:
	return tamer.get_parent().get_node_or_null("DayCycle") as DayCycle if tamer != null and tamer.get_parent() != null else null


## Night enough for the dark titans. (In a room the light is a day's: nobody is in the wild then.)
func is_dark_out() -> bool:
	var day: DayCycle = _day()
	return day != null and day.night() >= NightDust.FROM


static func is_dark(w: Dictionary) -> bool:
	return str(w["species"]).ends_with(GameTitans.DARK_MARK)


## At night one wanderer is always a dark one: the dust falls on it a moment after nightfall, and on another a while after
## the last one was met. At daybreak it blows off again.
func _dust(delta: float) -> void:
	if tamer == null or tamer.indoors or not meeting.is_empty():
		return
	var dark: Array[Dictionary] = []
	dark.assign(wanderers.filter(is_dark))
	if not is_dark_out():
		_dust_wait = NightDust.FIRST
		for w: Dictionary in dark:
			w["level"] = maxi(1, int(w["level"]) - NightDust.LEVELS_UP)
			_turn_into(w, str(w["species"]).trim_suffix(GameTitans.DARK_MARK))
		return
	if not dark.is_empty():
		_dust_wait = NightDust.NEXT
		return
	_dust_wait -= delta
	if _dust_wait > 0.0 or wanderers.is_empty():
		return
	# (Any but one that was put here, as a place's guardian: that one stays as it is.)
	var here: Array[Dictionary] = []
	here.assign(wanderers.filter(func(w: Dictionary) -> bool: return titans_here().has(w["species"]) or rare.has(w["species"])))
	if here.is_empty():
		return
	var chosen: Dictionary = here[rng.randi() % here.size()]
	chosen["level"] = mini(int(chosen["level"]) + NightDust.LEVELS_UP, BattleRules.MAX_LEVEL)
	_turn_into(chosen, str(chosen["species"]) + GameTitans.DARK_MARK)


## Wanderer `w` is `species` from now on, where it stands, in a cloud of dust.
func _turn_into(w: Dictionary, species: String) -> void:
	var old: TitanFigure = w["node"]
	var figure: TitanFigure = TitanFigure.make(titans.get_titan(species), TALL)
	var own_name: StringName = old.name
	remove_child(old)
	old.queue_free()
	figure.name = own_name
	figure.face_camera()
	figure.stand_on_ground(false)
	add_child(figure)
	_light(figure)
	w["node"] = figure
	w["species"] = species
	w["speed"] = -1.0
	var mood: WildMood = w.get("mood")
	if mood != null and mood.asleep:
		WildSleep.rest(figure, true)
	_stand(w, Vector2(old.position.x, old.position.z))
	DustCloud.burst(self, figure.position, TALL)


## The hour's light on a titan that has just come (DayCycle; a kind not here before would stand in noon's light at night).
func _light(figure: TitanFigure) -> void:
	var day: DayCycle = _day()
	if day != null:
		day.light_newcomer(figure)


## Leaves of the tall grass shaking where a titan hides: blades rooted in the ground, each on a
## pivot at its foot.
func _make_rustle() -> Node3D:
	var node := Node3D.new()
	node.name = "Rustle"
	var leaf := StandardMaterial3D.new()
	leaf.albedo_color = Color(0.97, 0.95, 0.42)
	leaf.emission_enabled = true
	leaf.emission = Color(0.4, 0.36, 0.06)
	leaf.roughness = 1.0
	for i: int in BLADES:
		var pivot := Node3D.new()
		pivot.name = "Blade%d" % i
		var blade := MeshInstance3D.new()
		var cone := CylinderMesh.new()
		cone.top_radius = 0.0
		cone.bottom_radius = 0.09
		cone.height = BLADE_TALL * (0.8 + 0.2 * sin(i * 2.1))
		cone.radial_segments = 4
		cone.rings = 1
		blade.mesh = cone
		blade.material_override = leaf
		blade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		blade.position.y = cone.height / 2.0
		pivot.add_child(blade)
		node.add_child(pivot)
	node.visible = false
	return node


func rustling() -> bool:
	return rustle.visible


## Starts a rustle in one of the tall grass patches now.
func start_rustle() -> void:
	var patches: Array[Array] = grass_patches()
	var patch: Array = patches[rng.randi() % patches.size()]
	var middle: Vector2 = patch[0]
	var half: Vector2 = (patch[1] as Vector2) / 2.0 - Vector2(0.8, 0.8)
	rustle_at(middle + Vector2(rng.randf_range(-half.x, half.x), rng.randf_range(-half.y, half.y)))


## Starts a rustle at (x, z) now, its blades standing on the ground there.
func rustle_at(at: Vector2) -> void:
	rustle.position = ground_at(at)
	for i: int in rustle.get_child_count():
		var pivot: Node3D = rustle.get_child(i) as Node3D
		var spot := Vector2(cos(i * 0.9), sin(i * 0.9)) * (0.2 + 0.25 * float(i % 3))
		pivot.position = Vector3(spot.x, height(at.x + spot.x, at.y + spot.y) - rustle.position.y, spot.y)
		pivot.rotation = Vector3.ZERO
	rustle.visible = true
	_rustle_left = RUSTLE_FOR


## Never while the screen is dark: Story Mode is there long before it is seen (StoryScreen.get_ready_to_show).
func _can_meet() -> bool:
	if GameRouter.of(self).is_busy():
		return false
	if tamer == null or tamer.held or tamer.indoors or tamer.is_riding() or _calm > 0.0 or not meeting.is_empty():
		return false
	return meet_in_scripts or Engine.get_main_loop().get_script() == null


## True when the tamer is within `reach` of `at` (on the floor), or will be by the time it stops:
## held from now and startled, it brakes to a stop over its speed / Tamer.STARTLE_BRAKE.
func _near(at: Vector3, reach: float) -> bool:
	var feet: Vector3 = tamer.global_position
	var gap := Vector2(at.x - feet.x, at.z - feet.z)
	var moving := Vector2(tamer.velocity.x, tamer.velocity.z)
	var closing: float = maxf(0.0, moving.dot(gap.normalized())) if gap.length() > 0.01 else 0.0
	return gap.length() <= reach + closing / Tamer.STARTLE_BRAKE


func _feet() -> Vector2:
	return Vector2(tamer.global_position.x, tamer.global_position.z)


func _physics_process(delta: float) -> void:
	_clock += delta
	_calm = maxf(0.0, _calm - delta) if tamer != null and not tamer.held and not GameRouter.of(self).is_busy() else _calm
	_wander(delta)
	_dust(delta)
	_grass(delta)
	if not meeting.is_empty():
		_meet(delta)
		return
	if not _can_meet():
		return
	for i: int in wanderers.size():
		var w: Dictionary = wanderers[i]
		if _near((w["node"] as Node3D).position, w["reach"]):
			wanderers.remove_at(i)
			_start_meeting(w, false)
			return
	if rustle.visible and _near(rustle.position, TOUCH_GRASS):
		var species: String = pick_species()
		if is_dark_out() and rng.randf() < NightDust.SHARE:
			species += GameTitans.DARK_MARK
		var figure: TitanFigure = TitanFigure.make(titans.get_titan(species), TALL)
		figure.name = "Leaper"
		figure.face_camera()
		figure.stand_on_ground(false)
		add_child(figure)
		_light(figure)
		var w: Dictionary = {
			"node": figure, "species": species, "level": level_for(true, species),
			"yaw": 0.0, "speed": -1.0, "rate": 1.0,
		}
		_stand(w, Vector2(rustle.position.x, rustle.position.z))
		_start_meeting(w, true)


## The tamer stops; the titan `w` (a wanderer, or one just come out of the grass) turns to it.
## Wanderers whose way now crosses the meeting, or the held tamer, stop where they are.
func _start_meeting(w: Dictionary, surprise: bool) -> void:
	tamer.held = true
	tamer.held_push = Vector2.ZERO
	var node: TitanFigure = w["node"]
	var mood: WildMood = w.get("mood")
	met_asleep = mood != null and mood.asleep
	if met_asleep:
		WildSleep.rest(node, false)
	tamer.act(Tamer.STARTLE)
	tamer.turn_to(node.global_position)
	node.walk(false)
	var from := Vector2(node.position.x, node.position.z)
	meeting = {
		"node": node, "species": w["species"], "level": w["level"], "surprise": surprise, "time": 0.0,
		"from": from, "to": _landing(from, w) if surprise else from, "yaw": float(w["yaw"]),
	}
	for other: Dictionary in wanderers:
		var here := Vector2((other["node"] as Node3D).position.x, (other["node"] as Node3D).position.z)
		var near: PackedVector2Array = Geometry2D.get_closest_points_between_segments(
			here, other["goal"], meeting["from"], meeting["to"])
		var by_tamer: Vector2 = Geometry2D.get_closest_point_to_segment(_feet(), here, other["goal"])
		if near[0].distance_to(near[1]) < BODY * 2.0 + 0.3 or by_tamer.distance_to(_feet()) < MEET_GAP + 0.3:
			other["goal"] = here
			other["wait"] = maxf(float(other["wait"]), LEAP_FOR + LANDED_FOR if surprise else MEET_FOR)


## Where a titan leaping out of the grass at `from` lands: LAND_FROM in front of the tamer, on the
## titan's side of it; blocked there, the nearest clear spot round the tamer (by its way, then by the
## spot alone: it leaps over the grass), never one it would leap through the tamer to reach; none
## clear, where it is when that is clear of the tamer.
func _landing(from: Vector2, w: Dictionary) -> Vector2:
	var toward: Vector2 = from - _feet()
	var side: float = toward.angle() if toward.length() > 0.01 else 0.0
	var spots: Array[Vector2] = []
	for i: int in LAND_TURNS * 2 + 1:
		var turn: float = PI * ceilf(i / 2.0) / LAND_TURNS * (1.0 if i % 2 == 1 else -1.0)
		spots.append(_feet() + Vector2.from_angle(side + turn) * LAND_FROM)
	for spot: Vector2 in spots:
		if not _leaps_through_tamer(from, spot) and clear_way(from, spot, w):
			return spot
	for spot: Vector2 in spots:
		if not _leaps_through_tamer(from, spot) and clear_way(spot, spot, w):
			return spot
	if from.distance_to(_feet()) >= MEET_GAP:
		return from
	return spots[0]


## True when a leap from `from` to `to` passes nearer the tamer than MEET_GAP (or than it starts,
## for a titan already that near).
func _leaps_through_tamer(from: Vector2, to: Vector2) -> bool:
	var feet: Vector2 = _feet()
	var nearest: Vector2 = Geometry2D.get_closest_point_to_segment(feet, from, to)
	return nearest.distance_to(feet) < minf(MEET_GAP, from.distance_to(feet)) - 0.01


## The meeting plays out, then the fight starts (the titan goes: the fight shows its own).
func _meet(delta: float) -> void:
	var node: TitanFigure = meeting["node"]
	var t: float = float(meeting["time"]) + delta
	meeting["time"] = t
	var from: Vector2 = meeting["from"]
	var to: Vector2 = meeting["to"]
	var facing: float = _yaw_to(to, _feet())
	meeting["yaw"] = _turn(float(meeting["yaw"]), facing, TURN_RATE * 3.0 * delta)
	_keep_clear(to)
	_keep_clear(Vector2(node.position.x, node.position.z))
	var up: float
	var at: Vector2
	var length: float
	var give: float
	if bool(meeting["surprise"]):
		length = LEAP_FOR + LANDED_FOR
		var share: float = clampf(t / LEAP_FOR, 0.0, 1.0)
		at = from.lerp(to, share)
		up = 4.0 * LEAP_HIGH * share * (1.0 - share)
		give = TitanBounce.landing((t - LEAP_FOR) / TitanBounce.LAND_TIME) - 0.6 * sin(share * PI)
		_burst(share)
	else:
		length = MEET_FOR
		at = from
		var share: float = clampf(t / MEET_FOR, 0.0, 1.0)
		up = HOP * maxf(0.0, sin(clampf((share - 0.4) / 0.6, 0.0, 1.0) * PI))
		# Down first, then up.
		give = smoothstep(0.05, 0.3, share) * (1.0 - smoothstep(0.38, 0.5, share)) - 0.5 * sin(clampf((share - 0.45) / 0.55, 0.0, 1.0) * PI)
	_stand({"node": node, "yaw": meeting["yaw"]}, at, up)
	node.squash(give)
	if t < length:
		return
	var species: String = meeting["species"]
	var level: int = meeting["level"]
	var surprise: bool = meeting["surprise"]
	meeting = {}
	remove_child(node)
	node.queue_free()
	if surprise:
		rustle.visible = false
		_rustle_wait = RUSTLE_EVERY
	_calm = CALM
	tamer.held = false
	met.emit(species, level, surprise)
	met_asleep = false


## The held tamer, still braking, never comes nearer than MEET_GAP to `titan` (x, z): what of its
## speed would carry it closer within a frame goes. It is never pushed back: a titan already nearer
## when the meeting starts (one that wandered up to a tamer standing still) stays that near.
func _keep_clear(titan: Vector2) -> void:
	var gap: Vector2 = titan - _feet()
	if gap.length() < 0.01:
		return
	var toward: Vector2 = gap.normalized()
	var closing: float = Vector2(tamer.velocity.x, tamer.velocity.z).dot(toward)
	var most: float = maxf(0.0, gap.length() - MEET_GAP) * Engine.physics_ticks_per_second
	if closing > most:
		tamer.velocity -= Vector3(toward.x, 0.0, toward.y) * (closing - most)


## The grass bursts open as the titan leaps out (`share` of the leap done).
func _burst(share: float) -> void:
	for i: int in rustle.get_child_count():
		var pivot: Node3D = rustle.get_child(i) as Node3D
		var out := Vector2(pivot.position.x, pivot.position.z).normalized()
		var lean: float = 1.2 * sin(minf(share * 2.0, 1.0) * PI / 2.0)
		pivot.rotation = Vector3(out.y * lean, 0.0, -out.x * lean)
	rustle.visible = share < 0.85


func _remove(index: int) -> void:
	var node: Node = wanderers[index]["node"]
	remove_child(node)
	node.queue_free()
	wanderers.remove_at(index)


## Nothing starts a fight for a moment (asked again and again while a quest's puzzle is under way).
func keep_calm() -> void:
	_calm = maxf(_calm, 0.5)


## After a fight: a new wanderer somewhere away from the tamer, and a moment's calm.
func refill() -> void:
	_calm = CALM
	while wanderers.size() < WANDERERS:
		var before: int = wanderers.size()
		_spawn()
		if wanderers.size() == before:
			break


func _wander(delta: float) -> void:
	var day: DayCycle = _day()
	var naps: int = 0
	for w: Dictionary in wanderers:
		var node: TitanFigure = w["node"]
		var here := Vector2(node.position.x, node.position.z)
		var mood: WildMood = w.get("mood")
		var pace: float = 1.0
		if mood != null:
			mood.step(self, w, here, day)
			if mood.asleep:
				if _sleep == null:
					_sleep = WildSleep.make()
					add_child(_sleep)
				_sleep.put(naps, node)
				naps += 1
				continue
			if mood.reacting and mood.kind == WildMood.Kind.SHY:
				pace = WildMood.TROT
		var goal: Vector2 = w["goal"]
		if here.distance_to(goal) < 0.05:
			if node.walking:
				node.walk(false)
			w["wait"] = float(w["wait"]) - delta
			if float(w["wait"]) <= 0.0:
				w["wait"] = rng.randf_range(1.0, 3.5)
				w["goal"] = _pick_goal(w)
			continue
		if float(w["speed"]) < 0.0:
			_set_pace(w)
			if float(w["speed"]) < 0.0:
				continue
		w["yaw"] = _turn(float(w["yaw"]), _yaw_to(here, goal), TURN_RATE * pace * delta)
		var off: float = absf(angle_difference(float(w["yaw"]), _yaw_to(here, goal)))
		if off >= TURN_ON_SPOT or (mood != null and mood.reacting and off > 0.01):
			# Turn on idle. For the few steps towards or away from the tamer it turns all the way first.
			if node.walking:
				node.walk(false)
			_stand(w, here)
			continue
		if not node.walking:
			node.walk(true, float(w["rate"]) * pace)
		# Along its front, so a turn while it walks is a curve and its feet always carry it forward.
		var step: float = float(w["speed"]) * pace * delta
		var yaw: float = w["yaw"]
		var next: Vector2 = goal if here.distance_to(goal) <= step else here + Vector2(sin(yaw), cos(yaw)) * step
		_stand(w, next)
	if _sleep != null:
		_sleep.multimesh.visible_instance_count = naps
		_sleep.visible = naps > 0


## How fast `w` walks and how fast its walk plays: its feet's pace, the walk sped up or slowed
## (within WALK_RATES) towards WALK, so the feet never slide.
## Left unset (-1) outside the tree, where the pace cannot be read yet.
func _set_pace(w: Dictionary) -> void:
	var node: TitanFigure = w["node"]
	if not node.is_inside_tree():
		return
	var pace: float = node.walk_pace()
	if pace <= 0.0:
		w["speed"] = WALK
		w["rate"] = 1.0
		return
	w["rate"] = clampf(WALK / pace, WALK_RATES.x, WALK_RATES.y)
	w["speed"] = pace * float(w["rate"])


## A spot near `w`'s home it can walk to in a straight line, clear of everything; its own spot if
## none of GOAL_TRIES is.
func _pick_goal(w: Dictionary) -> Vector2:
	var node: Node3D = w["node"]
	var here := Vector2(node.position.x, node.position.z)
	for i: int in GOAL_TRIES:
		var goal: Vector2 = (w["home"] as Vector2) + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.4, ROAM)
		if clear_way(here, goal, w):
			return goal
	return here


## True when a titan BODY wide can walk from `from` to `to` (x, z) without touching anything that
## blocks the tamer (rocks, logs, trees, water, hedges), and clear of the other wanderers and of a
## titan meeting the tamer.
func clear_way(from: Vector2, to: Vector2, own: Dictionary = {}) -> bool:
	if place.is_empty() and not WildLayout.inside(to, BODY):
		return false
	if not place.is_empty() and not bounds.grow(-BODY).has_point(to):
		return false
	for w: Dictionary in wanderers:
		if is_same(w, own):
			continue
		# Its way against the other's, from where it stands to its goal (one spot when it waits).
		var other: Node3D = w["node"]
		var near: PackedVector2Array = Geometry2D.get_closest_points_between_segments(
			from, to, Vector2(other.position.x, other.position.z), w["goal"])
		if near[0].distance_to(near[1]) < BODY * 2.0 + 0.3:
			return false
	# The titan meeting the tamer (out of wanderers): where it stands and, leaping, where it lands.
	if not meeting.is_empty() and not is_same(meeting["node"], own.get("node")):
		var near: PackedVector2Array = Geometry2D.get_closest_points_between_segments(
			from, to, meeting["from"], meeting["to"])
		if near[0].distance_to(near[1]) < BODY * 2.0 + 0.3:
			return false
	if not is_inside_tree():
		return true
	var query := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = BODY
	query.shape = ball
	# Just above the ground, so the ground itself is passed over (it is left out below too).
	query.transform = Transform3D(Basis.IDENTITY, ground_at(from) + Vector3(0.0, BODY + 0.12, 0.0))
	query.motion = ground_at(to) - ground_at(from)
	query.exclude = _ground_bodies()
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	if not space.intersect_shape(query, 1).is_empty():
		return false
	var safe: PackedFloat32Array = space.cast_motion(query)
	return safe.size() == 2 and safe[0] >= 1.0


## The ground's bodies (the town's and the wild area's) and the tamer: what a way test ignores.
func _ground_bodies() -> Array[RID]:
	if _ground.is_empty():
		var world: Node = get_parent() if get_parent() != null else self
		for found: Node in world.find_children("*", "StaticBody3D", true, false):
			if found is WildGround or found.name == "Ground":
				_ground.append((found as CollisionObject3D).get_rid())
	var out: Array[RID] = _ground.duplicate()
	if tamer != null:
		out.append(tamer.get_rid())
	return out


## Puts `w`'s titan at (x, z), `up` m above the ground, facing its yaw and leaning with the slope
## under it so its feet stand on the ground.
func _stand(w: Dictionary, at: Vector2, up: float = 0.0) -> void:
	var node: TitanFigure = w["node"]
	var yaw: float = float(w["yaw"])
	var e: float = SLOPE_SPAN
	var slope := Vector3(
		height(at.x - e, at.y) - height(at.x + e, at.y), 2.0 * e,
		height(at.x, at.y - e) - height(at.x, at.y + e)).normalized()
	var ahead := Vector3(sin(yaw), 0.0, cos(yaw))
	var side: Vector3 = slope.cross(ahead).normalized()
	var ground: Vector3 = ground_at(at)
	node.transform = Transform3D(Basis(side, slope, side.cross(slope)), ground + Vector3(0.0, up, 0.0))
	# The dark patch under it stays on the ground while it leaps (the same height again changes nothing).
	node.ground_y = node.global_position.y - up


## The yaw that faces from `from` to `to` (a titan's front is +z).
static func _yaw_to(from: Vector2, to: Vector2) -> float:
	return atan2(to.x - from.x, to.y - from.y)


## `yaw` turned towards `want` by at most `most` radians, the short way round.
static func _turn(yaw: float, want: float, most: float) -> float:
	var off: float = angle_difference(yaw, want)
	return wrapf(yaw + clampf(off, -most, most), -PI, PI)


func _grass(delta: float) -> void:
	if not meeting.is_empty() and bool(meeting["surprise"]):
		return
	if rustle.visible:
		_rustle_left -= delta
		for i: int in rustle.get_child_count():
			var shake: float = SHAKE * sin(_clock * 13.0 + i * 1.7) * (0.6 + 0.4 * absf(sin(_clock * 3.1)))
			(rustle.get_child(i) as Node3D).rotation = Vector3(shake * 0.6, 0.0, shake)
		if _rustle_left <= 0.0:
			rustle.visible = false
			_rustle_wait = RUSTLE_EVERY
		return
	_rustle_wait -= delta
	if _rustle_wait <= 0.0:
		start_rustle()
