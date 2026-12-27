class_name WildLayout
extends RefCounted
## Where everything in the wild area stands, in metres (the same axes as TownLayout: -z north). The
## wild area lies north of the town, behind the gate, in the same scene: walking through the open
## gate takes the tamer straight in, with no loading and no fade. Its ground rolls gently (height()),
## a dirt path winds from the gate round a pond, tall grass grows in patches beside the path, a
## river runs in from the forest beyond the west hedge and under a wooden bridge on the path into
## the pond, and a hedge on both sides and a rock cliff in the north keep the tamer inside. Past the
## hedges the forest starts: near trees and undergrowth, then a darker band of treetops further back.
## The scene builder, WildGround, WildCover, PropRows and the tests all read these numbers.

## The walkable area: between the side hedges and from the town's north hedge to the cliff.
const SIDE: float = TownLayout.HALF
const SOUTH: float = -TownLayout.HALF
const NORTH: float = -55.0
## The rolling ground's mesh: this far out on both sides and north to here (past what the camera sees).
const GROUND_HALF_WIDTH: float = 46.0
const GROUND_NORTH: float = -86.0
## One ground vertex every this many metres (the collision uses the same triangles).
const GROUND_STEP: float = 1.0
## How high the hills rise (metres, either way) where they are not flattened.
const HILL_HEIGHT: float = 0.9
## The plateau above the cliff, and where the ground climbs to it.
const CLIFF_TOP: float = 3.4
const CLIFF_FOOT: float = NORTH - 0.5
const CLIFF_CREST: float = NORTH - 3.0

## The pond: its middle, the water's edge (radius) and the water's height. The shore dips under the
## water; the tamer is stopped POND_BLOCK from the middle, at the water's edge.
const POND_MIDDLE: Vector3 = Vector3(7.0, 0.0, -38.0)
const POND_RADIUS: float = 4.2
const WATER_LEVEL: float = -0.25
const POND_BED: float = -0.9
const POND_BLOCK: float = POND_RADIUS - 0.35

## The dirt path from the gate: its middle line (x, z) and width. It runs north, winds round the
## west and north of the pond, back down its east side and joins itself again near the gate.
## Wide enough for the bike.
const PATH_WIDTH: float = 2.6
const PATH: Array[Vector2] = [
	Vector2(0.0, -18.0), Vector2(0.0, -23.0), Vector2(-2.5, -28.0), Vector2(-3.8, -33.0), Vector2(-1.2, -41.0),
	Vector2(2.5, -45.0), Vector2(8.0, -46.5), Vector2(12.5, -43.0), Vector2(13.5, -37.0), Vector2(11.5, -31.5),
	Vector2(6.5, -29.0), Vector2(1.5, -27.0), Vector2(-2.5, -28.0),
]

## The river: its middle line (x, z), from past the ground's west edge (the camera never sees that
## far) through the forest, under the west hedge, under the bridge and into the pond. Drawn and
## carved along a smooth curve through these points (river_line()). The points either side of the
## bridge lie on one straight line across the path, but the curve's tangents come from their
## neighbours too, so it bows a little: it passes about 0.2 m from BRIDGE_MIDDLE, about 2 degrees off
## square to the bridge. test_river keeps it within 0.3 m and about 6 degrees: retune RIVER or the
## bridge and that test says if the crossing has gone skew.
const RIVER: Array[Vector2] = [
	Vector2(-52.0, -44.5), Vector2(-40.0, -44.6), Vector2(-27.0, -44.0), Vector2(-21.0, -43.6),
	Vector2(-16.0, -42.6), Vector2(-11.4, -40.2), Vector2(-6.59, -38.33), Vector2(1.3, -35.76),
	Vector2(5.0, -37.6),
]
## The river's shape across, measured from its middle line: the bed is flat to RIVER_BED_HALF, the
## banks rise from there to RIVER_OUTER, where they meet the ground beside it. The water's edge is
## half way up (RIVER_HALF): the bed lies RIVER_DEPTH below the water, the bank top RIVER_BANK above.
const RIVER_BED_HALF: float = 0.3
const RIVER_OUTER: float = 2.7
const RIVER_DEPTH: float = 0.45
const RIVER_BANK: float = 0.45
const RIVER_HALF: float = (RIVER_BED_HALF + RIVER_OUTER) / 2.0
## Past the bank the ground eases from the bank's top back to its own hills over this far.
const RIVER_FLOOD: float = 3.0
## The water falls this much from the river's west end to the pond (where it is WATER_LEVEL).
const RIVER_DROP: float = 0.25
## The smooth middle line has a point about every this many metres.
const RIVER_STEP: float = 1.0
## The tamer is stopped RIVER_BLOCK from the middle line: at the water's edge (like POND_BLOCK).
const RIVER_BLOCK: float = RIVER_HALF - 0.35
## The west hedge's ends stand this far past the river's water's edge (its leaves never touch the water).
const HEDGE_DRY: float = 0.15

