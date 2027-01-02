class_name GaleLayout
extends RefCounted
## Where Galecrest's own models stand, in metres from the place's
## origin as PlaceMaps (x east, -z north). One list per scene so the scenes stay grouped; each entry is
## [model, Vector2(x, z), turn in degrees about up]. Models are assets/story/places/galecrest/models/
## <model>.glb, their front to +z before the turn. place.gd hands these to the kit (make_place.gd
## writes it from place() below); the tests read them too.

const MODELS: String = "res://assets/story/places/galecrest/models/"

## The four buildings' own outsides (the houses stay where PlaceMaps has them).
const OUTSIDES: Dictionary[String, String] = {
	"shop": MODELS + "shop-outside.glb", "gym": MODELS + "gym-outside.glb",
	"home": MODELS + "home-outside.glb", "medical": MODELS + "medical-outside.glb",
}

## Landmarks (not enterable).
const LANDMARKS: Array[Array] = [
	["gale-sign", Vector2(0.0, 11.2), 0.0],
	["theatre", Vector2(-9.4, -14.2), 0.0],
	["depot", Vector2(9.5, 13.9), 0.0],
	["guitar-statue", Vector2(-4.3, -4.2), 0.0],
	["windpump", Vector2(-14.3, -10.8), 0.0],
	["cave-knoll", Vector2(-14.0, -52.5), 0.0],
	["gateway", Vector2(0.0, -16.0), 0.0],
	# Windy Pass's natural bridge, over the rill (make_ground.py RILL), where the first bend of the path
	# sees it: the wild's first view shows it.
	["rock-arch", Vector2(12.6, -35.4), 0.0],
]

## Backdrops: built in the place's own coordinates, each set at its offset from the origin; they block
## nothing. The rail yard sits 9 m further south than its model is built: at the model's own spot its cars would
## stand between the game's camera and the town's start (the camera hangs south of the tamer).
const BACKDROPS: Dictionary[String, Vector2] = {"grandstand": Vector2.ZERO, "track-bank": Vector2.ZERO,
		"town-shadows": Vector2.ZERO,
		"rail-yard": Vector2(0.0, 9.0), "hill-houses": Vector2.ZERO, "hill-front": Vector2.ZERO,
		"ridge": Vector2.ZERO, "ridge-west": Vector2.ZERO,
		# The floodlights' cones of light (the "Beam" material: only at night).
		"flood-beams": Vector2.ZERO}

## The town's props in their scenes. The string lights, edge pieces and street pieces are below.
const SCENES: Dictionary[String, Array] = {
	"sign": [["iris-planter", Vector2(3.6, 12.9), 0.0], ["lamp-west", Vector2(-2.3, 14.9), 0.0],
			["lamp-east", Vector2(2.3, 14.9), 180.0]],
	"two-states": [["photo-sign", Vector2(-2.3, 4.4), 0.0], ["bench-west", Vector2(-4.1, 4.4), 90.0],
			["bench-east", Vector2(4.3, 4.6), -90.0], ["dogwood", Vector2(-4.1, 2.6), 0.0],
			["dogwood", Vector2(-4.1, 6.2), 40.0], ["redbud", Vector2(4.3, 2.6), 0.0]],
	"street": [["lamp-west", Vector2(-2.3, -14.0), 0.0], ["lamp-west", Vector2(-2.3, -5.0), 0.0],
			["lamp-west", Vector2(-2.3, 3.0), 0.0], ["lamp-east", Vector2(2.3, -11.0), 180.0],
			["lamp-east", Vector2(2.3, -4.0), 180.0], ["lamp-east", Vector2(2.3, 4.5), 180.0],
			["hydrant-west", Vector2(-2.2, -9.5), 90.0], ["hydrant-east", Vector2(2.2, -7.5), -90.0],
			["hydrant-west", Vector2(-2.2, 6.2), 90.0], ["hydrant-east", Vector2(2.2, 1.6), -90.0],
			["parking-meter", Vector2(2.25, -9.6), -90.0], ["parking-meter", Vector2(2.25, -9.0), -90.0],
			["parking-meter", Vector2(2.25, 5.0), -90.0], ["parking-meter", Vector2(2.25, 5.6), -90.0],
			["traffic-signal", Vector2(0.0, -1.0), 0.0], ["mailbox", Vector2(-2.3, 7.9), 90.0],
			["banner-west", Vector2(-3.1, -7.2), 0.0], ["banner-west", Vector2(-3.1, 1.0), 0.0],
			["banner-east", Vector2(2.95, -6.4), 0.0], ["banner-east", Vector2(2.95, 1.0), 0.0]],
	"shop-front": [["record-crate", Vector2(-10.8, -3.6), 0.0], ["record-crate", Vector2(-9.6, -3.6), 8.0],
			["chalkboard-songs", Vector2(-6.2, -3.6), 0.0]],
	"music-walk": [["jukebox", Vector2(-4.3, -8.2), 90.0]],
	"theatre": [["rope-post", Vector2(-11.8, -12.0), 0.0], ["rope-post", Vector2(-10.6, -12.0), 0.0],
			["rope-post", Vector2(-9.4, -12.0), 0.0], ["rope-post", Vector2(-8.2, -12.0), 0.0],
			["rope-post", Vector2(-7.0, -12.0), 0.0], ["rope", Vector2(-11.2, -12.0), 0.0],
			["rope", Vector2(-10.0, -12.0), 0.0], ["rope", Vector2(-8.8, -12.0), 0.0],
			["rope", Vector2(-7.6, -12.0), 0.0], ["popcorn-cart", Vector2(-4.4, -13.6), -20.0]],
	"mill": [["hay-bale", Vector2(-13.2, -9.8), 20.0], ["hay-bale", Vector2(-12.4, -11.6), -35.0],
			["feed-sack", Vector2(-13.4, -11.6), 0.0]],
	"pit-yard": [["checker-flag", Vector2(7.2, -4.6), 0.0], ["checker-flag", Vector2(10.0, -4.6), 0.0],
			["tyre-stack", Vector2(5.7, -4.1), 0.0], ["tyre-stack", Vector2(12.0, -4.2), 30.0],
			["pit-barrier", Vector2(5.1, -2.85), 0.0], ["pit-barrier", Vector2(6.1, -2.85), 0.0],
			["pit-barrier", Vector2(7.05, -2.85), 0.0], ["pit-barrier", Vector2(10.15, -2.85), 0.0],
			["pit-barrier", Vector2(11.1, -2.85), 0.0], ["pit-barrier", Vector2(12.1, -2.85), 0.0]],
	"storm-watch": [["weather-mast", Vector2(14.3, -3.6), 0.0], ["instrument-box", Vector2(13.8, -4.6), 0.0]],
	"cafe": [["cafe-table", Vector2(-13.6, 3.0), 0.0], ["cafe-table", Vector2(-13.6, 6.2), 22.0],
			["cafe-chair", Vector2(-14.3, 3.0), 90.0], ["cafe-chair", Vector2(-12.9, 3.0), -90.0],
			["cafe-chair", Vector2(-14.3, 6.2), 90.0], ["cafe-chair", Vector2(-12.9, 6.2), -90.0],
			["bike-rack", Vector2(-4.2, 7.7), 90.0]],
	"clinic-garden": [["iris-planter", Vector2(4.4, 6.4), 0.0], ["iris-planter", Vector2(12.6, 6.4), 0.0],
			["drinking-fountain", Vector2(13.4, 2.2), -90.0], ["bench-east", Vector2(13.6, 4.6), -90.0]],
	"busker": [["busker-stage", Vector2(-8.3, 13.8), 0.0], ["speaker-box", Vector2(-9.8, 13.4), 15.0],
			["speaker-box", Vector2(-6.8, 13.4), -15.0], ["mic-stand", Vector2(-8.4, 13.3), 0.0],
			["guitar-case", Vector2(-7.4, 14.4), 0.0], ["hay-bale", Vector2(-11.6, 12.8), 90.0],
			["hay-bale", Vector2(-11.6, 14.3), 90.0], ["hay-bale", Vector2(-13.0, 13.6), 0.0],
			["light-pole", Vector2(-13.8, 12.2), 0.0], ["light-pole", Vector2(-5.2, 12.2), 0.0],
			["chalkboard-sing", Vector2(-5.8, 13.8), -20.0]],
	"depot": [["station-clock", Vector2(5.4, 12.2), 0.0], ["luggage-cart", Vector2(6.8, 12.4), 0.0],
			["bench-east", Vector2(12.6, 12.3), 0.0], ["timetable-board", Vector2(13.8, 12.6), 0.0]],
}

