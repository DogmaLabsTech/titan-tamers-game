extends RefCounted
## Shellport's own keys (place id "shellport"): merged over its entry in PlaceMaps.PLACES
## (scripts/game/place_maps.gd), a key here replacing the same key there. Every key the world kit
## knows, its default and an example: docs/world-kit.md.
## How to rebuild the models: README.md in this folder.
## Its own models and pictures are in this folder, made by blender/build_*.py (headless Blender; how
## to run each is in its header): buildings/, landmarks/, props/, plants/, marks/. Spots are metres
## from the place's middle (x east, +z south); turns are degrees.

const DIR: String = "res://assets/story/places/shellport/"
const B: String = DIR + "buildings/"
const L: String = DIR + "landmarks/"
const P: String = DIR + "props/"
const T: String = DIR + "plants/"
const M: String = DIR + "marks/"
## The blocking box of a post drawn inside a scene model (a lantern, a sign): an empty marker model.
const POST: String = P + "block.glb"
const FISHING_POST: Vector2 = Vector2(-5.6, -49.34)
## The covered bridge roof's box (from the bridge's foot): from 2.6 m (SPLIT in
## blender/build_house_marks.py, over the tamer's head) to the ridge, the bridge's length and the eaves.
const ROOF_BOX: Vector3 = Vector3(5.6, 3.3, 15.2)
const ROOF_AT: Vector3 = Vector3(0.0, 4.25, 0.0)
## The hollow log's box: its root end sticks out on one side.
const LOG_BOX: Vector3 = Vector3(2.6, 0.6, 1.0)
const LOG_AT: Vector3 = Vector3(0.06, 0.3, 0.22)
## The rowboats' colours on the Tide River (the rowboat model is pale; the tint paints it).
const TEAL: Color = Color(0.36, 0.66, 0.7)
const RED: Color = Color(0.78, 0.36, 0.28)
## The canoes' colours (the canoe model is pale; the tint paints it).
const ORANGE: Color = Color(0.92, 0.45, 0.22)
const YELLOW: Color = Color(0.97, 0.8, 0.27)