## The wooden bridge that carries the path over the river: its middle (on the path, where the river
## crosses it), its length along the path, the walkable width between its rails and how high its
## deck arches in the middle. Its ends lie on the ground (flattened to the bank's top round it).
const BRIDGE_MIDDLE: Vector2 = Vector2(-2.5, -37.0)
const BRIDGE_LENGTH: float = 8.0
const BRIDGE_WIDTH: float = 3.0
const BRIDGE_RISE: float = 0.45
## The rails' blocking walls: this thick, standing on either side of the deck.
const BRIDGE_RAIL: float = 0.24
## Round the bridge the ground lies level at its ends' height for this far out, then eases back.
const BRIDGE_PAD: float = 0.8
const BRIDGE_PAD_EASE: float = 2.5

## The star gate (StarGate: opened by the story's ending) stands before the cliff in the north-west; the middle of its
## round floor, the height the ground lies level at there, how far out, and how far it eases back to the hills.
const STAR_GATE_FLOOR: Vector2 = Vector2(-9.5, -51.45)
const STAR_GATE_LEVEL: float = 0.1
const STAR_GATE_PAD: float = 3.0
const STAR_GATE_EASE: float = 1.8

## Tall grass patches: [middle (x, z), size (x, z)].
const TALL_GRASS: Array[Array] = [
	[Vector2(-10.0, -29.0), Vector2(7.0, 6.0)],
	[Vector2(-9.5, -47.0), Vector2(6.0, 5.0)],
	[Vector2(14.0, -24.5), Vector2(5.0, 5.0)],
	[Vector2(3.5, -51.0), Vector2(8.0, 3.5)],
]

## Big trees just inside the edges (they block the way and fade like the town's): [x, z].
const TREES: Array[Vector2] = [
	Vector2(-15.0, -22.0), Vector2(-15.5, -38.0), Vector2(15.0, -47.5), Vector2(-13.5, -52.0), Vector2(16.5, -35.5),
	Vector2(5.5, -22.5),
]
## The forest round the outside (scenery only, never walked to): [x, z].
const FOREST: Array[Vector2] = [
	Vector2(-22.0, -21.0), Vector2(-25.0, -27.0), Vector2(-21.5, -33.0), Vector2(-26.0, -39.0), Vector2(-23.5, -48.5),
	Vector2(-25.5, -51.0), Vector2(-29.0, -24.0), Vector2(-30.0, -36.0), Vector2(-30.0, -49.5),
	Vector2(22.0, -20.5), Vector2(25.5, -26.0), Vector2(21.5, -31.5), Vector2(26.0, -37.5), Vector2(22.5, -43.0),
	Vector2(25.0, -49.5), Vector2(29.5, -30.0), Vector2(30.0, -43.0), Vector2(29.0, -54.0),
	Vector2(-17.0, -60.5), Vector2(-11.0, -62.0), Vector2(-5.0, -60.0), Vector2(1.0, -61.5), Vector2(7.0, -60.5),
	Vector2(13.0, -62.0), Vector2(19.0, -60.0), Vector2(-21.0, -64.0), Vector2(-8.0, -66.0), Vector2(4.0, -66.5),
	Vector2(16.0, -66.0), Vector2(24.0, -63.0), Vector2(-14.0, -69.0), Vector2(10.0, -70.0),
]
## A big tree's blocking circle (like TownLayout.TREE_RADIUS).
const TREE_RADIUS: float = TownLayout.TREE_RADIUS

## The rock cliff along the north edge: pieces CLIFF_LENGTH long, side by side. Each piece's front
## stands on NORTH or a little behind it; the cliff blocks a box from there north. It runs the whole width of the ground
## (GROUND_HALF_WIDTH), past the side hedges, so the climb to the plateau never shows as a bare slope
## behind the forest.
const CLIFF_LENGTH: float = 6.0
const CLIFF_PIECES: int = 16
## A cliff piece's depth (its front about on NORTH, its back under the plateau).
const CLIFF_DEPTH: float = 3.0