## The town's oaks at four of PlaceMaps' town tree spots (the fifth, (-13.5, -14), is where the theatre
## and the mill stand): [spot, turn].
const OAKS: Array[Array] = [[Vector2(14.5, -1.5), 0.0], [Vector2(-14.5, -1.5), 70.0], [Vector2(14.0, 9.5), 140.0],
		[Vector2(-14.0, 9.5), 210.0]]

## The string lights: [model, spot under its middle]. Each model carries its own span, height and sag
## (build_props.py string_lights: the street's 4.6 m across Line Street, the busker corner's 8.6 m
## between its light poles), running west to east.
const STRINGS: Array[Array] = [
	["string-lights-street", Vector2(0.0, -9.0)],
	["string-lights-street", Vector2(0.0, 2.4)],
	["string-lights-busker", Vector2(-9.5, 12.2)],
]

## The wall: piers at the four corners and on the east and west walls at z -8, 0, 8; the north wall's
## gap is the gateway (x -2.2..2.2); the south side is the railing.
const PIERS: Array[Vector2] = [Vector2(-16.0, -16.0), Vector2(16.0, -16.0), Vector2(-16.0, 16.0), Vector2(16.0, 16.0),
		Vector2(-16.0, -8.0), Vector2(-16.0, 0.0), Vector2(-16.0, 8.0), Vector2(16.0, -8.0), Vector2(16.0, 0.0),
		Vector2(16.0, 8.0)]

## The car park past the south railing, so the bottom third of the start view is not an empty
## lawn (textures/make_ground.py south paints its bays, 2 m wide, and the brick walk in): the first row nose to
## the railing, two behind facing away, the two sides' flower troughs either side of the walk. Nothing here can be reached.
const CAR_PARK: Array[Array] = [["car-mint", Vector2(-13.0, 18.5), 0.0], ["car-blue", Vector2(-9.0, 18.4), 2.0],
		["car-gold", Vector2(-5.0, 18.55), -2.0], ["car-red", Vector2(5.0, 18.5), 1.0], ["car-cream", Vector2(9.0, 18.4), -2.0],
		["car-blue", Vector2(13.0, 18.6), 0.0], ["car-red", Vector2(-11.0, 24.2), 180.0], ["car-mint", Vector2(7.0, 24.2), 182.0],
		["planter-west", Vector2(-1.95, 18.5), 90.0], ["planter-east", Vector2(1.95, 18.5), 90.0],
		["planter-west", Vector2(-1.95, 23.6), 90.0], ["planter-east", Vector2(1.95, 23.6), 90.0],
		["park-sign", Vector2(-7.0, 17.3), 0.0], ["park-sign", Vector2(7.0, 17.3), 0.0],
		["lamp-west", Vector2(-2.2, 20.6), 0.0], ["lamp-east", Vector2(2.2, 20.6), 180.0]]