const PLACE: Dictionary = {
	"look": {
		"grass": [Color(0.24, 0.42, 0.24), Color(0.5, 0.66, 0.33), Color(0.7, 0.69, 0.44)],
		"leaves": [Color(0.1, 0.22, 0.15), Color(0.18, 0.35, 0.23), Color(0.26, 0.45, 0.3)],
		"dirt": Color(0.6, 0.55, 0.46),
		"tall_grass": Color(0.92, 1.02, 0.95),
	},
	# The town, the trail and the falls draw their own copies of the props and trees (a row is drawn whole).
	"cuts": [-16.5, -36.0],
	# What lies flat or stands no higher than the grass and reeds casts no shadow (nor does the empty blocking marker).
	"no_shadow": [POST, P + "fishing-post.glb", P + "fallen-leaves.glb", P + "lily-pads.glb", P + "trillium.glb", P + "foxfire.glb", P + "stepping-stone.glb",
			P + "river-rocks.glb", P + "driftwood.glb", T + "tuft.glb", T + "meadow.glb", T + "fern-clump.glb", T + "cattails.glb"],
	# The kit's hedges are not drawn: the town's walls and banks and the gorge's cliffs stand on their line.
	"edge": "none",
	"sea": [],
	"water": [],
	"buildings": {
		"gym": {"model": B + "gym.glb", "footprint": [8.2, 8.3, 7.95], "door": [0.0, 3.575], "door_width": 1.6, "sign": ""},
		"shop": {"model": B + "shop.glb", "footprint": [6.5, 4.9, 4.5], "door": [1.5, 1.687], "door_width": 1.0, "sign": ""},
		"home": {"model": B + "inn.glb", "footprint": [5.93, 6.2, 4.46], "door": [0.7, 1.0], "door_width": 1.0, "sign": ""},
		"medical": {"model": B + "clinic.glb", "footprint": [5.4, 8.2, 5.99], "door": [0.0, 2.0], "door_width": 1.1, "sign": ""},
		"daycare": {"sign": ""},
	},
	# The Titan Daycare on the lawn by the bridge landing, its door turned west to the landing (its stepping stones are in its model).
	"turned_houses": [["daycare", Vector2(11.1, 13.85), -90.0]],
	"landmarks": [
		{"model": L + "covered-bridge.glb", "at": Vector2(0.0, 23.0)},
		# The bridge's roof and upper walls, a landmark of their own: their box is up there (its bottom over
		# the tamer's head, so it blocks nothing) and fades the roof when it hides the tamer at the town's
		# start, as a house roof does; the deck, the lower walls and the lanterns below stay.
		{"model": L + "covered-bridge-roof.glb", "at": Vector2(0.0, 23.0), "block": ROOF_BOX, "block_at": ROOF_AT},
		# The wheel's pit stands against the gym's south wall and opens into the race, and the race's walls hold its
		# water ("against"). The pit's box (x -13.55 to -9.45) stops at the gym door step's west edge.
		{"model": L + "mill-wheel.glb", "at": Vector2(-11.4, -4.95), "block": Vector3(4.1, 1.2, 1.5), "block_at": Vector3(-0.1, 0.6, 0.15), "against": true},
		{"model": L + "millrace.glb", "at": Vector2(-14.25, 1.0), "block": Vector3(1.5, 1.2, 32.0), "block_at": Vector3(0.0, 0.6, -1.0), "against": true},
		{"model": L + "bandstand.glb", "at": Vector2(-3.6, 4.4), "block": Vector3(3.1, 1.5, 3.1)},
		# Captain Pim stands at the market's west end (3.0, -11.0): its box starts 0.6 m east of him.
		{"model": L + "market.glb", "at": Vector2(8.3, -12.2), "block": Vector3(11.3, 2.4, 1.9), "block_at": Vector3(0.95, 1.2, 0.1)},
		{"model": L + "town-edges.glb", "at": Vector2(0.0, 0.0)},
		# The arch to the gorge: its box is its crossbar and sign, over the tamer's head, so they fade over the tamer.
		{"model": L + "trail-arch.glb", "at": Vector2(0.0, -16.0), "block": Vector3(6.6, 1.05, 0.6), "block_at": Vector3(0.0, 3.08, 0.0)},
		{"model": L + "river-shores.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": L + "town-dressing.glb", "at": Vector2(0.0, 0.0)},
		{"model": L + "blockhouse.glb", "at": Vector2(13.5, -30.5), "block": Vector3(3.7, 3.0, 3.7)},
		# The trestle's box is up at its deck: it blocks nothing on the ground, and it lets the deck
		# fade when it hides the tamer walking under it.
		{"model": L + "trestle.glb", "at": Vector2(0.0, -42.0)},
		{"model": L + "trestle-deck.glb", "at": Vector2(0.0, -42.0), "block": Vector3(42.0, 0.6, 2.4), "block_at": Vector3(0.0, 6.3, 0.0)},
		{"model": L + "gorge-cliffs.glb", "at": Vector2(0.0, 0.0)},
		{"model": L + "gorge-dressing.glb", "at": Vector2(0.0, 0.0)},
		{"model": L + "valley.glb", "at": Vector2(0.0, 0.0)},
		# The plants no one walks among, which cast no shadow: the banks' rhododendrons and laurels, the Tide River's far
		# side, the valley's forest past the edges (each stretch a mesh of its own, so a view draws what it sees).
		{"model": L + "bank-plants.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": L + "valley-forest.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		# Main Street's cedar boardwalk (flush on the ground: walked over, never blocks).
		{"model": L + "boardwalk.glb", "at": Vector2(0.0, 0.0)},
		# The gorge's scenes (W8 to W11 below: the old mill's ruins, the fishing dock and rowboat, the rope
		# bridge, the rope swing, the beaver lodge) and the mist over its water and the Tide River's. What blocks
		# in them is the posts below; the mist is see-through and casts no shadow.
		# Models of their own, so a view draws only the scenes it sees.
		{"model": L + "gorge-scenes.glb", "at": Vector2(0.0, 0.0)},
		# The rope bridge over the trail's spur: its box is up at its deck and ropes, as the trestle's.
		{"model": L + "rope-bridge.glb", "at": Vector2(0.0, 0.0), "block": Vector3(14.6, 2.1, 1.3), "block_at": Vector3(-6.5, 3.75, -51.2)},
		{"model": L + "old-mill-ruins.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": L + "swimming-hole.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		# The spring brook the trail crosses on its footbridge, in the first view of the gorge (W14 below).
		{"model": L + "spring-brook.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": L + "gorge-mist.glb", "at": Vector2(0.0, 0.0)},
		# Bridge Days' paper lanterns on the Tide River and the millrace, the lantern strings over Main Street, and their
		# light on the water at night (the gorge river's lanterns are in spring-brook, their light in gorge-mist).
		{"model": L + "river-night.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
	],
	# The star gate at the trail's end, right of the falls (StarGate): it leads to Moonwater Cove.
	"gate": {"at": Vector2(6.2, -54.7), "to": "moonwater-cove", "steps": [Vector2(1.7, -48.9), Vector2(2.7, -49.8), Vector2(3.7, -50.6)]},
	"props": [
		# A. The bridge landing.
		{"model": P + "bench-plank.glb", "at": Vector2(5.6, 14.4), "block": Vector3(1.6, 0.9, 0.6)},
		{"model": P + "bench-plank.glb", "at": Vector2(-7.0, 14.4), "block": Vector3(1.6, 0.9, 0.6)},
		{"model": P + "bike-rack.glb", "at": Vector2(3.4, 12.6), "block": Vector3(1.2, 0.8, 0.35)},
		{"model": P + "stone-planter.glb", "at": Vector2(-4.8, 14.8), "block": Vector3(1.4, 1.0, 0.8)},
		[P + "canoe.glb", Vector2(9.0, 17.1), 90.0, 1.0, ORANGE],
		[P + "canoe.glb", Vector2(12.0, 17.15), 96.0, 1.0, YELLOW],
		# Rowboats out on the Tide River, either side of the covered bridge.
		[P + "rowboat.glb", Vector2(-7.4, 20.8), 75.0, 1.0, TEAL],
		[P + "rowboat.glb", Vector2(9.6, 21.6), 102.0, 1.0, RED],
		# The posts of river-night's two lantern strings over Main Street (STRINGS in blender/build_landmarks.py).
		{"model": POST, "at": Vector2(-2.2, 8.3), "block": Vector3(0.2, 2.0, 0.2)},
		{"model": POST, "at": Vector2(2.2, 8.3), "block": Vector3(0.2, 2.0, 0.2)},
		{"model": POST, "at": Vector2(-2.2, -9.25), "block": Vector3(0.2, 2.0, 0.2)},
		{"model": POST, "at": Vector2(2.2, -9.25), "block": Vector3(0.2, 2.0, 0.2)},
		[P + "driftwood.glb", Vector2(-10.9, 17.5), 10.0],
		[P + "river-rocks.glb", Vector2(-3.4, 17.6), 40.0],
		[P + "river-rocks.glb", Vector2(15.2, 17.8), 200.0, 0.8],
		{"model": POST, "at": Vector2(-2.2, 14.6), "block": Vector3(0.45, 2.0, 0.45)},
		{"model": POST, "at": Vector2(2.2, 14.6), "block": Vector3(0.45, 2.0, 0.45)},
		{"model": POST, "at": Vector2(8.2, 14.8), "block": Vector3(0.4, 1.6, 0.4)},
		{"model": POST, "at": Vector2(3.4, 14.9), "block": Vector3(1.2, 2.0, 0.35)},
		# B. The River Shop's yard.
		{"model": P + "canoe-rack.glb", "at": Vector2(13.6, -6.6), "block": Vector3(1.2, 1.9, 3.1)},
		{"model": P + "paddle-barrel.glb", "at": Vector2(12.6, -3.6), "block": Vector3(0.65, 1.5, 0.65)},
		{"model": POST, "at": Vector2(11.5, -3.3), "block": Vector3(0.75, 1.0, 0.55)},
		{"model": P + "minnow-tank.glb", "at": Vector2(5.9, -3.4), "block": Vector3(1.0, 0.8, 0.6)},
		{"model": P + "crate-stack.glb", "at": Vector2(13.9, -9.6), "block": Vector3(1.25, 1.3, 0.65)},
		{"model": P + "crate.glb", "at": Vector2(12.4, -9.8), "turn": 20.0, "block": Vector3(0.6, 0.6, 0.6)},
		{"model": P + "rod-rack.glb", "at": Vector2(7.6, -3.55), "block": Vector3(1.0, 1.5, 0.3)},
		# C. The mill yard.
		{"model": P + "millstone.glb", "at": Vector2(-3.9, -6.4), "turn": 90.0, "block": Vector3(1.1, 1.1, 0.3)},
		{"model": P + "flour-sacks.glb", "at": Vector2(-3.2, -8.35), "block": Vector3(1.1, 0.7, 0.7)},
		{"model": P + "hand-cart.glb", "at": Vector2(-3.2, -10.6), "block": Vector3(1.0, 1.0, 1.6)},
		{"model": P + "hay-bale.glb", "at": Vector2(-3.4, -12.8), "block": Vector3(1.1, 0.75, 0.72)},
		{"model": POST, "at": Vector2(-6.2, -4.9), "block": Vector3(0.3, 2.0, 0.3)},
		{"model": POST, "at": Vector2(-2.2, -6.0), "block": Vector3(0.45, 2.0, 0.45)},
		# D. The inn's porch and yard.
		{"model": P + "firewood-stack.glb", "at": Vector2(12.5, 3.8), "turn": 90.0, "block": Vector3(1.5, 0.9, 0.7)},
		{"model": P + "mailbox.glb", "at": Vector2(11.8, 8.0), "block": Vector3(0.3, 1.4, 0.45)},
		{"model": P + "picnic-table.glb", "at": Vector2(13.8, 6.2), "turn": 90.0, "block": Vector3(1.8, 0.8, 1.6)},
		{"model": P + "rain-barrel.glb", "at": Vector2(11.9, 1.9), "block": Vector3(0.66, 1.0, 0.66)},
		{"model": POST, "at": Vector2(13.0, 1.3), "block": Vector3(0.45, 2.0, 0.45)},
		# E. The clinic's garden.
		{"model": P + "herb-bed.glb", "at": Vector2(-12.2, 3.0), "block": Vector3(0.9, 0.7, 2.0)},
		{"model": P + "herb-bed.glb", "at": Vector2(-12.2, 5.8), "block": Vector3(0.9, 0.7, 2.0)},
		{"model": P + "rain-barrel.glb", "at": Vector2(-12.0, 1.1), "block": Vector3(0.66, 1.0, 0.66)},
		{"model": P + "bench-plank.glb", "at": Vector2(-4.0, 7.9), "block": Vector3(1.6, 0.9, 0.6)},
		{"model": P + "bicycle.glb", "at": Vector2(-4.0, 1.2), "block": Vector3(1.5, 1.0, 0.45)},
		# The lantern drawn at (-13.0, 0.95): its box sits 0.1 m east, clear of the race's wall and the barrel.
		{"model": POST, "at": Vector2(-12.9, 0.95), "block": Vector3(0.4, 2.0, 0.4)},
		# F. The Bridge Days market (the stalls, kettle and bunting are its landmark).
		{"model": P + "hay-bale.glb", "at": Vector2(12.6, -14.85), "block": Vector3(1.1, 0.75, 0.72)},
		{"model": P + "hay-bale.glb", "at": Vector2(2.6, -14.8), "turn": 8.0, "block": Vector3(1.1, 0.75, 0.72)},
		{"model": P + "crate-stack.glb", "at": Vector2(6.0, -14.4), "block": Vector3(1.25, 1.3, 0.65)},
		{"model": POST, "at": Vector2(-2.1, -3.2), "block": Vector3(0.2, 2.0, 0.2)},
		{"model": POST, "at": Vector2(2.1, -3.2), "block": Vector3(0.2, 2.0, 0.2)},
		# G. The picnic green by the bandstand.
		{"model": P + "picnic-table.glb", "at": Vector2(3.8, 2.4), "block": Vector3(1.8, 0.8, 1.6)},
		{"model": P + "picnic-table.glb", "at": Vector2(3.8, 5.4), "block": Vector3(1.8, 0.8, 1.6)},
		{"model": P + "heron-fountain.glb", "at": Vector2(3.0, 7.2), "block": Vector3(1.1, 1.2, 1.1)},
		{"model": POST, "at": Vector2(2.2, 5.0), "block": Vector3(0.45, 2.0, 0.45)},
		# H. The millrace walk (its rail is the millrace's own).
		{"model": POST, "at": Vector2(-12.35, -3.0), "block": Vector3(1.0, 2.0, 0.35)},
		# Fallen sycamore leaves, cattails on the Tide River's bank.
		[P + "fallen-leaves.glb", Vector2(-11.9, 14.2), 0.0, 1.2],
		[P + "fallen-leaves.glb", Vector2(13.6, 14.0), 70.0, 1.1],
		[P + "fallen-leaves.glb", Vector2(14.2, -1.8), 140.0, 1.0],
		[T + "cattails.glb", Vector2(-12.0, 17.6), 0.0],
		[T + "cattails.glb", Vector2(4.6, 17.7), 60.0],
		[T + "cattails.glb", Vector2(14.6, 17.5), 120.0],
		# W1 the trailhead.
		{"model": P + "bench-plank.glb", "at": Vector2(-3.0, -20.4), "block": Vector3(1.6, 0.9, 0.6)},
		{"model": POST, "at": Vector2(-3.0, -18.4), "block": Vector3(1.5, 2.0, 0.4)},
		# W3 the fishing spot and W4 the shoals.
		{"model": POST, "at": Vector2(-2.9, -45.4), "block": Vector3(0.3, 1.3, 0.3)},
		{"model": POST, "at": Vector2(-12.6, -36.4), "block": Vector3(0.3, 1.3, 0.3)},
		[P + "stepping-stone.glb", Vector2(-11.8, -37.6), 0.0],
		[P + "stepping-stone.glb", Vector2(-10.69, -37.42), 71.0],
		[P + "stepping-stone.glb", Vector2(-9.57, -37.63), 142.0],
		[P + "stepping-stone.glb", Vector2(-8.46, -37.51), 213.0],
		[P + "stepping-stone.glb", Vector2(-7.34, -37.28), 284.0],
		[P + "stepping-stone.glb", Vector2(-6.23, -37.47), 355.0],
		[P + "stepping-stone.glb", Vector2(-5.11, -37.42), 66.0],
		[P + "stepping-stone.glb", Vector2(-4.0, -37.15), 137.0],
		[P + "heron.glb", Vector2(-6.3, -39.0), 20.0],
		[T + "cattails.glb", Vector2(-10.6, -33.5), 0.0],
		[T + "cattails.glb", Vector2(-4.6, -40.4), 50.0],
		[T + "cattails.glb", Vector2(-11.2, -48.4), 100.0],
		[T + "cattails.glb", Vector2(-11.5, -40.5), 150.0],
		[T + "cattails.glb", Vector2(-5.6, -45.5), 200.0],
		[T + "fern-clump.glb", Vector2(-11.9, -55.2), 0.0, 1.3],
		[T + "fern-clump.glb", Vector2(-4.4, -55.6), 90.0, 1.2],
		[T + "fern-clump.glb", Vector2(-16.4, -21.8), 30.0, 1.1],
		[P + "fallen-leaves.glb", Vector2(-5.4, -28.5), 30.0, 1.0],
		# W5 the old fort: the palisade (open to the west), flag pole, campfire, log seats, gate sign.
		[P + "palisade.glb", Vector2(10.0, -26.0), 0.0],
		[P + "palisade.glb", Vector2(12.0, -26.0), 0.0],
		[P + "palisade.glb", Vector2(14.0, -26.0), 0.0],
		[P + "palisade.glb", Vector2(16.0, -26.0), 0.0],
		[P + "palisade.glb", Vector2(17.0, -27.0), 90.0],
		[P + "palisade.glb", Vector2(17.0, -29.0), 90.0],
		[P + "palisade.glb", Vector2(17.0, -31.0), 90.0],
		[P + "palisade.glb", Vector2(17.0, -33.0), 90.0],
		[P + "palisade.glb", Vector2(17.0, -35.0), 90.0],
		[P + "palisade.glb", Vector2(10.0, -36.0), 180.0],
		[P + "palisade.glb", Vector2(12.0, -36.0), 180.0],
		[P + "palisade.glb", Vector2(14.0, -36.0), 180.0],
		[P + "palisade.glb", Vector2(16.0, -36.0), 180.0],
		# The palisade's walls block as three boxes, apart at the corners (a gap no one fits through).
		{"model": POST, "at": Vector2(12.7, -26.0), "block": Vector3(7.4, 3.0, 0.4)},
		{"model": POST, "at": Vector2(17.0, -31.0), "block": Vector3(0.4, 3.0, 8.4)},
		{"model": POST, "at": Vector2(12.7, -36.0), "block": Vector3(7.4, 3.0, 0.4)},
		{"model": POST, "at": Vector2(10.0, -27.5), "block": Vector3(0.25, 2.0, 0.25)},
		{"model": POST, "at": Vector2(7.0, -31.5), "block": Vector3(0.9, 0.6, 0.9)},
		{"model": POST, "at": Vector2(8.6, -29.0), "block": Vector3(0.4, 1.6, 1.3)},
		{"model": P + "log-seat.glb", "at": Vector2(5.4, -30.0), "turn": 40.0, "block": Vector3(1.4, 0.45, 0.45)},
		{"model": P + "log-seat.glb", "at": Vector2(8.6, -33.0), "turn": 40.0, "block": Vector3(1.4, 0.45, 0.45)},
		# W6 the trestle: a stone pad under each leg (the four at x -9.6 and -6.4 stand in the river), and its sign.
		{"model": P + "footing.glb", "at": Vector2(-16.0, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(-16.0, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(-12.8, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(-12.8, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(-9.6, -43.55), "block": Vector3(0.7, 2.0, 0.7), "against": true},
		{"model": P + "footing.glb", "at": Vector2(-9.6, -40.45), "block": Vector3(0.7, 2.0, 0.7), "against": true},
		{"model": P + "footing.glb", "at": Vector2(-6.4, -43.55), "block": Vector3(0.7, 2.0, 0.7), "against": true},
		{"model": P + "footing.glb", "at": Vector2(-6.4, -40.45), "block": Vector3(0.7, 2.0, 0.7), "against": true},
		{"model": P + "footing.glb", "at": Vector2(-3.2, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(-3.2, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(6.4, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(6.4, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(9.6, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(9.6, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(12.8, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(12.8, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(16.0, -43.55), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": P + "footing.glb", "at": Vector2(16.0, -40.45), "block": Vector3(0.7, 2.0, 0.7)},
		{"model": POST, "at": Vector2(4.6, -41.0), "block": Vector3(1.0, 1.3, 0.3)},
		# W7 the falls' overlook.
		{"model": P + "bench-plank.glb", "at": Vector2(-0.6, -53.4), "turn": 180.0, "block": Vector3(1.6, 0.9, 0.6)},
		{"model": POST, "at": Vector2(-2.22, -54.95), "block": Vector3(3.96, 1.3, 0.35)},
		# W8 the swimming hole: the rope swing hangs from the leaning sycamore (swimming-hole); river stones,
		# driftwood and lily pads in the still water by the bank.
		[P + "river-rocks.glb", Vector2(-9.4, -27.8), 20.0],
		[P + "river-rocks.glb", Vector2(-8.4, -31.4), 140.0, 0.8],
		[P + "driftwood.glb", Vector2(-16.6, -29.4), 70.0],
		[P + "lily-pads.glb", Vector2(-12.4, -21.2), 0.0],
		[P + "stump-mushrooms.glb", Vector2(-16.0, -23.4), 30.0],
		# W9 the beaver lodge against the west bank (its land side blocks).
		{"model": POST, "at": Vector2(-15.4, -25.0), "block": Vector3(0.8, 1.0, 1.6)},
		# W10 the fishing dock (gorge-scenes): a creel and net, a lantern at the dock's foot.
		# The fish sign stands against the water at the north end of the dock.
		{"model": P + "fishing-post.glb", "at": FISHING_POST, "turn": 35.0, "block": Vector3(0.2, 1.1, 0.2), "against": true},
		{"model": P + "creel.glb", "at": Vector2(-5.0, -45.9), "turn": 20.0, "block": Vector3(0.5, 1.2, 0.4)},
		{"model": P + "lantern-post.glb", "at": Vector2(-4.4, -47.2), "block": Vector3(0.3, 2.2, 0.3)},
		[P + "lily-pads.glb", Vector2(-8.8, -51.8), 60.0],
		[P + "lily-pads.glb", Vector2(-6.6, -53.4), 200.0, 0.8],
		[P + "river-rocks.glb", Vector2(-10.4, -48.6), 90.0, 0.9],
		# W11 the old mill's ruins (old-mill-ruins): its walls, wheel and millstone block as boxes apart
		# at the corners (the north wall's box runs on past the east wall's, 0.55 m from it: narrower
		# than the tamer, 0.7 m across); a mushroom stump, trilliums, a hollow log and ferns round them.
		{"model": POST, "at": Vector2(13.825, -51.5), "block": Vector3(6.05, 2.4, 0.7)},
		{"model": POST, "at": Vector2(16.22, -48.1), "block": Vector3(1.25, 2.0, 5.0)},
		{"model": POST, "at": Vector2(11.0, -50.07), "block": Vector3(0.6, 1.0, 1.35)},
		{"model": POST, "at": Vector2(13.0, -48.2), "block": Vector3(1.3, 1.3, 0.45)},
		{"model": POST, "at": Vector2(10.7, -47.0), "block": Vector3(0.3, 1.2, 0.3)},
		{"model": P + "hollow-log.glb", "at": Vector2(13.6, -53.6), "turn": 8.0, "block": LOG_BOX, "block_at": LOG_AT},
		# The same hollow log by the trailhead's grass.
		{"model": P + "hollow-log.glb", "at": Vector2(12.0, -18.3), "turn": 80.0, "block": LOG_BOX, "block_at": LOG_AT},
		[P + "stump-mushrooms.glb", Vector2(11.4, -45.6), 0.0],
		[P + "trillium.glb", Vector2(12.4, -44.9), 0.0],
		[P + "trillium.glb", Vector2(14.6, -46.4), 120.0, 0.9],
		[T + "fern-clump.glb", Vector2(10.6, -52.6), 20.0, 1.2],
		[T + "fern-clump.glb", Vector2(17.6, -46.4), 140.0, 1.1],
		# The rope bridge's posts on their rocks, at both rims (its deck is high over the trail's spur).
		{"model": POST, "at": Vector2(-13.8, -51.2), "block": Vector3(1.6, 1.5, 1.8)},
		{"model": POST, "at": Vector2(0.8, -51.2), "block": Vector3(1.6, 1.5, 1.8)},
		# W12 the trail's markers, and lantern posts whose glass glows at night (each with its pool of light).
		{"model": P + "trail-blaze.glb", "at": Vector2(-1.9, -22.0), "turn": 15.0, "block": Vector3(0.3, 1.3, 0.3)},
		{"model": P + "trail-blaze.glb", "at": Vector2(-0.2, -29.6), "turn": -10.0, "block": Vector3(0.3, 1.3, 0.3)},
		{"model": P + "trail-blaze.glb", "at": Vector2(4.2, -35.8), "turn": 200.0, "block": Vector3(0.3, 1.3, 0.3)},
		# The glade by the trail: an old stump with toadstools, sycamore leaves blown over the trail.
		{"model": P + "stump-mushrooms.glb", "at": Vector2(-2.4, -32.2), "turn": 70.0, "block": Vector3(0.6, 0.5, 0.6)},
		[P + "fallen-leaves.glb", Vector2(-3.4, -24.8), 100.0, 1.1],
		[P + "fallen-leaves.glb", Vector2(3.0, -29.4), 250.0, 1.0],
		[P + "trillium.glb", Vector2(-2.8, -24.6), 160.0, 0.9],
		{"model": P + "lantern-post.glb", "at": Vector2(2.2, -19.0), "turn": 180.0, "block": Vector3(0.3, 2.2, 0.3)},
		{"model": P + "lantern-post.glb", "at": Vector2(4.6, -33.4), "turn": 180.0, "block": Vector3(0.3, 2.2, 0.3)},
		{"model": P + "lantern-post.glb", "at": Vector2(-0.6, -43.6), "block": Vector3(0.3, 2.2, 0.3)},
		# W14 the spring brook (spring-brook): the spring's boulders and the footbridge's rails block; ferns,
		# cattails and trilliums along it; foxfire on old wood, glowing teal at night.
		{"model": POST, "at": Vector2(7.87, -25.12), "block": Vector3(1.56, 1.0, 1.56)},
		# The footbridge's rails (the east one's block stands 0.2 m out, to keep the trail's full width clear).
		{"model": POST, "at": Vector2(3.6, -26.83), "turn": -15.9, "block": Vector3(0.16, 1.0, 2.1)},
		{"model": POST, "at": Vector2(-0.55, -27.97), "turn": -15.9, "block": Vector3(0.16, 1.0, 2.1)},
		[T + "fern-clump.glb", Vector2(6.3, -25.1), 15.0, 1.2],
		[T + "fern-clump.glb", Vector2(4.5, -28.2), 80.0, 1.3],
		[T + "fern-clump.glb", Vector2(-2.6, -25.7), 140.0, 1.1],
		[T + "fern-clump.glb", Vector2(-4.3, -27.9), 200.0, 1.2],
		[T + "cattails.glb", Vector2(5.4, -25.7), 30.0, 0.8],
		[T + "cattails.glb", Vector2(-1.3, -25.9), 110.0, 0.8],
		[T + "cattails.glb", Vector2(-5.9, -26.4), 170.0, 0.9],
		[P + "foxfire.glb", Vector2(-3.1, -31.6), 30.0, 1.1],
		[P + "foxfire.glb", Vector2(5.0, -26.2), 200.0, 1.1],
		[P + "foxfire.glb", Vector2(3.9, -37.0), 120.0, 1.1],
		[P + "foxfire.glb", Vector2(-3.9, -22.4), 320.0, 1.0],
		[P + "foxfire.glb", Vector2(12.2, -45.4), 60.0, 1.1],
		[P + "foxfire.glb", Vector2(13.2, -52.9), 10.0, 1.2],
		[P + "foxfire.glb", Vector2(-16.8, -36.0), 250.0, 1.1],
		[P + "foxfire.glb", Vector2(-2.4, -40.9), 150.0, 1.0],
		# W13 the fern glen under the cliffs, trilliums and mossy boulders.
		[T + "fern-clump.glb", Vector2(-18.8, -41.5), 0.0, 1.3],
		[T + "fern-clump.glb", Vector2(-18.4, -44.2), 70.0, 1.1],
		[T + "fern-clump.glb", Vector2(-18.6, -38.6), 150.0, 1.2],
		[T + "fern-clump.glb", Vector2(-19.0, -28.4), 220.0, 1.3],
		[T + "fern-clump.glb", Vector2(-18.8, -19.0), 300.0, 1.1],
		[T + "fern-clump.glb", Vector2(18.8, -23.8), 40.0, 1.2],
		[T + "fern-clump.glb", Vector2(18.9, -37.8), 110.0, 1.3],
		[T + "fern-clump.glb", Vector2(3.2, -55.6), 190.0, 1.2],
		[T + "fern-clump.glb", Vector2(-6.8, -55.8), 260.0, 1.1],
		[P + "trillium.glb", Vector2(-17.8, -35.6), 30.0],
		[P + "trillium.glb", Vector2(5.2, -24.4), 90.0],
		[P + "trillium.glb", Vector2(-3.2, -39.8), 200.0, 0.9],
		[P + "trillium.glb", Vector2(9.4, -44.6), 300.0],
		{"model": P + "mossy-boulder.glb", "at": Vector2(-18.1, -36.8), "turn": 40.0, "block": Vector3(1.4, 1.0, 1.4)},
		{"model": P + "mossy-boulder.glb", "at": Vector2(12.2, -38.4), "turn": 160.0, "block": Vector3(1.4, 1.0, 1.4)},
		{"model": P + "mossy-boulder.glb", "at": Vector2(17.8, -41.6), "turn": 260.0, "scale": 0.85, "block": Vector3(1.2, 0.9, 1.2)},
		{"model": P + "mossy-boulder.glb", "at": Vector2(-7.4, -25.3), "turn": 20.0, "scale": 1.3, "block": Vector3(1.9, 1.2, 1.8)},
		{"model": P + "mossy-boulder.glb", "at": Vector2(9.9, -53.2), "turn": 300.0, "scale": 1.0, "block": Vector3(1.4, 1.0, 1.4)},
		# Loose river stones along the gorge river and the Tide River, and by the trail.
		[P + "river-rocks.glb", Vector2(-5.0, -41.6), 110.0, 0.7], [P + "river-rocks.glb", Vector2(4.0, -24.4), 0.0, 0.7],
		[P + "river-rocks.glb", Vector2(-12.9, -33.8), 60.0, 0.8], [P + "river-rocks.glb", Vector2(-5.6, -48.8), 90.0, 0.9],
		[P + "river-rocks.glb", Vector2(-10.6, -21.0), 220.0, 0.9], [P + "river-rocks.glb", Vector2(6.4, 17.7), 130.0, 0.9],
		# Meadow flowers and long grass: in drifts over the gorge, along the town's walls and banks (walked through).
		[T + "meadow.glb", Vector2(-2.49, -37.42), 15.0, 1.02],
		[T + "meadow.glb", Vector2(-2.95, -37.85), 22.0, 1.14],
		[T + "meadow.glb", Vector2(-3.9, -38.45), -24.0, 0.85],
		[T + "tuft.glb", Vector2(-2.62, -38.34), -16.0, 0.84],
		[T + "tuft.glb", Vector2(-1.95, -38.38), -26.0, 1.04],
		[T + "tuft.glb", Vector2(-2.43, -36.67), -4.0, 1.11],
		[T + "meadow.glb", Vector2(7.7, -36.64), -27.0, 1.05],
		[T + "meadow.glb", Vector2(6.86, -36.41), -24.0, 0.93],
		[T + "meadow.glb", Vector2(5.13, -35.39), -12.0, 1.07],
		[T + "tuft.glb", Vector2(6.54, -35.22), -20.0, 0.95],
		[T + "tuft.glb", Vector2(4.56, -36.56), -12.0, 1.12],
		[T + "tuft.glb", Vector2(5.17, -36.33), -24.0, 0.83],
		[T + "meadow.glb", Vector2(9.24, -41.57), 26.0, 0.96],
		[T + "meadow.glb", Vector2(11.14, -41.48), 3.0, 1.18],
		[T + "meadow.glb", Vector2(10.29, -41.85), -13.0, 0.8],
		[T + "tuft.glb", Vector2(9.82, -41.18), -6.0, 1.18],
		[T + "tuft.glb", Vector2(8.27, -40.98), -28.0, 1.19],
		[T + "tuft.glb", Vector2(8.31, -41.96), -6.0, 1.01],
		[T + "meadow.glb", Vector2(-1.3, -46.39), 4.0, 1.25],
		[T + "meadow.glb", Vector2(-2.64, -46.84), -2.0, 1.19],
		[T + "meadow.glb", Vector2(-0.45, -45.12), -12.0, 1.09],
		[T + "tuft.glb", Vector2(-2.06, -47.63), -13.0, 1.06],
		[T + "tuft.glb", Vector2(-1.61, -47.1), -7.0, 1.19],
		[T + "tuft.glb", Vector2(-1.9, -44.72), -25.0, 0.92],
		[T + "meadow.glb", Vector2(8.9, -49.6), -11.0, 1.05],
		[T + "meadow.glb", Vector2(1.4, -52.0), -18.0, 1.11],
		[T + "meadow.glb", Vector2(9.4, -51.4), -17.0, 1.02],
		[T + "tuft.glb", Vector2(1.9, -52.9), 28.0, 1.18],
		[T + "tuft.glb", Vector2(1.2, -53.4), 28.0, 1.05],
		[T + "tuft.glb", Vector2(9.25, -48.6), -2.0, 0.96],
		[T + "meadow.glb", Vector2(-14.54, -41.01), 9.0, 1.22],
		[T + "meadow.glb", Vector2(-15.52, -41.27), 22.0, 0.85],
		[T + "meadow.glb", Vector2(-16.9, -40.96), -7.0, 1.08],
		[T + "tuft.glb", Vector2(-14.91, -40.31), -6.0, 0.97],
		[T + "tuft.glb", Vector2(-14.35, -40.1), 20.0, 0.82],
		[T + "tuft.glb", Vector2(-17.37, -41.52), -11.0, 1.2],
		[T + "meadow.glb", Vector2(-17.09, -27.97), -12.0, 1.04],
		[T + "meadow.glb", Vector2(-17.25, -29.81), 17.0, 0.9],
		[T + "meadow.glb", Vector2(-16.47, -30.31), -15.0, 0.96],
		[T + "tuft.glb", Vector2(-15.78, -30.85), 11.0, 1.16],
		[T + "tuft.glb", Vector2(-16.87, -31.15), -11.0, 0.96],
		[T + "tuft.glb", Vector2(-17.63, -29.18), 8.0, 1.07],
		[T + "meadow.glb", Vector2(8.3, -20.05), 26.0, 1.06],
		[T + "meadow.glb", Vector2(7.7, -18.46), -22.0, 1.19],
		[T + "meadow.glb", Vector2(7.45, -19.24), 25.0, 1.05],
		[T + "tuft.glb", Vector2(6.43, -19.62), 10.0, 1.1],
		[T + "tuft.glb", Vector2(6.87, -18.49), -18.0, 0.88],
		[T + "tuft.glb", Vector2(9.26, -18.86), 18.0, 1.02],
		[T + "meadow.glb", Vector2(-6.42, -20.63), -1.0, 1.13],
		[T + "meadow.glb", Vector2(-6.11, -20.0), 2.0, 1.0],
		[T + "meadow.glb", Vector2(-6.72, -18.87), -5.0, 0.91],
		[T + "tuft.glb", Vector2(-4.87, -19.61), 11.0, 1.2],
		[T + "tuft.glb", Vector2(-7.44, -20.67), -24.0, 1.12],
		[T + "tuft.glb", Vector2(-7.89, -19.4), 10.0, 1.0],
		[T + "meadow.glb", Vector2(14.51, -39.53), 21.0, 0.82],
		[T + "meadow.glb", Vector2(13.35, -38.8), 18.0, 0.96],
		[T + "meadow.glb", Vector2(15.02, -40.56), 8.0, 0.99],
		[T + "tuft.glb", Vector2(14.48, -38.95), 10.0, 1.11],
		[T + "tuft.glb", Vector2(15.32, -39.81), 24.0, 1.1],
		[T + "tuft.glb", Vector2(15.41, -38.62), 10.0, 1.07],
		[T + "meadow.glb", Vector2(3.41, -51.4), -4.0, 1.19],
		[T + "meadow.glb", Vector2(8.9, -49.6), -5.0, 1.03],
		[T + "meadow.glb", Vector2(1.4, -52.0), 22.0, 0.86],
		[T + "tuft.glb", Vector2(2.57, -53.54), 9.0, 0.91],
		[T + "tuft.glb", Vector2(9.4, -51.4), -10.0, 0.98],
		[T + "tuft.glb", Vector2(1.9, -52.9), -3.0, 1.07],
		[T + "meadow.glb", Vector2(8.65, -23.77), -16.0, 0.82],
		[T + "meadow.glb", Vector2(9.5, -24.45), 17.0, 1.09],
		[T + "meadow.glb", Vector2(9.98, -22.57), -9.0, 1.15],
		[T + "tuft.glb", Vector2(9.46, -25.35), -17.0, 0.95],
		[T + "tuft.glb", Vector2(9.48, -23.54), -18.0, 1.19],
		[T + "tuft.glb", Vector2(10.83, -25.12), 21.0, 1.13],
		[T + "meadow.glb", Vector2(-14.87, -51.51), 8.0, 0.88],
		[T + "meadow.glb", Vector2(-15.26, -50.72), -26.0, 1.17],
		[T + "meadow.glb", Vector2(-16.53, -51.01), 3.0, 1.25],
		[T + "tuft.glb", Vector2(-15.94, -52.38), -5.0, 0.99],
		[T + "tuft.glb", Vector2(-14.75, -49.71), -2.0, 0.83],
		[T + "tuft.glb", Vector2(-14.5, -50.64), -6.0, 1.21],
		[T + "meadow.glb", Vector2(15.89, -52.67), -22.0, 1.08],
		[T + "meadow.glb", Vector2(15.77, -53.97), 23.0, 1.04],
		[T + "meadow.glb", Vector2(17.67, -52.43), 23.0, 0.86],
		[T + "tuft.glb", Vector2(16.18, -53.15), -13.0, 0.93],
		[T + "tuft.glb", Vector2(15.06, -53.82), 17.0, 1.01],
		[T + "tuft.glb", Vector2(14.24, -52.82), 7.0, 1.24],
		[T + "meadow.glb", Vector2(-4.66, -32.72), 21.0, 1.25],
		[T + "meadow.glb", Vector2(-3.51, -32.27), 13.0, 0.88],
		[T + "meadow.glb", Vector2(-4.28, -32.27), -25.0, 1.2],
		[T + "tuft.glb", Vector2(-4.66, -34.29), -7.0, 1.22],
		[T + "tuft.glb", Vector2(-3.6, -34.16), -7.0, 1.11],
		[T + "tuft.glb", Vector2(-3.1, -33.84), -4.0, 0.87],
		[T + "meadow.glb", Vector2(6.6, -28.65), -13.0, 0.97],
		[T + "meadow.glb", Vector2(7.41, -27.82), 8.0, 1.24],
		[T + "meadow.glb", Vector2(5.73, -28.77), 7.0, 1.09],
		[T + "tuft.glb", Vector2(7.39, -29.1), 14.0, 1.07],
		[T + "tuft.glb", Vector2(6.72, -29.46), -26.0, 1.2],
		[T + "tuft.glb", Vector2(5.95, -28.16), -18.0, 1.22],
		[T + "tuft.glb", Vector2(-13.2, 14.94), 9.0, 0.98],
		[T + "tuft.glb", Vector2(-9.0, 14.93), 24.0, 0.9],
		[T + "tuft.glb", Vector2(-7.9, 15.04), -24.0, 0.98],
		[T + "tuft.glb", Vector2(-5.9, 14.86), 24.0, 0.76],
		[T + "tuft.glb", Vector2(7.4, 14.93), -17.0, 0.92],
		[T + "tuft.glb", Vector2(10.8, 15.01), 18.0, 0.87],
		[T + "tuft.glb", Vector2(13.2, 15.03), -7.0, 0.95],
		[T + "tuft.glb", Vector2(14.6, 14.87), -7.0, 0.84],
		[T + "tuft.glb", Vector2(-12.6, -14.98), 8.0, 0.77],
		[T + "meadow.glb", Vector2(-10.8, -14.88), -13.0, 0.83],
		[T + "tuft.glb", Vector2(-8.2, -15.09), -8.0, 0.93],
		[T + "meadow.glb", Vector2(-5.0, -15.05), -4.0, 0.76],
		[T + "tuft.glb", Vector2(4.2, -14.96), 15.0, 0.9],
		[T + "meadow.glb", Vector2(8.8, -14.96), 12.0, 0.83],
		[T + "tuft.glb", Vector2(10.4, -14.99), 5.0, 0.9],
		[T + "tuft.glb", Vector2(13.2, -15.02), -6.0, 0.76],
		[T + "tuft.glb", Vector2(14.75, -12.2), -19.0, 0.98],
		[T + "tuft.glb", Vector2(14.75, -8.0), 2.0, 0.91],
		[T + "tuft.glb", Vector2(14.75, -1.0), -13.0, 0.96],
		[T + "tuft.glb", Vector2(14.75, 3.0), 23.0, 0.84],
		[T + "tuft.glb", Vector2(14.75, 9.4), 5.0, 0.89],
		[T + "tuft.glb", Vector2(14.75, 12.8), -18.0, 0.88],
		# The fort's woodpile and water barrel, a canoe pulled up under the west cliff.
		{"model": P + "firewood-stack.glb", "at": Vector2(11.2, -34.4), "block": Vector3(1.5, 0.9, 0.7)},
		{"model": P + "rain-barrel.glb", "at": Vector2(15.6, -34.6), "block": Vector3(0.66, 1.0, 0.66)},
		[P + "canoe.glb", Vector2(-18.1, -42.0), 80.0, 0.85, ORANGE],
	],
	"trees": [
		# One tree in the island's shared style (an oak among the gorge's sycamores), first: the shared
		# place tests fade the first tree's trunk (tests/story/places_kit.gd reads trees[0] as a spot).
		Vector2(-16.7, -21.3),
		# The town's trees stand at the corners: a tree of the place's own does not fade when it hides the
		# tamer (SeeThrough knows the shared trees only), so no crown may lie over a path on the screen.
		{"at": Vector2(-12.6, 14.6), "kind": T + "sycamore.glb", "size": 0.78, "radius": 0.35},
		{"at": Vector2(14.3, 14.2), "kind": T + "sycamore.glb", "size": 0.84, "radius": 0.4},
		{"at": Vector2(14.4, -1.8), "kind": T + "sycamore.glb", "size": 1.05, "radius": 0.4},
		{"at": Vector2(14.7, 9.2), "kind": T + "river-birch.glb", "size": 0.8, "radius": 0.4},
		{"at": Vector2(14.6, -14.6), "kind": T + "hemlock.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(-5.4, -28.5), "kind": T + "sycamore.glb", "size": 1.0, "radius": 0.4},
		# The leaning sycamore over the swimming hole (its rope swing is in swimming-hole).
		{"at": Vector2(-15.0, -32.0), "kind": T + "sycamore-lean.glb", "size": 1.15, "turn": 0.0, "radius": 0.4},
		{"at": Vector2(-13.4, -46.5), "kind": T + "sycamore-lean.glb", "size": 1.05, "turn": 10.0, "radius": 0.4},
		{"at": Vector2(-17.6, -45.0), "kind": T + "sycamore.glb", "size": 1.2, "radius": 0.4},
		{"at": Vector2(17.5, -21.0), "kind": T + "hemlock.glb", "size": 1.1, "radius": 0.4},
		{"at": Vector2(18.2, -39.5), "kind": T + "hemlock.glb", "size": 1.25, "radius": 0.4},
		{"at": Vector2(18.6, -50.5), "kind": T + "hemlock.glb", "size": 1.15, "radius": 0.4},
		{"at": Vector2(19.0, -25.0), "kind": T + "hemlock-young.glb", "size": 1.0, "radius": 0.35},
		{"at": Vector2(9.9, -45.6), "kind": T + "hemlock-young.glb", "size": 0.9, "radius": 0.35},
		{"at": Vector2(-19.0, -50.5), "kind": T + "hemlock-young.glb", "size": 1.1, "radius": 0.35},
		{"at": Vector2(-6.4, -22.6), "kind": T + "river-birch.glb", "size": 0.9, "radius": 0.35},
		{"at": Vector2(12.8, -54.9), "kind": T + "hemlock.glb", "size": 1.3, "radius": 0.4},
		{"at": Vector2(10.5, -55.0), "kind": T + "hemlock.glb", "size": 1.2, "radius": 0.4},
		{"at": Vector2(-17.8, -53.0), "kind": T + "hemlock.glb", "size": 1.3, "radius": 0.4},
		{"at": Vector2(-17.0, -26.0), "kind": T + "rhododendron.glb", "size": 1.4, "radius": 0.75},
		{"at": Vector2(-17.2, -33.0), "kind": T + "laurel.glb", "size": 1.4, "radius": 0.75},
		{"at": Vector2(14.4, -44.6), "kind": T + "rhododendron.glb", "size": 1.4, "radius": 0.75},
		{"at": Vector2(2.4, -54.4), "kind": T + "rhododendron.glb", "size": 1.3, "radius": 0.7},
		{"at": Vector2(-5.1, -30.9), "kind": T + "laurel.glb", "size": 1.3, "radius": 0.7},
		{"at": Vector2(-8.6, -18.6), "kind": T + "rhododendron.glb", "size": 1.3, "radius": 0.7},
		{"at": Vector2(14.6, -18.6), "kind": T + "rhododendron.glb", "size": 1.4, "radius": 0.75},
		{"at": Vector2(18.6, -29.5), "kind": T + "laurel.glb", "size": 1.3, "radius": 0.7},
		{"at": Vector2(-17.6, -48.8), "kind": T + "rhododendron.glb", "size": 1.4, "radius": 0.75},
		{"at": Vector2(18.0, -44.0), "kind": T + "rhododendron.glb", "size": 1.3, "radius": 0.7},
		{"at": Vector2(13.4, -22.6), "kind": T + "laurel.glb", "size": 1.3, "radius": 0.7},
		{"at": Vector2(-1.6, -41.9), "kind": T + "rhododendron.glb", "size": 1.2, "radius": 0.65},
	],
	"rocks": [
		["flowers", Vector2(-1.6, -29.3), 0.0, 1.0], ["flowers", Vector2(-15.8, -24.2), 40.0, 1.1],
		["flowers", Vector2(16.2, -40.0), 80.0, 1.0], ["flowers", Vector2(9.2, -50.2), 120.0, 0.9],
	],
	# The trail's earth runs from the arch to under the trestle; its spur on to the falls' overlook is
	# gravel only (the ground marks), so the trail's last corner stands in the open middle of the gorge.
	"wild_path": [Vector2(0.0, -16.0), Vector2(0.5, -24.0), Vector2(2.5, -31.0), Vector2(1.5, -38.0)],
	"grass": [[Vector2(-5.6, -21.5), Vector2(4.5, 4.0)], [Vector2(8.0, -21.0), Vector2(5.6, 4.2)],
			[Vector2(-4.0, -34.8), Vector2(3.0, 4.0)], [Vector2(5.6, -38.3), Vector2(4.0, 3.2)],
			[Vector2(6.0, -47.2), Vector2(5.4, 3.0)], [Vector2(-15.5, -37.6), Vector2(3.0, 4.0)]],
	"homes": [Vector2(-5.3, -20.5), Vector2(8.0, -21.0), Vector2(-4.0, -34.8), Vector2(5.6, -38.3), Vector2(6.0, -47.2),
			Vector2(-15.5, -37.6)],
	"ground": {
		# River cobble: rounded river stones, blue slate and warm tan in dark wet joints (Main Street is
		# the cedar boardwalk over it, a landmark), running out into the grass (no kerb).
		"path": "cobble",
		# The gorge trail is the marks below, all the way: no strip of the kit's own path under them.
		"trail": false,
		"colours": [Color(0.46, 0.55, 0.54), Color(0.72, 0.6, 0.44), Color(0.2, 0.27, 0.27)],
		"worn": Color(0.66, 0.7, 0.66),
		"moss": Color(0.26, 0.46, 0.26),
		# Close to the lawn's own green: a darker one looks like a ground tile that failed to load.
		"second": Color(0.45, 0.6, 0.27),
		"second_share": 0.16,
		"second_size": 4.0,
		"marks": [
			# Plank walks from the doors to the cross paths.
			{"at": Vector2(10.1, -3.45), "size": Vector2(1.2, 1.55), "colour": Color(1.0, 1.0, 1.0), "texture": M + "planks.png", "paint": "stone"},
			{"at": Vector2(-8.6, -3.9), "size": Vector2(1.3, 2.45), "colour": Color(1.0, 1.0, 1.0), "texture": M + "planks.png", "paint": "stone"},
			{"at": Vector2(8.9, 7.78), "size": Vector2(1.2, 1.1), "colour": Color(1.0, 1.0, 1.0), "texture": M + "planks.png", "paint": "stone"},
			{"at": Vector2(-8.6, 7.92), "size": Vector2(1.2, 0.84), "colour": Color(1.0, 1.0, 1.0), "texture": M + "planks.png", "paint": "stone"},
			# Puddles that hold the sky in the river cobble of the cross paths (off the boardwalk), and the
			# drain grate.
			{"at": Vector2(-5.6, -0.4), "size": Vector2(1.3, 0.85), "colour": Color(1.0, 1.0, 1.0), "texture": M + "puddle.png", "water": true, "turn": 15.0},
			{"at": Vector2(9.4, -1.6), "size": Vector2(1.1, 0.75), "colour": Color(1.0, 1.0, 1.0), "texture": M + "puddle.png", "water": true, "turn": -20.0},
			{"at": Vector2(-10.2, 10.4), "size": Vector2(0.9, 0.6), "colour": Color(1.0, 1.0, 1.0), "texture": M + "puddle.png", "water": true, "turn": 40.0},
			{"at": Vector2(5.2, 10.6), "size": Vector2(1.0, 0.7), "colour": Color(1.0, 1.0, 1.0), "texture": M + "puddle.png", "water": true, "turn": -35.0},
			{"at": Vector2(2.4, -2.2), "size": Vector2(0.5, 0.5), "colour": Color(1.0, 1.0, 1.0), "texture": M + "grate.png"},
			# The shoals' shallow water by the stepping stones (the rivers' gravel banks are models: river-shores, gorge-dressing).
			{"at": Vector2(-8.0, -37.6), "size": Vector2(8.6, 8.4), "colour": Color(1.0, 1.0, 1.0), "texture": M + "shoals.png", "water": true},
			# The gorge trail's trodden earth over the wild path.
			{"at": Vector2(0.25, -20.0), "size": Vector2(9.62, 3.6), "colour": Color(0.92, 0.9, 0.86), "texture": M + "gravel.png", "paint": "earth", "turn": 86.42},
			{"at": Vector2(1.5, -27.5), "size": Vector2(8.88, 3.6), "colour": Color(0.92, 0.9, 0.86), "texture": M + "gravel.png", "paint": "earth", "turn": 74.05},
			{"at": Vector2(2.0, -34.5), "size": Vector2(8.67, 3.6), "colour": Color(0.92, 0.9, 0.86), "texture": M + "gravel.png", "paint": "earth", "turn": 98.13},
			{"at": Vector2(1.5, -42.0), "size": Vector2(9.6, 3.6), "colour": Color(0.92, 0.9, 0.86), "texture": M + "gravel.png", "paint": "earth", "turn": 90.0},
			{"at": Vector2(-0.25, -48.75), "size": Vector2(8.12, 3.6), "colour": Color(0.92, 0.9, 0.86), "texture": M + "gravel.png", "paint": "earth", "turn": 122.47},
			{"at": Vector2(-2.75, -52.5), "size": Vector2(4.1, 3.6), "colour": Color(0.92, 0.9, 0.86), "texture": M + "gravel.png", "paint": "earth", "turn": 126.87},
		],
	},
	"terrain": {
		"rivers": [
			{"points": [Vector2(-44.0, 21.5), Vector2(-22.0, 22.6), Vector2(0.0, 23.2), Vector2(20.0, 22.2), Vector2(44.0, 24.0)], "width": 10.0},
			{"points": [Vector2(-14.25, -16.6), Vector2(-14.25, 17.7)], "width": 1.0},
			{"points": [Vector2(-8.1, -50.4), Vector2(-8.0, -50.0), Vector2(-9.0, -46.0), Vector2(-8.5, -42.0), Vector2(-8.39, -41.1)], "width": 5.0},
			# The shoals: the river stops between z -41.1 and -34.6 (its blocking reaches 2.15 m past the
			# north end and 1.65 m past the south one), so a crossing about 2 m wide over the stepping stones stays
			# open; the shoals' mark paints it.
			{"points": [Vector2(-7.7, -34.6), Vector2(-8.6, -33.0), Vector2(-11.0, -30.0), Vector2(-12.5, -22.0), Vector2(-13.5, -18.0)], "width": 4.0},
			{"points": [Vector2(-13.5, -18.0), Vector2(-14.25, -16.6)], "width": 2.0},
		],
		"ponds": [{"at": Vector2(-8.0, -52.85), "radius": 2.6}],
	},
	# A river valley's air: a warm sun, a neutral green-brown shade (the day's own ambient light is blue, and
	# a blue tint over it turns the cobbles navy in every shadow), a cool misty haze and some of the
	# morning valley mist.
	"light": {"sun": Color(1.0, 0.95, 0.86), "sun_energy": 0.95, "ambient": Color(1.08, 1.1, 0.76), "ambient_energy": 1.12, "fog": Color(0.84, 0.94, 0.96),
			"fog_density": 1.3, "mist": 0.6, "saturation": 1.06,
			# The night light on the water is one flat, soft-edged sheet, too faint at BEAM_NIGHT alone. It lifts every
			# "Beam" here: the glints, the lanterns' light, the falls' moonbeam (two crossed sheets, painted fainter),
			# the fireflies and the night mists too. By eye, on the Mobile renderer.
			"beams": 5.5},
	"sky": {"tint": {"dawn": Color(0.98, 0.97, 1.0), "noon": Color(0.88, 0.96, 1.08), "dusk": Color(1.0, 0.88, 0.86),
			"night": Color(0.85, 0.92, 1.12)}, "clouds": Color(0.96, 0.99, 1.0)},
	"ambient": [
		{"sound": "river", "at": Vector2(0.0, 21.0), "reach": 12.0, "volume": 0.45},
		{"sound": "water", "at": Vector2(10.5, 18.0), "reach": 4.0, "volume": 0.3},
		{"sound": "water", "at": Vector2(-14.25, 0.0), "reach": 4.0, "volume": 0.22},
		{"sound": "water", "at": Vector2(-11.4, -4.6), "reach": 5.0, "volume": 0.35},
		{"sound": "river", "at": Vector2(-9.0, -36.0), "reach": 8.0, "volume": 0.4},
		{"sound": "river", "at": Vector2(-8.0, -55.0), "reach": 10.0, "volume": 0.6},
		{"sound": "birds", "volume": 0.22},
		{"sound": "leaves", "at": Vector2(14.3, 14.2), "reach": 6.0, "volume": 0.2},
		{"sound": "wind", "at": Vector2(0.0, -40.0), "reach": 14.0, "volume": 0.18},
	],
	# No "music" key: Shellport's own tunes (river, river_wild, river_room) come from the shared
	# per-place table (StoryMusic.PLACE_TUNES); a key here would hide them.
	# Only the named people dress for Shellport (a place-wide look would reach every visitor too).
	"people": {
		"who": {
			"nets": {"tint": Color(0.82, 0.9, 0.72), "hat": P + "hat-bucket.glb"},
			"pim": {"tint": Color(0.95, 0.95, 1.0), "hat": P + "hat-cream-cap.glb"},
			"shelly": {"tint": Color(1.0, 0.85, 0.92), "hat": P + "hat-straw.glb"},
			"kip": {"tint": Color(1.0, 0.8, 0.62), "hat": P + "hat-cap.glb"},
			"coral": {"tint": Color(0.72, 0.9, 0.74), "hat": P + "hat-wide.glb", "hat_at": Vector3(0.0, 1.55, 0.0)},
			"reed": {"tint": Color(1.0, 0.95, 0.6), "hat": P + "hat-helmet.glb"},
		},
	},
}