## The small props (scripts/story/blender/build_wild_props.py): [model, (x, z), turned (degrees),
## size]. Their height comes from the ground (height()).
const PROPS: Array[Array] = [
	["rock-big", Vector2(-7.0, -33.8), 20.0, 1.0],
	["rock-big", Vector2(6.5, -54.0), 140.0, 0.85],
	["rock-big", Vector2(-13.5, -36.5), 75.0, 1.15],
	["rock-big", Vector2(16.0, -40.0), 210.0, 0.9],
	["rock-small", Vector2(-5.0, -24.0), 0.0, 1.0],
	["rock-small", Vector2(2.0, -31.8), 110.0, 1.2],
	["rock-small", Vector2(11.8, -35.2), 50.0, 0.9],
	["rock-small", Vector2(-4.0, -43.0), 200.0, 1.0],
	["rock-small", Vector2(-7.0, -51.0), 300.0, 1.1],
	["rock-small", Vector2(9.0, -24.0), 30.0, 1.3],
	["log", Vector2(-8.0, -21.5), 80.0, 1.0],
	["log", Vector2(-3.5, -53.0), 175.0, 1.0],
	["log", Vector2(15.5, -29.0), 15.0, 0.9],
	["flowers", Vector2(-6.0, -31.0), 0.0, 1.0],
	["flowers", Vector2(4.0, -42.5), 60.0, 1.0],
	["flowers", Vector2(-12.0, -35.0), 120.0, 1.2],
	["flowers", Vector2(9.0, -27.0), 200.0, 0.9],
	["flowers", Vector2(-1.0, -48.5), 260.0, 1.1],
	["flowers", Vector2(15.0, -51.5), 30.0, 1.0],
	["flowers", Vector2(-14.5, -47.5), 80.0, 1.0],
	["reeds", Vector2(2.6, -39.0), 0.0, 1.0],
	["reeds", Vector2(10.4, -35.5), 140.0, 0.9],
	["reeds", Vector2(5.0, -34.2), 250.0, 1.1],
	["reeds", Vector2(9.5, -41.6), 70.0, 1.0],
]
## The box each model blocks, unturned and at size 1: [size (x, height, z), its middle from the
## model's foot]. Flowers and reeds block nothing (the tamer walks through them; the reeds stand
## at the water's edge, behind the pond's own block).
const PROP_BLOCKS: Dictionary[String, Array] = {
	"rock-big": [Vector3(1.8, 1.3, 1.5), Vector3(0.0, 0.65, 0.0)],
	"rock-small": [Vector3(0.8, 0.5, 0.7), Vector3(0.0, 0.25, 0.0)],
	"log": [Vector3(2.6, 0.6, 0.6), Vector3(0.0, 0.3, 0.0)],
}
## Every model in assets/story/wild/ (the cliff is placed in a row, the bridge, bank stones, river
## reeds, undergrowth and the far treeline by their own spots, not from PROPS).
const MODELS: Array[String] = [
	"rock-big", "rock-small", "log", "flowers", "reeds", "cliff", "bridge", "bank-stones", "undergrowth",
	"treeline", "mile-post", "bbq-grill", "bluebird-box", "canoe", "wheelbarrow-soil", "sign-post",
]
## Whisper Meadow's own props (build_hearth_props.py), as
## PROPS: the trail's mile post, the shelter's grill, bluebird boxes, the canoe on the lake shore, the
## dig's wheelbarrow and sign. (The deer move: HearthLife's. The shelter, its tables, the dock, the lookout
## and the dig with its sieve table and bones are landmarks of their own, not props.)
const PARK_PROPS: Array[Array] = [
	["mile-post", Vector2(1.9, -20.5), 0.0, 1.0],
	["bbq-grill", Vector2(12.2, -20.6), 0.0, 1.0],
	["bluebird-box", Vector2(-6.0, -22.0), 0.0, 1.0],
	["bluebird-box", Vector2(13.0, -28.5), 300.0, 1.0],
	["bluebird-box", Vector2(-1.5, -50.5), 20.0, 1.0],
	["canoe", Vector2(9.8, -33.2), 90.0, 1.0],
	["wheelbarrow-soil", Vector2(14.6, -53.6), 200.0, 1.0],
	["sign-post", Vector2(7.2, -47.6), 0.0, 1.0],
]
## Their blocking boxes, as PROP_BLOCKS (blocks_of() reads both).
const PARK_BLOCKS: Dictionary[String, Array] = {
	"mile-post": [Vector3(0.26, 1.2, 0.26), Vector3(0.0, 0.6, 0.0)],
	"bbq-grill": [Vector3(0.62, 1.2, 0.5), Vector3(0.0, 0.6, 0.0)],
	"bluebird-box": [Vector3(0.2, 1.5, 0.2), Vector3(0.0, 0.75, 0.0)],
	"canoe": [Vector3(3.2, 0.5, 0.78), Vector3(0.0, 0.25, 0.0)],
	"wheelbarrow-soil": [Vector3(1.4, 0.7, 0.6), Vector3(0.04, 0.35, 0.0)],
	"sign-post": [Vector3(1.14, 1.7, 0.3), Vector3(0.0, 0.85, 0.0)],
}
## Models made to stand on the river's banks; every other prop keeps off them (RIVER_OUTER).
const BANK_MODELS: Array[String] = ["reeds", "bank-stones", "bridge"]
## How far round a prop's foot it reaches on the ground (metres at size 1), for keeping props off the
## river's banks; a blocking prop's reach is its box's half diagonal instead.
const PROP_REACH: Dictionary[String, float] = {"flowers": 0.5, "reeds": 0.45, "bank-stones": 0.55, "undergrowth": 0.8, "treeline": 4.5}

## The river's banks: reeds and bank stones every RIVER_PROP_STEP metres along the river, sides in
## turn, just above the water's edge; none near the bridge, the hedge or in the pond.
const RIVER_PROP_STEP: float = 2.6
## The forest edge past the hedges: near trees every FOREST_NEAR_STEP metres along each hedge,
## undergrowth in a row along them (UNDERGROWTH_STEP apart) and along the cliff top, and further back a darker band of
## treetops (treeline pieces TREELINE_STEP apart) down both sides and across the north.
const FOREST_NEAR_STEP: float = 3.4
## The near trees and undergrowth start this far north of the town's hedge: right behind the gate
## the camera (pulled back on the bike) also sees the whole town, the busiest view for the iPad.
const FOREST_EDGE_FROM: float = 4.5
const UNDERGROWTH_STEP: float = 2.3
const TREELINE_STEP: float = 8.0
const TREELINE_SIDE: float = 32.5
const TREELINE_NORTH: float = -76.0
## How far the hedges reach down into the ground (so a hedge's end stands down the river's bank).
const HEDGE_SINK: float = 0.8