## The wild (Windy Pass): limestone, plants, the storm hut, the kite, signs, in scenes along the path and
## its side trails (textures/make_ground.py TRAILS).
const WILD: Dictionary[String, Array] = {
	"rocks": [["outcrop-big", Vector2(9.0, -51.5), 60.0], ["outcrop-small", Vector2(-5.2, -33.4), 90.0],
			["outcrop-big", Vector2(-14.5, -40.0), 20.0], ["outcrop-small", Vector2(13.5, -21.0), 110.0]],
	"plants": [["sumac", Vector2(-18.0, -26.4), 0.0], ["sumac", Vector2(18.0, -34.0), 60.0],
			["sumac", Vector2(-18.2, -44.6), 120.0], ["sumac", Vector2(18.2, -49.6), 200.0],
			["sumac", Vector2(-8.0, -18.5), 30.0], ["sumac", Vector2(8.5, -18.5), 300.0], ["sumac", Vector2(-7.4, -36.6), 80.0],
			["flowers-goldenrod", Vector2(6.0, -21.4), 0.0], ["flowers-chicory", Vector2(-10.0, -36.0), 90.0],
			["flowers-goldenrod", Vector2(-17.0, -20.0), 30.0], ["flowers-lace", Vector2(-15.0, -44.0), 60.0],
			["flowers-chicory", Vector2(12.0, -25.0), 0.0], ["flowers-lace", Vector2(17.0, -29.0), 0.0],
			["flowers-goldenrod", Vector2(7.0, -40.0), 90.0], ["flowers-chicory", Vector2(14.0, -50.0), 0.0],
			["flowers-lace", Vector2(-3.0, -50.0), 0.0], ["flowers-goldenrod", Vector2(3.6, -34.2), 45.0],
			["flowers-chicory", Vector2(-3.4, -29.2), 120.0], ["flowers-goldenrod", Vector2(-6.4, -30.6), 200.0]],
	# The storm watch: the hut at its trail's end, its wind garden, storm catchers on the open ridge.
	"storm-watch": [["storm-hut", Vector2(-16.6, -29.5), 90.0], ["whirligig-red", Vector2(-14.3, -27.3), 90.0],
			["whirligig-blue", Vector2(-14.6, -32.6), 80.0], ["whirligig-red", Vector2(-18.6, -32.8), 100.0],
			["lightning-rod", Vector2(-12.6, -33.4), 20.0], ["lightning-rod", Vector2(4.4, -39.6), -30.0],
			["lightning-rod", Vector2(15.6, -44.2), 60.0], ["lightning-rod", Vector2(-4.6, -18.6), 0.0],
			["kite", Vector2(-16.5, -48.0), 0.0]],
	# Storm glass where lightning struck (make_ground.py SCORCHES paints the burns; build_landmarks.py
	# NEON_WASHES their light).
	"storm-glass": [["storm-glass-big", Vector2(4.9, -30.4), 0.0], ["storm-glass-small", Vector2(-7.6, -34.8), 70.0],
			["storm-glass-big", Vector2(14.6, -38.6), 140.0], ["storm-glass-small", Vector2(6.4, -44.2), 200.0],
			["storm-glass-small", Vector2(-4.4, -20.4), 30.0]],
	# The trailhead inside the gate, and the rest by the path's first bend.
	"trailhead": [["trail-sign", Vector2(2.8, -18.5), 0.0], ["map-board", Vector2(4.6, -18.7), -15.0],
			["log-bench", Vector2(-5.0, -28.3), 80.0], ["log-bench", Vector2(3.0, -27.2), -80.0],
			["mushroom-stump", Vector2(3.4, -32.8), 0.0], ["mushroom-stump", Vector2(-5.4, -23.0), 120.0]],
	# The rill from the spring, its planks on the path, reeds down its banks.
	"rill": [["foot-bridge", Vector2(-1.74, -38.6), 11.3], ["reeds", Vector2(-6.4, -42.8), 0.0], ["reeds", Vector2(-4.0, -40.9), 60.0],
			["reeds", Vector2(1.6, -37.3), 20.0], ["reeds", Vector2(4.2, -36.5), 200.0], ["reeds", Vector2(7.4, -34.2), 90.0],
			["reeds", Vector2(10.8, -36.2), 130.0], ["reeds", Vector2(13.2, -33.8), 30.0], ["reeds", Vector2(-12.6, -43.4), 10.0],
			["reeds", Vector2(-9.0, -47.9), 80.0]],
	"lanterns": [["trail-lantern", Vector2(-2.6, -24.6), 180.0], ["trail-lantern", Vector2(1.9, -34.4), 180.0],
			["trail-lantern", Vector2(-3.9, -42.6), 0.0], ["trail-lantern", Vector2(2.9, -49.0), 180.0],
			["trail-lantern", Vector2(-13.0, -30.9), 90.0]],
	"spots": [["picnic-table", Vector2(-6.5, -50.0), 15.0]],
	# The walnut grove (the ridge's name): nuts fallen under each tree, a basket being filled.
	"walnut-grove": [["walnut-drop", Vector2(10.2, -23.0), 0.0], ["walnut-drop", Vector2(16.6, -19.9), 120.0],
			["walnut-drop", Vector2(-11.2, -37.9), 240.0], ["walnut-basket", Vector2(8.7, -24.6), 30.0]],
	# Limestone shelves stepping out of the ridge's sides.
	"shelves": [["limestone-shelf", Vector2(-18.2, -41.8), 90.0], ["limestone-shelf", Vector2(18.0, -31.0), -90.0]],
}
## The undergrowth: kinds and how many of each grow in the wild, scattered by undergrowth() in clumps off the
## path, the trails' middles, the pond and the tall grass.
const UNDERGROWTH: Array[Array] = [["tuft-green", 60], ["tuft-gold", 40], ["fern", 18], ["shrub-berry", 10], ["shrub-azalea", 8]]
## The side trails' middle lines, as textures/make_ground.py TRAILS paints them (to the storm hut, the lightning
## tree, the cave and the walnut grove): nothing grows within TRAIL_CLEAR m of one.
const TRAILS: Array[Array] = [
	[Vector2(-0.2, -31.2), Vector2(-4.0, -32.2), Vector2(-9.0, -31.6), Vector2(-14.2, -29.7)],
	[Vector2(-0.6, -44.8), Vector2(4.0, -42.2), Vector2(9.0, -41.6), Vector2(14.6, -43.6)],
	[Vector2(0.2, -48.0), Vector2(-4.0, -47.4), Vector2(-8.2, -48.6), Vector2(-12.4, -49.6)],
	[Vector2(0.1, -22.5), Vector2(4.0, -23.4), Vector2(8.6, -23.2)]]
const TRAIL_CLEAR: float = 0.7
## The rill's middle line (make_ground.py RILL): its reeds stand in it on purpose, the undergrowth keeps out of it
## and out of the split-rail fences by the same TRAIL_CLEAR.
const RILL: Array[Vector2] = [Vector2(-8.0, -43.4), Vector2(-5.6, -41.0), Vector2(-2.0, -38.7), Vector2(2.2, -36.6),
		Vector2(6.0, -34.9), Vector2(9.6, -35.9), Vector2(13.4, -34.6)]
## The walnut trees (Windy Pass's own): [spot, turn].
const WALNUTS: Array[Array] = [[Vector2(10.5, -22.5), 0.0], [Vector2(17.0, -19.5), 140.0], [Vector2(-11.5, -37.5), 250.0]]
## The painted grounds (textures/make_ground.py): [texture, middle, size in metres]. Each is one mark; they
## never overlap, so none can be drawn over another. The wild's north-south order follows PlaceMaps' wild path.
const GROUNDS: Array[Array] = [["ground-town", Vector2(0.0, 0.0), Vector2(32.0, 32.0)],
		["ground-ridge", Vector2(0.0, -36.0), Vector2(40.0, 40.0)], ["ground-south", Vector2(0.0, 20.85), Vector2(40.0, 9.3)]]
## What is painted on Line Street that a brass disc must not cover: crosswalks, the plaque, puddles.
const PAINTED: Array[Rect2] = [Rect2(-1.5, -3.35, 3.0, 0.8), Rect2(-1.5, 7.65, 3.0, 0.8), Rect2(-0.95, 2.25, 1.9, 1.9),
		Rect2(-1.7, 5.15, 1.8, 0.9), Rect2(-0.4, -7.3, 2.2, 1.0), Rect2(-1.3, -13.35, 1.4, 0.7)]
## The split-rail fence runs: [from, to] (1.6 m pieces along each). None crosses a trail (TRAILS): they block.
const FENCES: Array[Array] = [[Vector2(-2.0, -17.5), Vector2(-2.0, -28.0)], [Vector2(2.0, -17.5), Vector2(2.0, -21.5)],
		[Vector2(-4.0, -33.0), Vector2(-4.0, -38.0)], [Vector2(6.6, -19.2), Vector2(6.6, -22.4)]]
## PlaceMaps' wild rocks that stay (the shared models): the log. Its limestone, flowers and
## the rest are Galecrest's own, in WILD.
const WILD_ROCKS: Array = [["log", Vector2(-7.0, -21.5), 80.0, 1.0]]
## The lightning tree, at (15.6, -37.5) in place of PlaceMaps' wild tree at (16, -38).
const LIGHTNING_TREE: Vector2 = Vector2(15.6, -37.5)
## The wild trees: wind-bent pines at the PlaceMaps wild spots except (16, -38) (the lightning tree)
## and (-5, -54) (STYLE_TREE).
const PINES: Array[Vector2] = [Vector2(-16.5, -22.0), Vector2(16.5, -26.0), Vector2(-16.0, -34.0),
		Vector2(-16.5, -48.0), Vector2(16.0, -52.0)]
## One of the art style's own trees (it fades when it hides the tamer) at the wild's north spot, first
## in the list: the shared place tests take the first tree for their fade check.
const STYLE_TREE: Vector2 = Vector2(-5.0, -54.0)


## The star gate at the end of the wild path (StarGate; docs/after-the-ending.md), and how far (m) from the middle of its
## round floor the small pieces keep: they would stand on it.
const GATE: Dictionary = {"at": Vector2(2.0, -54.6), "to": "thunder-shelf"}
const GATE_CLEAR: float = 2.7


## The town's scenes and the wild's pieces, flattened: [model, Vector2, turn]. The trees, the edge
## pieces (with the piers) and the street's flat pieces are listed by place() on their own.
static func all_props() -> Array[Array]:
	var out: Array[Array] = []
	for scene: String in SCENES:
		for item: Array in SCENES[scene]:
			out.append(item)
	for group: String in WILD:
		for item: Array in WILD[group]:
			out.append(item)
	out.append_array(CAR_PARK)
	return out


## How far (m) the undergrowth keeps from the wild path.
const UNDER_CLEAR: float = 2.1
## How far (m) the undergrowth keeps from the wild's placed pieces, so no bush hides the storm glass.
const PIECE_CLEAR: float = 1.3
## And from the landmarks' boxes (the cave knoll, the Wind Arch and the way through it).
const LANDMARK_CLEAR: float = 0.4
## And from each other.
const PLANT_APART: float = 0.3


## The undergrowth's spots, always the same: [name, spot, turn, scale]. Clumps of three to six of a kind, kept
## UNDER_CLEAR m off the wild path (`path`, PlaceMaps'), off the side trails, the rill, the fences and the spring,
## out of the tall grass and PIECE_CLEAR m from the placed pieces.
static func undergrowth(path: Array) -> Array[Array]:
	var out: Array[Array] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 1256
	var base: Dictionary = PlaceMaps.PLACES["galecrest"]
	for kind: Array in UNDERGROWTH:
		var left: int = kind[1]
		while left > 0:
			var middle := Vector2(rng.randf_range(-18.4, 18.4), rng.randf_range(-54.4, -17.6))
			for k: int in mini(left, rng.randi_range(3, 6)):
				var spot: Vector2 = (middle + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.3, 1.5)).snapped(Vector2(0.001, 0.001))
				var turn: float = snappedf(rng.randf_range(0.0, 360.0), 0.1)
				var size: float = snappedf(rng.randf_range(0.75, 1.3), 0.01)
				if not grows_at(spot, path, base) or out.any(func(plant: Array) -> bool: return spot.distance_to(plant[1]) < PLANT_APART):
					continue
				out.append([kind[0], spot, turn, size])
				left -= 1
	return out


static func grows_at(spot: Vector2, path: Array, base: Dictionary) -> bool:
	if absf(spot.x) > 18.8 or spot.y > -17.2 or spot.y < -54.8:
		return false
	var kept: Array = TRAILS + FENCES + [RILL]
	if off_line(spot, path) < UNDER_CLEAR or kept.any(func(line: Array) -> bool: return off_line(spot, line) < TRAIL_CLEAR):
		return false
	for mark: Array in LANDMARKS:
		if BLOCKS.has(mark[0]):
			var size: Vector3 = BLOCKS[mark[0]][0]
			var middle: Vector3 = BLOCKS[mark[0]][1]
			var foot: Vector2 = (mark[1] as Vector2) + Vector2(middle.x, middle.z)
			if Rect2(foot - Vector2(size.x, size.z) / 2.0, Vector2(size.x, size.z)).grow(LANDMARK_CLEAR).has_point(spot):
				return false
	for group: String in WILD:
		if WILD[group].any(func(piece: Array) -> bool: return spot.distance_to(piece[1]) < PIECE_CLEAR):
			return false
	for pond: Array in base["water"]:
		if spot.distance_to(pond[0]) < float(pond[1]) + 0.7:
			return false
	for patch: Array in base["grass"]:
		if Rect2((patch[0] as Vector2) - (patch[1] as Vector2) / 2.0, patch[1]).has_point(spot):
			return false
	return not Rect2(-18.6, -31.4, 4.4, 4.0).has_point(spot)  # the storm hut


## How far (m) `spot` is from the line through `points`.
static func off_line(spot: Vector2, points: Array) -> float:
	var near: float = INF
	for i: int in points.size() - 1:
		near = minf(near, Geometry2D.get_closest_point_to_segment(spot, points[i], points[i + 1]).distance_to(spot))
	return near


## The stones along the wild path (PlaceMaps' "wild_path"): an old, broken edging, not a kerb (the
## path's edge is soft): every 1.9 m along each side a stone is there or long gone (about half stay),
## 1.75 to 2.05 m out from the middle (at the gravel's fading edge), turned a little: [Vector2 spot, turn].
static func edging(path: Array) -> Array[Array]:
	var out: Array[Array] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 1217
	for i: int in path.size() - 1:
		var a: Vector2 = path[i]
		var b: Vector2 = path[i + 1]
		var along: Vector2 = (b - a).normalized()
		var side := Vector2(-along.y, along.x)
		var n: int = int(a.distance_to(b) / 1.9)
		for k: int in n:
			var p: Vector2 = a + along * (0.95 + k * 1.9)
			for s: int in [-1, 1]:
				var keep: bool = rng.randf() < 0.5
				var out_m: float = rng.randf_range(1.75, 2.05)
				var twist: float = rng.randf_range(-25.0, 25.0)
				if keep:
					out.append([p + side * out_m * s, snappedf(rad_to_deg(atan2(-along.y, along.x)) + twist, 0.1)])
	return out