## The smooth river line, its length so far at each point and the box round it (made once).
static var _river_points: PackedVector2Array = []
static var _river_along: PackedFloat32Array = []
static var _river_box: Rect2
## bridge_foot(), worked out once (it searches the river line).
static var _bridge_foot: float = NAN


## The ground's height at (x, z): flat at the town's level by the gate and along the side hedges,
## gently rolling hills in between, a dip for the pond and a climb up to the cliff top.
static func height(x: float, z: float) -> float:
	var hills: float = 0.6 * sin(x * 0.29 + 0.7) * cos(z * 0.21 + 0.4) + 0.4 * sin((x + z) * 0.17 + 1.3)
	# Flat in the town (and by the gate), flat along the hedges, rolling again past them.
	var north_of_gate: float = smoothstep(1.0, 7.0, SOUTH - z)
	var edge: float = absf(x)
	var by_hedge: float = smoothstep(SIDE - 1.0, SIDE - 3.5, edge) + smoothstep(SIDE + 1.0, SIDE + 4.0, edge)
	var h: float = HILL_HEIGHT * hills * north_of_gate * minf(by_hedge, 1.0)
	# Level ground round the pond, then the shore dips under the water to the bed.
	var from_pond: float = Vector2(x - POND_MIDDLE.x, z - POND_MIDDLE.z).length()
	h *= smoothstep(POND_RADIUS + 1.0, POND_RADIUS + 5.0, from_pond)
	h = lerpf(h, POND_BED, 1.0 - smoothstep(POND_RADIUS - 1.2, POND_RADIUS + 0.8, from_pond))
	h = _carve_river(Vector2(x, z), h, from_pond)
	# Level round the star gate's floor (StarGate).
	h = lerpf(h, STAR_GATE_LEVEL, 1.0 - smoothstep(STAR_GATE_PAD, STAR_GATE_PAD + STAR_GATE_EASE, Vector2(x, z).distance_to(STAR_GATE_FLOOR)))
	# Up the cliff (the rock pieces hide the steep part) to the plateau behind it.
	h = lerpf(h, CLIFF_TOP + 0.4 * hills, smoothstep(CLIFF_FOOT, CLIFF_CREST, z))
	return h


## The river's valley: beside it the ground eases to the banks' top (not by the pond, whose shore
## stays its own), round the bridge it lies level with the bridge's ends, and the channel is cut
## down from there to the bed. The water's edge is where the bank crosses the water's level.
static func _carve_river(at: Vector2, h: float, from_pond: float) -> float:
	var river: Vector3 = river_at(at)
	var pad: float = bridge_pad(at)
	if river.x >= RIVER_OUTER + RIVER_FLOOD and pad == 0.0:
		return h
	var top: float = river.z + RIVER_BANK
	var away_from_pond: float = smoothstep(POND_RADIUS - 0.5, POND_RADIUS + 2.0, from_pond)
	h = lerpf(h, top, (1.0 - smoothstep(RIVER_OUTER, RIVER_OUTER + RIVER_FLOOD, river.x)) * away_from_pond)
	if pad > 0.0:
		h = lerpf(h, bridge_foot(), pad)
	if river.x < RIVER_OUTER:
		var channel: float = lerpf(river.z - RIVER_DEPTH, h, smoothstep(RIVER_BED_HALF, RIVER_OUTER, river.x))
		h = minf(h, channel)
	return h


## The river's smooth middle line: a curve through RIVER's points (Catmull-Rom), a point about every
## RIVER_STEP metres.
static func river_line() -> PackedVector2Array:
	if _river_points.is_empty():
		_make_river_line()
	return _river_points


## How far along the river (metres from its west end) each point of river_line() lies.
static func river_along() -> PackedFloat32Array:
	if _river_points.is_empty():
		_make_river_line()
	return _river_along


static func _make_river_line() -> void:
	var points := PackedVector2Array()
	var last: int = RIVER.size() - 1
	for i: int in last:
		var p0: Vector2 = RIVER[maxi(i - 1, 0)]
		var p1: Vector2 = RIVER[i]
		var p2: Vector2 = RIVER[i + 1]
		var p3: Vector2 = RIVER[mini(i + 2, last)]
		var pieces: int = maxi(ceili(p1.distance_to(p2) / RIVER_STEP), 1)
		for k: int in pieces:
			var t: float = float(k) / pieces
			points.append(p1.cubic_interpolate(p2, p0, p3, t))
	points.append(RIVER[last])
	var along := PackedFloat32Array([0.0])
	var box := Rect2(points[0], Vector2.ZERO)
	for i: int in range(1, points.size()):
		along.append(along[i - 1] + points[i - 1].distance_to(points[i]))
		box = box.expand(points[i])
	_river_points = points
	_river_along = along
	_river_box = box


## The river's whole length along its middle line.
static func river_length() -> float:
	var along: PackedFloat32Array = river_along()
	return along[along.size() - 1]


## The water's height `along` metres from the river's west end: it falls RIVER_DROP to the pond.
static func river_water(along: float) -> float:
	return WATER_LEVEL + RIVER_DROP * (1.0 - clampf(along / river_length(), 0.0, 1.0))