# ------------------------------------------------------------------ the world kit's keys (place.gd)
# place.gd holds PLACE as a constant (the kit reads it so); make_place.gd writes it from place() below,
# and tests/story/test_galecrest_place.gd checks the two agree.

## The edge pieces' kinds: the wall and the railing. The kit draws no hedge ("edge":
## "none"); its lines still block, and these pieces stand on them.
const WALL_PIECE: String = "wall-piece"
const RAILING_PIECE: String = "railing-piece"
const PIER_SCALE: float = 1.0
## The street's flat pieces: brass discs in the line every 2.5 m, the music stars in the west
## sidewalk, the drains at both kerbs.
const DISC_STEP: float = 2.5
## How far (m) a disc keeps from a crosswalk, the plaque or a puddle: it slides along the line to the
## nearest clear spot within DISC_SLIDE, and is left out only when there is none.
const DISC_CLEAR: float = 0.3
const DISC_SLIDE: float = 1.2
const STARS: Array[Vector2] = [Vector2(-2.1, -6.5), Vector2(-2.1, -8.5), Vector2(-2.1, -10.5), Vector2(-2.1, -12.5)]
const DRAINS_Z: Array[float] = [-12.0, -6.0, 5.0, 14.0]

## What blocks the tamer: [size, middle from the foot] in the model's own space, for the models that
## stand in the way (the small street things, flowers and flat pieces do not).
const BLOCKS: Dictionary[String, Array] = {
	"theatre": [Vector3(8.2, 5.0, 2.9), Vector3(0.0, 2.5, -0.05)],
	"depot": [Vector3(6.6, 3.6, 2.8), Vector3(0.0, 1.8, 0.6)],
	"guitar-statue": [Vector3(1.3, 2.0, 1.2), Vector3(0.0, 1.0, 0.0)],
	"windpump": [Vector3(2.4, 2.0, 2.4), Vector3(0.0, 1.0, 0.0)],
	"cave-knoll": [Vector3(8.4, 4.0, 4.8), Vector3(0.0, 2.0, -0.5)],
	"bench-west": [Vector3(1.5, 0.9, 0.5), Vector3(0.0, 0.45, 0.0)],
	"bench-east": [Vector3(1.5, 0.9, 0.5), Vector3(0.0, 0.45, 0.0)],
	"cafe-table": [Vector3(1.0, 1.0, 1.0), Vector3(0.0, 0.5, 0.0)],
	"popcorn-cart": [Vector3(1.4, 1.5, 1.1), Vector3(0.0, 0.75, 0.0)],
	"jukebox": [Vector3(0.9, 1.7, 0.65), Vector3(0.0, 0.85, 0.04)],
	"luggage-cart": [Vector3(1.9, 1.1, 0.85), Vector3(0.25, 0.55, 0.0)],
	"picnic-table": [Vector3(1.7, 0.8, 1.5), Vector3(0.0, 0.4, 0.0)],
	"storm-hut": [Vector3(2.9, 2.6, 2.6), Vector3(0.0, 1.3, 0.05)],
	"hay-bale": [Vector3(0.95, 0.6, 0.5), Vector3(0.0, 0.3, 0.0)],
	"outcrop-big": [Vector3(2.2, 1.3, 1.8), Vector3(0.0, 0.65, 0.0)],
	"outcrop-small": [Vector3(1.5, 0.55, 1.2), Vector3(0.0, 0.28, 0.0)],
	"tyre-stack": [Vector3(0.7, 1.0, 0.7), Vector3(0.0, 0.5, 0.0)],
	"drinking-fountain": [Vector3(0.6, 1.1, 0.6), Vector3(0.0, 0.55, 0.0)],
	"iris-planter": [Vector3(1.3, 0.8, 0.64), Vector3(0.0, 0.4, 0.0)],
	"weather-mast": [Vector3(0.6, 2.0, 0.6), Vector3(0.0, 1.0, 0.0)],
	"busker-stage": [Vector3(2.6, 0.42, 2.0), Vector3(0.0, 0.21, 0.2)],
	"rock-arch": [Vector3(7.0, 2.1, 1.6), Vector3(0.0, 3.35, 0.0)],
	"log-bench": [Vector3(1.7, 0.6, 0.45), Vector3(0.0, 0.3, 0.0)],
	"limestone-shelf": [Vector3(3.0, 1.2, 1.8), Vector3(0.0, 0.6, 0.0)],
}
## The Wind Arch's legs, from its middle (m), and the box that blocks round each: the tamer walks through the
## opening between them. The kit gives a landmark one box, and fades the landmark when that box hides the tamer: the
## arch's own is its span, over the tamer's head (BLOCKS), and each leg's belongs to a fallen stone at its foot.
const ARCH_LEGS: Array[Vector2] = [Vector2(-2.8, 0.0), Vector2(2.8, 0.0)]
const ARCH_LEG: Vector3 = Vector3(1.6, 2.4, 1.7)
## Models that stand against a landmark on purpose (docs/world-kit.md "against"): the
## popcorn cart by the theatre, the luggage cart on the depot's platform, the hay by Dot's mill.
const AGAINST: Array[String] = ["popcorn-cart", "luggage-cart", "hay-bale"]
## A split-rail fence run blocks as one box along its whole length (carried by its first piece), so
## its pieces do not count as blockers crowding each other.
const FENCE_HEIGHT: float = 1.1
const FENCE_THICK: float = 0.4
## Trunks that block (the kit's trees): radius by kind.
const TRUNKS: Dictionary[String, float] = {"oak": 0.45, "pine-bent": 0.4, "lightning-tree": 0.6, "walnut": 0.45}