## The river seen from (x, z): (distance from its middle line, how far along it the nearest point
## lies, the water's height there). Further than `reach` from the box round the river (by default
## past the banks and the ground eased round them) the distance is INF.
static func river_at(at: Vector2, reach: float = RIVER_OUTER + RIVER_FLOOD) -> Vector3:
	var points: PackedVector2Array = river_line()
	if not _river_box.grow(reach).has_point(at):
		return Vector3(INF, 0.0, WATER_LEVEL)
	var along: PackedFloat32Array = _river_along
	var best: float = INF
	var best_along: float = 0.0
	for i: int in points.size() - 1:
		var a: Vector2 = points[i]
		var ab: Vector2 = points[i + 1] - a
		var t: float = clampf((at - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
		var d: float = at.distance_to(a + ab * t)
		if d < best:
			best = d
			best_along = lerpf(along[i], along[i + 1], t)
	return Vector3(best, best_along, river_water(best_along))


## The way the river flows (x, z, unit length) `along` metres from its west end.
static func river_direction(along: float) -> Vector2:
	var points: PackedVector2Array = river_line()
	var at: int = clampi(river_along().bsearch(along) - 1, 0, points.size() - 2)
	return (points[at + 1] - points[at]).normalized()


## The point on the river's middle line `along` metres from its west end.
static func river_point(along: float) -> Vector2:
	var points: PackedVector2Array = river_line()
	var lengths: PackedFloat32Array = river_along()
	var at: int = clampi(lengths.bsearch(along) - 1, 0, points.size() - 2)
	var t: float = clampf((along - lengths[at]) / maxf(lengths[at + 1] - lengths[at], 0.0001), 0.0, 1.0)
	return points[at].lerp(points[at + 1], t)


## True over the river's water (from its middle line out to the water's edge).
static func in_river(at: Vector2) -> bool:
	return river_at(at).x < RIVER_HALF


## The way along the bridge (x, z, unit length): along the path's straight piece it stands on
## (PATH[3] to PATH[4]), northwards.
static func bridge_axis() -> Vector2:
	return (PATH[4] - PATH[3]).normalized()


## How the bridge model is turned (degrees about up): its length (-z in the model) along bridge_axis().
static func bridge_turn() -> float:
	var axis: Vector2 = bridge_axis()
	return rad_to_deg(atan2(-axis.x, -axis.y))


## (x, z) in the bridge's own terms: (across, from its middle line to the east-ish side; along,
## from its middle northwards).
static func bridge_local(at: Vector2) -> Vector2:
	var axis: Vector2 = bridge_axis()
	var rel: Vector2 = at - BRIDGE_MIDDLE
	return Vector2(rel.dot(Vector2(-axis.y, axis.x)), rel.dot(axis))


## True on the bridge's deck (between its rails, end to end), `margin` metres in from its sides.
static func on_bridge(at: Vector2, margin: float = 0.0) -> bool:
	var local: Vector2 = bridge_local(at)
	return absf(local.x) <= BRIDGE_WIDTH / 2.0 - margin and absf(local.y) <= BRIDGE_LENGTH / 2.0


## The height of the bridge's ends: the bank's top where the river passes under it.
static func bridge_foot() -> float:
	if is_nan(_bridge_foot):
		_bridge_foot = river_water(river_at(BRIDGE_MIDDLE).y) + RIVER_BANK
	return _bridge_foot


## The deck's walking height `along` metres from the bridge's middle: an arch, BRIDGE_RISE above
## its ends in the middle, level with the ground at both ends.
static func deck_height(along: float) -> float:
	var share: float = clampf(2.0 * along / BRIDGE_LENGTH, -1.0, 1.0)
	return bridge_foot() + BRIDGE_RISE * (1.0 - share * share)


## How much the ground round the bridge is levelled to its ends' height (1 under and right round it).
static func bridge_pad(at: Vector2) -> float:
	var local: Vector2 = bridge_local(at)
	var out := Vector2(maxf(absf(local.x) - BRIDGE_WIDTH / 2.0 - BRIDGE_PAD, 0.0), maxf(absf(local.y) - BRIDGE_LENGTH / 2.0 - BRIDGE_PAD, 0.0))
	return 1.0 - smoothstep(0.0, BRIDGE_PAD_EASE, out.length())


## What the tamer stands on at (x, z): the bridge's deck on the bridge, the ground elsewhere.
static func floor_height(x: float, z: float) -> float:
	var at := Vector2(x, z)
	if on_bridge(at):
		return deck_height(bridge_local(at).y)
	return height(x, z)


## The boxes that stop the tamer at the river's water's edge, as [middle, size, turned (degrees)]:
## one per piece of the river line from just west of the hedge, each a little longer than its piece
## so bends leave no gap; under the bridge they stop at its rails, which block the rest.
static func river_blocks() -> Array[Array]:
	var points: PackedVector2Array = river_line()
	var along: PackedFloat32Array = river_along()
	var bridge: float = river_at(BRIDGE_MIDDLE).y
	var rail: float = BRIDGE_WIDTH / 2.0 + BRIDGE_RAIL / 2.0
	var out: Array[Array] = []
	for i: int in points.size() - 1:
		if maxf(points[i].x, points[i + 1].x) < -SIDE - 3.0:
			continue
		var spans: Array[Vector2] = []
		var from: float = along[i] - 0.4
		var to: float = along[i + 1] + 0.4
		if to <= bridge - rail or from >= bridge + rail:
			spans.append(Vector2(from, to))
		else:
			if from < bridge - rail:
				spans.append(Vector2(from, bridge - rail))
			if to > bridge + rail:
				spans.append(Vector2(bridge + rail, to))
		var direction: Vector2 = (points[i + 1] - points[i]).normalized()
		for span: Vector2 in spans:
			var start: Vector2 = points[i] + direction * (span.x - along[i])
			var end: Vector2 = points[i] + direction * (span.y - along[i])
			var middle: Vector2 = (start + end) / 2.0
			var water: float = river_water((span.x + span.y) / 2.0)
			out.append([Vector3(middle.x, water, middle.y), Vector3(RIVER_BLOCK * 2.0, 4.0, span.y - span.x), rad_to_deg(atan2(-direction.x, -direction.y))])
	# The west hedge stops short of the water (hedge_gap()): an unseen wall along its line, across
	# the river and both bank strips, keeps the tamer inside.
	var gap: Vector2 = hedge_gap()
	if is_finite(gap.x):
		var water_there: float = river_at(Vector2(-SIDE, gap.x), RIVER_OUTER + RIVER_FLOOD).z
		out.append([Vector3(-SIDE, water_there, gap.x), Vector3(TownLayout.HEDGE_THICKNESS, 4.0, gap.y * 2.0 + 0.2), 0.0])
	return out


## The bridge rails' blocking walls, as [middle, size, turned (degrees)]: along both sides of the
## deck, from below the river's bed to well above the rails, so the tamer gets on and off only at
## the ends and never under the deck.
static func bridge_rails() -> Array[Array]:
	var axis: Vector2 = bridge_axis()
	var side := Vector2(-axis.y, axis.x)
	var low: float = bridge_foot() - RIVER_BANK - RIVER_DEPTH - 0.3
	var high: float = bridge_foot() + BRIDGE_RISE + 1.2
	var out: Array[Array] = []
	for side_sign: float in [-1.0, 1.0]:
		var middle: Vector2 = BRIDGE_MIDDLE + side * side_sign * (BRIDGE_WIDTH / 2.0 + BRIDGE_RAIL / 2.0)
		out.append([Vector3(middle.x, (low + high) / 2.0, middle.y), Vector3(BRIDGE_RAIL, high - low, BRIDGE_LENGTH), bridge_turn()])
	return out


## Where the river crosses the west hedge (z) and how far either side of that the hedge's ends
## stand: clear of the water (HEDGE_DRY past its edge, the river's slant across the hedge's
## thickness allowed for). river_blocks() closes the gap with a wall along the hedge's line.
static func hedge_gap() -> Vector2:
	var points: PackedVector2Array = river_line()
	for i: int in points.size() - 1:
		var a: Vector2 = points[i]
		var b: Vector2 = points[i + 1]
		if (a.x + SIDE) * (b.x + SIDE) <= 0.0 and a.x != b.x:
			var crossing: float = lerpf(a.y, b.y, (-SIDE - a.x) / (b.x - a.x))
			var direction: Vector2 = (b - a).normalized()
			var across: float = maxf(absf(direction.x), 0.2)
			var slant: float = TownLayout.HEDGE_THICKNESS / 2.0 * absf(direction.y) / across
			return Vector2(crossing, (RIVER_HALF + HEDGE_DRY) / across + slant)
	push_error("WildLayout: the river does not cross the west hedge")
	return Vector2(INF, 0.0)


## A point on the ground at (x, z).
static func ground_at(x: float, z: float) -> Vector3:
	return Vector3(x, height(x, z), z)


## How far (x, z) is from the path's middle line.
static func path_distance(at: Vector2) -> float:
	var best: float = INF
	for i: int in PATH.size() - 1:
		best = minf(best, _segment_distance(at, PATH[i], PATH[i + 1]))
	return best


static func _segment_distance(at: Vector2, a: Vector2, b: Vector2) -> float:
	var ab: Vector2 = b - a
	var t: float = clampf((at - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
	return at.distance_to(a + ab * t)


## True when (x, z) is on the dirt path.
static func on_path(at: Vector2) -> bool:
	return path_distance(at) <= PATH_WIDTH / 2.0


## The side hedges as [middle, size], reaching HEDGE_SINK into the ground: the east one whole, the
## west one in two pieces either side of the river, each ending where the river's blocks start.
static func hedges() -> Array[Array]:
	var height_m: float = TownLayout.HEDGE_HEIGHT + HEDGE_SINK
	var middle_y: float = TownLayout.HEDGE_HEIGHT / 2.0 - HEDGE_SINK / 2.0
	var south: float = SOUTH + 1.0
	var north: float = NORTH - 1.0
	var gap: Vector2 = hedge_gap()
	var thick: float = TownLayout.HEDGE_THICKNESS
	var out: Array[Array] = [[Vector3(SIDE, middle_y, (south + north) / 2.0), Vector3(thick, height_m, south - north)]]
	# A river retuned so it no longer crosses the west hedge: the hedge stays whole (hedge_gap() said so).
	var pieces: Array[Vector2] = [Vector2(south, north)]
	if is_finite(gap.x):
		pieces = [Vector2(south, gap.x + gap.y), Vector2(gap.x - gap.y, north)]
	for piece: Vector2 in pieces:
		out.append([Vector3(-SIDE, middle_y, (piece.x + piece.y) / 2.0), Vector3(thick, height_m, piece.x - piece.y)])
	return out


## The box the cliff blocks: from NORTH, 4 m deep, across the whole width.
static func cliff_box() -> AABB:
	var width: float = CLIFF_LENGTH * CLIFF_PIECES
	return AABB(Vector3(-width / 2.0, -1.0, NORTH - 4.0), Vector3(width, 6.0, 4.0))


## Where the cliff pieces stand, as prop spots [model, foot, turned, size]: a row whose fronts are
## about on NORTH (never a tamer's half width past it), a little turned and sized each so the row does not look stamped.
static func cliff_spots() -> Array[Array]:
	var out: Array[Array] = []
	var first: float = -CLIFF_LENGTH * (CLIFF_PIECES - 1) / 2.0
	for i: int in CLIFF_PIECES:
		var x: float = first + i * CLIFF_LENGTH
		var turn: float = 4.0 * sin(i * 2.1)
		var size: float = 1.0 + 0.08 * sin(i * 1.7 + 0.5)
		out.append(["cliff", Vector3(x, 0.0, NORTH - CLIFF_DEPTH / 2.0), turn, size])
	return out


## Every placed prop as [model, foot on the ground, turned, size]: PROPS, the cliff row, the bridge,
## the river's banks and the forest edge.
static func prop_spots() -> Array[Array]:
	var out: Array[Array] = []
	for prop: Array in PROPS + PARK_PROPS:
		var at: Vector2 = prop[1]
		out.append([prop[0], ground_at(at.x, at.y), prop[2], prop[3]])
	for spot: Array in cliff_spots():
		var foot: Vector3 = spot[1]
		out.append([spot[0], Vector3(foot.x, minf(height(foot.x, NORTH), 0.0) - 0.3, foot.z), spot[2], spot[3]])
	out.append(["bridge", Vector3(BRIDGE_MIDDLE.x, bridge_foot(), BRIDGE_MIDDLE.y), bridge_turn(), 1.0])
	out.append_array(river_bank_spots())
	out.append_array(forest_edge_spots())
	return out


## A steady wobble between -1 and 1 for spot `i` (the same every run, no random numbers).
static func _wobble(i: int, salt: float) -> float:
	return sin(i * 12.9898 + salt * 78.233)


## Reeds and bank stones along both banks, just above the water's edge, as prop spots.
static func river_bank_spots() -> Array[Array]:
	var out: Array[Array] = []
	var bridge: float = river_at(BRIDGE_MIDDLE).y
	var pond := Vector2(POND_MIDDLE.x, POND_MIDDLE.z)
	var count: int = int(river_length() / RIVER_PROP_STEP)
	for i: int in count:
		var along: float = (i + 0.5) * RIVER_PROP_STEP + 0.6 * _wobble(i, 1.0)
		var middle: Vector2 = river_point(along)
		var side: float = 1.0 if i % 2 == 0 else -1.0
		var flow: Vector2 = river_direction(along)
		var at: Vector2 = middle + Vector2(-flow.y, flow.x) * side * (RIVER_HALF + 0.3 + 0.15 * _wobble(i, 2.0))
		if at.x < -GROUND_HALF_WIDTH + 4.0 or absf(along - bridge) < BRIDGE_WIDTH / 2.0 + 1.6:
			continue
		if at.distance_to(pond) < POND_RADIUS + 1.5 or absf(at.x + SIDE) < 1.4:
			continue
		var model: String = "reeds" if i % 3 != 1 else "bank-stones"
		out.append([model, ground_at(at.x, at.y), fmod(i * 67.0, 360.0), 0.85 + 0.25 * absf(_wobble(i, 3.0))])
	return out


## The forest edge's undergrowth and far treeline as prop spots (its near trees are in forest_spots()).
static func forest_edge_spots() -> Array[Array]:
	var out: Array[Array] = []
	var i: int = 0
	for row: float in [SIDE + 1.1]:
		var z: float = SOUTH - FOREST_EDGE_FROM
		while z > NORTH - 2.0:
			for side_sign: float in [-1.0, 1.0]:
				var at := Vector2(side_sign * (row + 0.35 * _wobble(i, 4.0)), z + 0.5 * _wobble(i, 5.0))
				if river_at(at, RIVER_OUTER + 0.8).x > RIVER_OUTER + 0.8:
					out.append(["undergrowth", ground_at(at.x, at.y), fmod(i * 83.0, 360.0), 0.85 + 0.35 * absf(_wobble(i, 6.0))])
				i += 1
			z -= UNDERGROWTH_STEP
	# Along the cliff top, so the forest starts right behind the rocks.
	var x: float = -SIDE - 2.0
	while x < SIDE + 2.0:
		var at := Vector2(x + 0.5 * _wobble(i, 7.0), NORTH - 4.6 + 0.4 * _wobble(i, 8.0))
		out.append(["undergrowth", ground_at(at.x, at.y), fmod(i * 83.0, 360.0), 0.9 + 0.3 * absf(_wobble(i, 9.0))])
		i += 1
		x += UNDERGROWTH_STEP * 1.2
	for side_sign: float in [-1.0, 1.0]:
		var z: float = SOUTH + 4.0
		while z > TREELINE_NORTH:
			var at := Vector2(side_sign * (TREELINE_SIDE + 1.0 * _wobble(i, 10.0)), z)
			if river_at(at, RIVER_OUTER + PROP_REACH["treeline"]).x > RIVER_OUTER + PROP_REACH["treeline"]:
				out.append(["treeline", ground_at(at.x, at.y) - Vector3(0.0, 0.2, 0.0), 90.0 + 4.0 * _wobble(i, 11.0), 1.0 + 0.1 * _wobble(i, 12.0)])
			i += 1
			z -= TREELINE_STEP
	x = -TREELINE_SIDE + TREELINE_STEP / 2.0
	while x < TREELINE_SIDE:
		var at := Vector2(x, TREELINE_NORTH + 1.0 * _wobble(i, 13.0))
		out.append(["treeline", ground_at(at.x, at.y) - Vector3(0.0, 0.2, 0.0), 4.0 * _wobble(i, 14.0), 1.0 + 0.1 * _wobble(i, 15.0)])
		i += 1
		x += TREELINE_STEP
	return out


## The forest's near trees, just behind both hedges (where the river leaves room), as [x, z].
static func forest_near() -> Array[Vector2]:
	var out: Array[Vector2] = []
	var i: int = 0
	var z: float = SOUTH - FOREST_EDGE_FROM
	while z > NORTH - 3.0:
		for side_sign: float in [-1.0, 1.0]:
			var at := Vector2(side_sign * (SIDE + 2.3 + 0.6 * _wobble(i, 16.0)), z + 0.8 * _wobble(i, 17.0))
			if river_at(at, RIVER_OUTER + TREE_RADIUS + 0.6).x > RIVER_OUTER + TREE_RADIUS + 0.6:
				out.append(at)
			i += 1
		z -= FOREST_NEAR_STEP
	return out


## How far round a placed prop reaches on the ground (its blocking box's half diagonal, or PROP_REACH).
static func prop_reach(spot: Array) -> float:
	var size: float = float(spot[3]) if spot.size() > 3 else 1.0
	if not blocks_of(spot[0]).is_empty():
		var block: Vector3 = (blocks_of(spot[0]))[0]
		return Vector2(block.x, block.z).length() / 2.0 * size
	return float(PROP_REACH.get(spot[0], 0.6)) * size


## The box a blocking prop blocks, as [middle, size, turned (degrees)] (a turned box; the scene
## builder gives it a StaticBody3D turned the same way). Empty for props that block nothing.
static func prop_block(spot: Array) -> Array:
	var block: Array = blocks_of(spot[0])
	if block.is_empty():
		return []
	var size: float = float(spot[3])
	var turned: float = float(spot[2])
	var middle: Vector3 = (spot[1] as Vector3) + ((block[1] as Vector3) * size).rotated(Vector3.UP, deg_to_rad(turned))
	return [middle, (block[0] as Vector3) * size, turned]


## The box model `model` blocks ([size, middle], PROP_BLOCKS or PARK_BLOCKS); empty when it blocks nothing.
static func blocks_of(model: String) -> Array:
	if PROP_BLOCKS.has(model):
		return PROP_BLOCKS[model]
	return PARK_BLOCKS.get(model, [])


## The big trees' feet on the ground.
static func tree_feet() -> Array[Vector3]:
	var out: Array[Vector3] = []
	for at: Vector2 in TREES:
		out.append(ground_at(at.x, at.y))
	return out


## The forest's feet on the ground: FOREST and the near trees behind the hedges.
static func forest_feet() -> Array[Vector3]:
	var out: Array[Vector3] = []
	for at: Vector2 in FOREST:
		out.append(ground_at(at.x, at.y))
	for at: Vector2 in forest_near():
		out.append(ground_at(at.x, at.y))
	return out


## The forest as prop spots [tree kind, foot, turned, size]: mostly pines, like round the town,
## each turned and sized a little differently.
static func forest_spots() -> Array[Array]:
	var out: Array[Array] = []
	var feet: Array[Vector3] = forest_feet()
	for i: int in feet.size():
		# The near trees (after FOREST) are pines with a round tree every fourth: pines cost a third
		# of the triangles, and the near row stands where every view along the hedges sees it.
		var near: int = i - FOREST.size()
		var kind: String = TownPieces.tree_kind(i, true) if near < 0 else ("tree" if near % 4 == 2 else "tree-pine")
		out.append([kind, feet[i] - Vector3(0.0, 0.05, 0.0), fmod(i * 47.0, 360.0), 1.0 + 0.15 * sin(i * 2.3)])
	return out


## True when (x, z) is inside the walkable area's edges (hedges and cliff), ignoring what stands in it.
static func inside(at: Vector2, margin: float = 0.0) -> bool:
	var inner: float = SIDE - TownLayout.HEDGE_THICKNESS / 2.0 - margin
	return absf(at.x) < inner and at.y < SOUTH - margin and at.y > NORTH + margin