## Sets: the small pieces that never block or move, joined into one model per set and area (built by
## blender/build_sets.py from set_items(), in the place's own coordinates, so the game sets each at
## (0, 0, 0)). Each distinct prop model costs its own draw calls (and its shadow's) wherever the camera
## looks; a set costs one model's. A set spread over the whole place is drawn whole wherever any of it shows,
## so the big ones are cut by AREAS. make_place.gd writes blender/sets.json, which build_sets.py reads.
## Only the lamps' set casts shadows (SHADOWED; each set's .import turns the others' off): the low pieces'
## shadows cost more triangles than they show.
const SETS: Dictionary[String, Array] = {
	"set-lamps": ["lamp-west", "lamp-east", "traffic-signal", "string-lights-street", "string-lights-busker", "light-pole"],
	"set-street": ["hydrant-west", "hydrant-east", "parking-meter", "mailbox", "line-disc", "music-star", "drain-grate",
			"banner-west", "banner-east"],
	# the line runs the street's whole length, so it is a set of its own: in another, it would keep that
	# one in every view.
	"set-line": ["line-strip"],
	"set-edge": ["wall-piece", "wall-pier", "railing-piece", "ledge-low", "ledge-high"],
	"set-small": ["record-crate", "chalkboard-songs", "chalkboard-sing", "rope-post", "rope", "pit-barrier", "cafe-chair",
			"bike-rack", "speaker-box", "mic-stand", "guitar-case", "station-clock", "timetable-board", "feed-sack",
			"photo-sign", "instrument-box", "dogwood", "redbud"],
	"set-park": ["car-red", "car-blue", "car-mint", "car-gold", "car-cream", "planter-west", "planter-east", "park-sign"],
	"set-wild": ["edging-stone", "flowers-goldenrod", "flowers-chicory", "flowers-lace", "sumac", "trail-sign", "walnut-drop",
			"walnut-basket", "whirligig-red", "whirligig-blue", "storm-glass-big", "storm-glass-small", "trail-lantern",
			"lightning-rod", "foot-bridge", "map-board", "mushroom-stump", "reeds", "tuft-green", "tuft-gold", "fern",
			"shrub-berry", "shrub-azalea"],
}
## The areas a set is cut into: {set: {suffix: area}} (x, z); a piece joins the first area that holds it.
const AREAS: Dictionary[String, Dictionary] = {
	"set-lamps": {"-south": Rect2(-21.0, 5.0, 42.0, 21.0), "-north": Rect2(-21.0, -8.0, 42.0, 13.0),
			"-gate": Rect2(-21.0, -17.0, 42.0, 9.0)},
	"set-street": {"-south": Rect2(-21.0, 5.0, 42.0, 21.0), "-north": Rect2(-21.0, -8.0, 42.0, 13.0),
			"-gate": Rect2(-21.0, -17.0, 42.0, 9.0)},
	"set-edge": {"-south": Rect2(-21.0, 8.5, 42.0, 8.5), "-mid": Rect2(-21.0, -5.0, 42.0, 13.5),
			"-north": Rect2(-21.0, -16.6, 42.0, 11.6), "-west-1": Rect2(-21.0, -23.0, 21.0, 7.0), "-west-2": Rect2(-21.0, -35.0, 21.0, 12.0),
			"-west-3": Rect2(-21.0, -47.0, 21.0, 12.0), "-west-4": Rect2(-21.0, -57.0, 21.0, 10.0),
			"-east-1": Rect2(0.0, -23.0, 21.0, 7.0), "-east-2": Rect2(0.0, -35.0, 21.0, 12.0),
			"-east-3": Rect2(0.0, -47.0, 21.0, 12.0), "-east-4": Rect2(0.0, -57.0, 21.0, 10.0)},
	"set-small": {"-south": Rect2(-16.0, 8.5, 32.0, 7.5), "-mid": Rect2(-16.0, 0.0, 32.0, 8.5),
			"-north": Rect2(-16.0, -8.0, 32.0, 8.0),
			"-gate": Rect2(-16.0, -16.0, 32.0, 8.0)},
	"set-wild": {"-west-1": Rect2(-20.0, -23.0, 20.0, 7.0), "-west-2": Rect2(-20.0, -35.0, 20.0, 12.0),
			"-west-3": Rect2(-20.0, -47.0, 20.0, 12.0), "-west-4": Rect2(-20.0, -56.0, 20.0, 9.0),
			"-east-1": Rect2(0.0, -23.0, 20.0, 7.0), "-east-2": Rect2(0.0, -35.0, 20.0, 12.0),
			"-east-3": Rect2(0.0, -47.0, 20.0, 12.0), "-east-4": Rect2(0.0, -56.0, 20.0, 9.0)},
}
const SHADOWED: Array[String] = ["set-lamps-south", "set-lamps-north", "set-lamps-gate"]


## Every set model's name: each set, or its areas' ("set-wild-west-1").
static func set_models() -> Array[String]:
	var out: Array[String] = []
	for set_name: String in SETS:
		if AREAS.has(set_name):
			for area: String in AREAS[set_name]:
				out.append(set_name + area)
		else:
			out.append(set_name)
	return out


## The set model the piece `name` at `spot` joins ("" for none).
static func set_model_of(name: String, spot: Vector2) -> String:
	var set_name: String = set_of(name)
	for area: String in AREAS.get(set_name, {}):
		if (AREAS[set_name][area] as Rect2).has_point(spot):
			return set_name + area
	return set_name


## The set a model joins ("" for none: it stays a prop of its own).
static func set_of(name: String) -> String:
	for set_name: String in SETS:
		if name in SETS[set_name]:
			return set_name
	return ""


## Every placed piece as [name, spot, turn, scale]: the scenes, the wild, the edge and the street's
## flat pieces (the fences, the trees and the landmarks aside). `path`: the wild path the edging stones
## follow (PlaceMaps' own when empty; place() hands in its base's).
static func placed(path: Array = []) -> Array[Array]:
	var out: Array[Array] = []
	for item: Array in all_props():
		out.append([item[0], item[1], item[2], 1.0])
	out.append_array(edge_pieces())
	for item: Array in street_pieces():
		out.append([item[0], item[1], item[2], 1.0])
	for spot: Array in edging(path if not path.is_empty() else PlaceMaps.PLACES["galecrest"]["wild_path"]):
		out.append(["edging-stone", spot[0], spot[1], 1.0])
	out.append_array(undergrowth(path if not path.is_empty() else PlaceMaps.PLACES["galecrest"]["wild_path"]))
	var floor_at: Vector2 = (GATE["at"] as Vector2) + Vector2(0.0, StarGate.FLOOR_AT)
	return out.filter(func(item: Array) -> bool: return (item[1] as Vector2).distance_to(floor_at) > GATE_CLEAR)


## The pieces of set model `set_name` (one of set_models()): [name, spot, turn, scale].
static func set_items(set_name: String) -> Array[Array]:
	return placed().filter(func(item: Array) -> bool: return set_model_of(item[0], item[1]) == set_name)


## sets.json's whole text: {set: [[name, x, z, turn, scale], ...]} (build_sets.py reads it).
static func sets_json() -> String:
	var blocks: PackedStringArray = []
	for set_name: String in set_models():
		var rows: PackedStringArray = []
		for item: Array in set_items(set_name):
			rows.append("\t\t" + JSON.stringify([item[0], snappedf((item[1] as Vector2).x, 0.001),
					snappedf((item[1] as Vector2).y, 0.001), snappedf(float(item[2]), 0.001), float(item[3])]))
		blocks.append("\t%s: [\n%s\n\t]" % [JSON.stringify(set_name), ",\n".join(rows)])
	return "{\n%s\n}\n" % ",\n".join(blocks)


## The people of Galecrest (data/story chapter4's ids): their hats. Tuck's scarf sits at the neck. Dot's lies on the hair.
const HATS: Dictionary[String, Array] = {
	"dot": ["hat-straw", Vector3(0.0, 1.626, 0.0)], "breeze": ["hat-checker-cap", Vector3.INF], "kite": ["hat-beret", Vector3.INF],
	"tuck": ["hat-scarf", Vector3(0.0, 1.12, 0.0)], "skye": ["hat-hood", Vector3.INF],
	"gusty": ["hat-back-cap", Vector3.INF],
}


static func model(name: String) -> String:
	return MODELS + name + ".glb"


## A placed model as the kit takes it: [path, spot, turn], or {model, at, turn, scale, block, block_at}
## for one that blocks or is sized.
static func kit_prop(name: String, spot: Vector2, turn: float, size: float = 1.0) -> Variant:
	if not BLOCKS.has(name) and is_equal_approx(size, 1.0):
		return [model(name), spot, turn]
	var entry: Dictionary = {"model": model(name), "at": spot, "turn": turn}
	if not is_equal_approx(size, 1.0):
		entry["scale"] = size
	if BLOCKS.has(name):
		entry["block"] = (BLOCKS[name][0] as Vector3) * size
		entry["block_at"] = (BLOCKS[name][1] as Vector3) * size
		if name in AGAINST:
			entry["against"] = true
	return entry


## The split-rail fence runs (FENCES), a 1.6 m piece at a time along each, all turned along the run;
## the first piece of a run carries the run's one blocking box.
static func fences() -> Array:
	var out: Array = []
	for run: Array in FENCES:
		var a: Vector2 = run[0]
		var b: Vector2 = run[1]
		var length: float = a.distance_to(b)
		var n: int = maxi(1, int(round(length / 1.6)))
		var turn: float = rad_to_deg(atan2(-(b - a).y, (b - a).x))
		for k: int in n:
			var spot: Vector2 = a.lerp(b, (k + 0.5) / n)
			if k == 0:
				out.append({"model": model("split-rail-fence"), "at": spot, "turn": turn,
						"block": Vector3(length, FENCE_HEIGHT, FENCE_THICK),
						"block_at": Vector3(length / 2.0 - length * 0.5 / n, FENCE_HEIGHT / 2.0, 0.0)})
			else:
				out.append([model("split-rail-fence"), spot, turn])
	return out


## The edge pieces over the hedge line: the town wall (west, east and the north halves), its piers,
## the south railing and the wild's limestone ledges: [name, spot, turn, scale].
static func edge_pieces() -> Array[Array]:
	var out: Array[Array] = []
	for k: int in 17:
		var z: float = -16.0 + 2.0 * k
		out.append([WALL_PIECE, Vector2(-16.0, z), 90.0, 1.0])
		out.append([WALL_PIECE, Vector2(16.0, z), 90.0, 1.0])
		out.append([RAILING_PIECE, Vector2(z, 16.0), 0.0, 1.0])
	for k: int in 9:
		var x: float = 3.2 + 2.0 * k
		out.append([WALL_PIECE, Vector2(-x, -16.0), 0.0, 1.0])
		out.append([WALL_PIECE, Vector2(x, -16.0), 0.0, 1.0])
	for p: Vector2 in PIERS:
		out.append(["wall-pier", p, 0.0, PIER_SCALE])
	for k: int in 13:
		var z: float = -17.5 - 3.0 * k
		out.append(["ledge-low" if k % 2 == 0 else "ledge-high", Vector2(-20.0, z), 90.0 + 180.0 * (k % 2), 1.0])
		out.append(["ledge-high" if k % 2 == 0 else "ledge-low", Vector2(20.0, z), 270.0 - 180.0 * (k % 2), 1.0])
	for k: int in 14:
		out.append(["ledge-low" if k % 3 else "ledge-high", Vector2(-19.5 + 3.0 * k, -56.0), 180.0 * (k % 2), 1.0])
	return out


## The street's flat pieces and the string lights: [name, spot, turn].
static func street_pieces() -> Array[Array]:
	var out: Array[Array] = []
	var z: float = -15.0
	while z < 15.5:
		var clear: float = clear_of_marks(z)
		if is_finite(clear):
			out.append(["line-disc", Vector2(0.0, clear), 0.0])
		z += DISC_STEP
	out.append(["line-strip", Vector2.ZERO, 0.0])
	for p: Vector2 in STARS:
		out.append(["music-star", p, 0.0])
	for dz: float in DRAINS_Z:
		out.append(["drain-grate", Vector2(-1.62, dz), 0.0])
		out.append(["drain-grate", Vector2(1.62, dz), 0.0])
	for string: Array in STRINGS:
		out.append([string[0], string[1], 0.0])
	return out


## The ground's painted marks: the three painted grounds (GROUNDS).
static func marks() -> Array:
	return GROUNDS.map(func(ground: Array) -> Dictionary:
		return {"at": ground[1], "size": ground[2], "colour": Color.WHITE,
				"texture": "res://assets/story/places/galecrest/textures/%s.png" % ground[0],
				"paint": "res://assets/story/places/galecrest/textures/%s-kinds.png" % ground[0]})


## The nearest z (m) to `z` on the line, within DISC_SLIDE, where a disc keeps clear of every
## mark; INF when there is none.
static func clear_of_marks(z: float) -> float:
	var shift: float = 0.0
	while shift <= DISC_SLIDE + 0.001:
		for sign: float in [1.0, -1.0]:
			var at: float = z + sign * shift
			if absf(at) <= 15.5 and not on_a_mark(Vector2(0.0, at), DISC_CLEAR):
				return at
		shift += 0.1
	return INF


## True when `spot` lies within `room` m of something painted on Line Street (PAINTED).
static func on_a_mark(spot: Vector2, room: float) -> bool:
	return PAINTED.any(func(paint: Rect2) -> bool: return paint.grow(room).has_point(spot))


## The stones at the Wind Arch's feet, each blocking its leg (ARCH_LEGS).
static func arch_legs() -> Array:
	for mark: Array in LANDMARKS:
		if mark[0] == "rock-arch":
			return ARCH_LEGS.map(func(leg: Vector2) -> Dictionary:
				return {"model": model("outcrop-small"), "at": (mark[1] as Vector2) + leg, "turn": 0.0,
						"block": ARCH_LEG, "block_at": Vector3(0.0, ARCH_LEG.y / 2.0, 0.0), "against": true})
	return []


## Every key Galecrest gives the world kit (docs/world-kit.md). `base` is PlaceMaps' own galecrest entry
## (for its look), `door_widths` each building's Door width as its model has it.
static func place(base: Dictionary, door_widths: Dictionary) -> Dictionary:
	var props: Array = []
	for item: Array in placed(base["wild_path"]):
		if set_of(item[0]).is_empty():
			props.append(kit_prop(item[0], item[1], item[2], item[3]))
	props.append_array(fences())
	props.append_array(arch_legs())
	var trees: Array = [STYLE_TREE]
	for oak: Array in OAKS:
		trees.append({"at": oak[0], "kind": model("oak"), "turn": oak[1], "size": 1.0, "radius": TRUNKS["oak"]})
	for i: int in PINES.size():
		trees.append({"at": PINES[i], "kind": model("pine-bent"), "turn": 0.0, "size": 0.9 + 0.1 * (i % 3),
				"radius": TRUNKS["pine-bent"]})
	trees.append({"at": LIGHTNING_TREE, "kind": model("lightning-tree"), "turn": 0.0, "size": 1.0,
			"radius": TRUNKS["lightning-tree"]})
	for walnut: Array in WALNUTS:
		trees.append({"at": walnut[0], "kind": model("walnut"), "turn": walnut[1], "size": 1.0, "radius": TRUNKS["walnut"]})
	var landmarks: Array = []
	for mark: Array in LANDMARKS:
		var entry: Dictionary = {"model": model(mark[0]), "at": mark[1], "turn": mark[2]}
		if BLOCKS.has(mark[0]):
			entry["block"] = BLOCKS[mark[0]][0]
			entry["block_at"] = BLOCKS[mark[0]][1]
		landmarks.append(entry)
	for backdrop: String in BACKDROPS:
		landmarks.append({"model": model(backdrop), "at": BACKDROPS[backdrop]})
	for set_name: String in set_models():
		landmarks.append({"model": model(set_name), "at": Vector2.ZERO})
	var buildings: Dictionary = {}
	for building: String in OUTSIDES:
		buildings[building] = {"model": OUTSIDES[building], "door_width": door_widths[building]}
	var look: Dictionary = (base["look"] as Dictionary).duplicate(true)
	# Wind sage, kept deep: a paler one turns almost white-green.
	look["grass"] = [Color("35602f"), Color("55803a"), Color("8f8a44")]
	# The flat strip under the wild path's painted gravel: the gravel's own ochre, so no seam shows.
	look["dirt"] = Color("937a55")
	look["tall_grass"] = Color(0.95, 0.86, 0.6)
	var people: Dictionary = {"who": {}}
	for who: String in HATS:
		var hat: Dictionary = {"hat": model(HATS[who][0])}
		if HATS[who][1] != Vector3.INF:
			hat["hat_at"] = HATS[who][1]
		people["who"][who] = hat
	var sound: String = "res://assets/story/places/galecrest/sound/%s.ogg"
	return {
		"look": look,
		"edge": "none",
		# The signpost: the miles to Fernwick and Hearthfield come from GamePlaces.MILES; its own
		# line names the street it stands on.
		"signpost": {"words": ["Line Street"]},
		"props": props,
		"rocks": WILD_ROCKS,
		"trees": trees,
		"landmarks": landmarks,
		"buildings": buildings,
		"ground": {"path": "asphalt", "colours": [Color("3a3f4b"), Color("454b58"), Color("2e323c")],
				"kerb": 0.25, "kerb_colour": Color("8f887a"), "lines": false,
				"second": Color("7c6a3a"), "second_share": 0.25, "second_size": 5.0, "marks": marks()},
		"light": {"sun": Color(1.0, 0.97, 0.92), "sun_energy": 1.0, "sun_turn": -20.0,
				"ambient": Color(0.92, 0.95, 1.08), "fog": Color(0.86, 0.92, 1.06), "fog_density": 0.45, "saturation": 1.1,
				# The neon's pools on the ground (flood-beams.glb) are one sheet, too faint at BEAM_NIGHT alone. No
				# stronger than this: the floodlights' cones are in the same mesh, and must stay soft. By eye.
				"beams": 3.0},
		"sky": {"tint": {"dawn": Color(1.0, 0.93, 0.88), "noon": Color(0.92, 0.98, 1.08),
				"dusk": Color(0.95, 0.78, 0.95), "night": Color(0.82, 0.8, 1.12)}, "clouds": Color(0.88, 0.88, 1.0)},
		"ambient": [
			{"sound": "wind", "volume": 0.4},
			{"sound": "birds", "volume": 0.1},
			{"sound": "leaves", "at": Vector2(0.0, -38.0), "reach": 14.0, "volume": 0.2},
			{"sound": "water", "at": Vector2(-10.0, -45.0), "reach": 6.0, "volume": 0.4},
			{"sound": sound % "neon-hum", "at": Vector2(0.0, 11.2), "reach": 3.0, "volume": 0.25},
			{"sound": sound % "neon-hum", "at": Vector2(-9.4, -11.5), "reach": 3.0, "volume": 0.25},
			{"sound": sound % "neon-hum", "at": Vector2(-4.3, -8.2), "reach": 3.0, "volume": 0.25},
			{"sound": sound % "busker", "at": Vector2(-8.3, 13.8), "reach": 8.0, "volume": 0.5},
			{"sound": sound % "creak-back", "at": Vector2(-14.3, -10.8), "reach": 6.0, "volume": 0.4},
			{"sound": sound % "cave-drip", "at": Vector2(-11.0, -50.0), "reach": 6.0, "volume": 0.5},
			{"sound": sound % "turbine", "at": Vector2(0.0, -56.0), "reach": 10.0, "volume": 0.3},
			{"sound": sound % "crowd-far", "at": Vector2(30.0, -10.0), "reach": 20.0, "volume": 0.35},
			{"sound": sound % "engine-far", "at": Vector2(26.0, -5.0), "reach": 16.0, "volume": 0.3},
			{"sound": sound % "train-far", "at": Vector2(0.0, 26.0), "reach": 18.0, "volume": 0.35},
			{"sound": sound % "thunder-far", "at": Vector2(0.0, -60.0), "reach": 40.0, "volume": 0.25},
		],
		"people": people,
		"gate": GATE,
	}
