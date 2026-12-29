extends RefCounted
## Cinder Hollow's own keys (place id "cinder-hollow"): merged over its entry in PlaceMaps.PLACES
## (scripts/game/place_maps.gd), a key here replacing the same key there. Every key the world kit
## knows, its default and an example: docs/world-kit.md. The Forge Town at ember dusk; the
## creek runs down from the crest into the lake, clear of the trainers' lines and the walked trail.
## Models, signs, trees, sounds and ground pictures are in this folder, each made by a script beside
## it (blender/build_all.sh, sound/make_sounds.py, textures/make_textures.py).

const HERE: String = "res://assets/story/places/cinder-hollow/"
const PROPS: String = HERE + "props/"
const SIGNS: String = HERE + "signs/"
const MARKS: String = HERE + "landmarks/"
const TREES: String = HERE + "trees/"
const OWN: String = HERE + "buildings/"
const SCENES: String = HERE + "scenes/"
const EFFECTS: String = HERE + "effects/"

## Where a hat sits on each model: the hats are built with their origin at the head's centre
## (blender/build_hats.py), so it goes at that point, not the kit's default 1.6 m (the top of the
## tamer's own cap). The tamer's is scripts/story/blender/tamer_body.py's HEAD_CENTRE (Blender's +y
## is Godot's -z); the healer's was set by eye on close-ups (head bone at 1.447 m, top of its bun 1.88 m).
const TAMER_HEAD := Vector3(0.0, 1.45, -0.012)
const HEALER_HEAD := Vector3(0.0, 1.64, 0.0)

const PLACE: Dictionary = {
	# Olive-gold grass, oak leaves and red clay.
	"look": {
		"grass": [Color(0.33, 0.31, 0.14), Color(0.49, 0.47, 0.22), Color(0.66, 0.62, 0.33)],
		"leaves": [Color(0.42, 0.17, 0.06), Color(0.78, 0.39, 0.12), Color(0.95, 0.64, 0.24)],
		"dirt": Color(0.56, 0.38, 0.27),
		"tall_grass": Color(1.1, 0.92, 0.6),
	},
	# The four outsides: same footprints and doors as the shared buildings, their own heights.
	# Their names are painted on the models (SHOP, Forge Gym, Stage Inn, Medical Center), so no
	# floating words.
	"buildings": {
		"shop": {"model": OWN + "shop/outside.glb", "footprint": [6.5, 6.9, 4.5], "door": [1.5, 1.687],
				"door_width": 1.06, "sign": ""},
		"gym": {"model": OWN + "gym/outside.glb", "footprint": [8.198, 7.5, 7.949], "door": [0.0, 3.575],
				"door_width": 1.32, "sign": ""},
		"home": {"model": OWN + "home/outside.glb", "footprint": [5.93, 7.4, 4.46], "door": [0.7, 1.0],
				"door_width": 0.96, "sign": ""},
		"medical": {"model": OWN + "medical/outside.glb", "footprint": [5.4, 7.4, 5.99], "door": [0.0, 2.95],
				"door_width": 1.08, "sign": ""},
	},
	# The edge is a low limestone wall with iron railings: one 2 m piece every 2 m
	# along every edge line, the trail's sides too (Ash Trail's park fence), in the toon shading.
	"edge": {"model": MARKS + "town-wall.glb", "step": 2.0},
	# Under "Signpost" at the start: the sight beside it and the trail the road north leads to.
	# One line under "Signpost": three stacked lines run into each other from the game's camera, and the depot
	# beside it has its own painted sign.
	"signpost": {"words": ["Ash Trail"]},
	# Ash Trail climbs in switchbacks: up from the arch, west to the lake's
	# turn, back east, west again, east to the lookout's bend, and up to the crest. Its own ground
	# (packed clay, leaf litter, roots, step stones and ragged edges) is the trail landmark below, laid
	# over these corners: blender/build_landmarks.py keeps a copy in TRAIL_CORNERS (change both, then
	# rebuild trail.glb; test_hollow_fixes.gd fails while they differ).
	"wild_path": [Vector2(0.0, -16.0), Vector2(0.0, -22.0), Vector2(-3.0, -27.4), Vector2(2.8, -32.0),
			Vector2(-3.0, -39.2), Vector2(2.6, -44.2), Vector2(-0.6, -49.4), Vector2(0.5, -54.0)],
	"landmarks": [
		# 1. The depot (south-west), its platform, the railway and the parked engine outside the wall
		{"model": MARKS + "depot.glb", "at": Vector2(-9.6, 13.9), "block": Vector3(6.2, 3.0, 2.6)},
		{"model": MARKS + "platform.glb", "at": Vector2(-9.6, 17.2)},
		{"model": MARKS + "engine.glb", "at": Vector2(7.0, 19.0)},
		# 4. The Circle: the clock tower and the Cinderpup statue
		{"model": MARKS + "clock-tower.glb", "at": Vector2(3.0, -4.6), "block": Vector3(2.3, 3.0, 2.3), "clock": true},
		{"model": MARKS + "cinderpup-statue.glb", "at": Vector2(3.2, 4.6), "block": Vector3(1.1, 2.0, 1.1)},
		# 5. Carousel Green: the pavilion and its ride (the ride spins about the carousel's middle)
		{"model": MARKS + "carousel.glb", "at": Vector2(-9.6, -12.3), "block": Vector3(6.2, 3.0, 6.2)},
		{"model": MARKS + "carousel-ride.glb", "at": Vector2(-9.6, -12.3), "spin": 18.0},
		# outside: Cinder Hollow lies in a valley. Wooded ridges with limestone bluffs stand round it, west, north and
		# past the Ember River, their cliffs turned to the town, over the edge of the ground (one colour a facet:
		# blender/build_landmarks.py's hill; scenery, never walked, never blocking). Not in a fight's backdrop: the
		# Mill Works, the fire tower and the Star Dome say "Cinder Hollow" there
		{"model": MARKS + "hill-round.glb", "at": Vector2(-30.0, 25.0), "backdrop": false},
		{"model": MARKS + "hill-long.glb", "at": Vector2(-30.2, 7.0), "backdrop": false},
		{"model": MARKS + "hill-ridge.glb", "at": Vector2(-29.6, -15.0), "backdrop": false},
		{"model": MARKS + "hill-long.glb", "at": Vector2(-30.5, -37.0), "turn": 3.0, "scale": 1.1, "backdrop": false},
		{"model": MARKS + "hill-round.glb", "at": Vector2(-31.0, -58.0), "turn": 320.0, "scale": 1.15, "backdrop": false},
		{"model": MARKS + "hill-ridge.glb", "at": Vector2(-13.5, -67.5), "turn": 268.0, "scale": 1.1, "backdrop": false},
		{"model": MARKS + "hill-long.glb", "at": Vector2(6.5, -68.0), "turn": 272.0, "scale": 0.95, "backdrop": false},
		{"model": MARKS + "hill-ridge.glb", "at": Vector2(42.75, -60.0), "turn": 172.0, "scale": 1.4, "backdrop": false},
		{"model": MARKS + "hill-long.glb", "at": Vector2(41.0, -33.0), "turn": 183.0, "scale": 1.15, "backdrop": false},
		{"model": MARKS + "hill-round.glb", "at": Vector2(41.0, -10.0), "turn": 180.0, "scale": 1.35, "backdrop": false},
		{"model": MARKS + "hill-ridge.glb", "at": Vector2(41.0, 11.0), "turn": 183.0, "scale": 1.3, "backdrop": false},
		# south, past the railway: the ridge closes the view where the plain would end in a ruled line
		{"model": MARKS + "hill-ridge.glb", "at": Vector2(-29.0, 49.0), "turn": 86.0, "scale": 1.25, "backdrop": false},
		{"model": MARKS + "hill-long.glb", "at": Vector2(3.0, 55.0), "turn": 93.0, "scale": 1.35, "backdrop": false},
		{"model": MARKS + "hill-round.glb", "at": Vector2(33.0, 49.0), "turn": 95.0, "scale": 1.3, "backdrop": false},
		# the Ember River's shores, its mooring lanterns and the fires' light on its water (from the place's middle)
		{"model": MARKS + "river-lights.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		# the fires' light on the ground at night, and the smoke, sparks and drifting embers they send up
		{"model": MARKS + "forge-lights.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": EFFECTS + "fire_air.tscn", "at": Vector2(0.0, 0.0), "backdrop": false},
		# outside, east: the flatboat at the Ember River landing
		{"model": MARKS + "flatboat.glb", "at": Vector2(22.4, 4.0), "turn": 90.0},
		# 10. Ash Trail: its own ground first (laid over wild_path from the place's middle;
		# flat, never blocking, never fading), then the mill and the sights up the trail
		{"model": MARKS + "trail.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": MARKS + "mill.glb", "at": Vector2(13.6, -21.0), "scale": 0.92,
				"block": Vector3(11.3, 6.0, 8.15), "block_at": Vector3(-0.35, 3.0, -0.825)},
		{"model": MARKS + "footbridge.glb", "at": Vector2(-12.6, -44.0), "turn": 90.0, "backdrop": false},
		{"model": MARKS + "fire-tower.glb", "at": Vector2(-16.2, -51.0), "block": Vector3(3.0, 4.0, 3.0)},
		{"model": MARKS + "star-dome.glb", "at": Vector2(13.0, -52.0), "block": Vector3(6.6, 4.0, 6.6)},
	],
	# None of the shared lamps, benches, wells and flower beds: these are Cinder Hollow's own.
	"props": [
		# Each named group of small props is one model (scenes/, blender/build_scenes.py: one draw
		# per group, not per prop), at its anchor, with one blocking box round it.
		# 1. The depot
		{"model": SCENES + "depot-west.glb", "at": Vector2(-14.7, 12.25), "block": Vector3(1.3, 1.0, 2.9)},
		{"model": SCENES + "depot-east.glb", "at": Vector2(-5.25, 13.4), "block": Vector3(2.2, 1.2, 3.4), "against": true},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(-2.0, 14.4), "block": Vector3(0.3, 3.0, 0.3)},
		# 2. The Saturday Market (three stalls: maple, orange and teal stripes)
		{"model": SCENES + "market.glb", "at": Vector2(8.4, 13.7), "block": Vector3(11.6, 1.5, 3.6)},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(2.0, 14.4), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": SIGNS + "welcome-arch.glb", "at": Vector2(0.0, 15.3)},
		# 3. Broad Street
		{"model": PROPS + "double-lamp.glb", "at": Vector2(2.0, 6.0), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(-2.0, 6.0), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(2.0, -7.0), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(-2.0, -7.0), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(2.0, -13.0), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": PROPS + "double-lamp.glb", "at": Vector2(-2.0, -13.0), "block": Vector3(0.3, 3.0, 0.3)},
		{"model": PROPS + "planter.glb", "at": Vector2(-2.6, 3.0), "block": Vector3(0.9, 0.8, 0.9)},
		{"model": PROPS + "planter.glb", "at": Vector2(2.6, 3.0), "block": Vector3(0.9, 0.8, 0.9)},
		{"model": PROPS + "bike-rack.glb", "at": Vector2(-4.0, 6.6), "block": Vector3(1.6, 0.6, 0.3)},
		{"model": PROPS + "drinking-fountain.glb", "at": Vector2(3.4, 7.4), "block": Vector3(0.6, 1.1, 0.6)},
		{"model": PROPS + "bunting.glb", "at": Vector2(0.0, 6.0)},
		{"model": PROPS + "bunting.glb", "at": Vector2(0.0, -7.0)},
		# 4. The Circle (its flags, kerb ring and compass are a ground mark below)
		{"model": PROPS + "curved-bench.glb", "at": Vector2(-3.6, -3.8), "turn": 180.0, "block": Vector3(2.0, 0.9, 0.6)},
		{"model": PROPS + "curved-bench.glb", "at": Vector2(-3.6, 1.8), "block": Vector3(2.0, 0.9, 0.6)},
		{"model": PROPS + "curved-bench.glb", "at": Vector2(3.4, 1.8), "block": Vector3(2.0, 0.9, 0.6)},
		{"model": PROPS + "planter.glb", "at": Vector2(-3.6, -6.0), "block": Vector3(0.9, 0.8, 0.9)},
		{"model": SIGNS + "plaque-pup.glb", "at": Vector2(3.2, 5.4), "block": Vector3(0.9, 0.5, 0.3), "against": true},
		# 5. Carousel Green (the ring fence, booth, balloon cart, lights and sign; the popcorn corner)
		{"model": SCENES + "carousel-yard.glb", "at": Vector2(-5.45, -12.8), "block": Vector3(2.7, 1.5, 5.4), "against": true},
		{"model": SCENES + "carousel-west.glb", "at": Vector2(-14.35, -12.4), "block": Vector3(1.1, 1.2, 4.8)},
		# 6. The shop front (either side of its door path) and its side
		{"model": SCENES + "shop-front-west.glb", "at": Vector2(-10.75, -3.575), "block": Vector3(4.7, 1.0, 1.05), "against": true},
		{"model": SCENES + "shop-front-east.glb", "at": Vector2(-5.75, -3.6), "block": Vector3(1.5, 1.4, 0.8), "against": true},
		{"model": SCENES + "shop-side.glb", "at": Vector2(-13.575, -7.675), "block": Vector3(0.7, 1.2, 2.65)},
		# 7. The foundry yard: braziers either side of the door, the anvil and ore cart, coal and tools
		{"model": PROPS + "brazier.glb", "at": Vector2(7.2, -4.4), "block": Vector3(0.7, 1.4, 0.7)},
		{"model": PROPS + "brazier.glb", "at": Vector2(10.0, -4.4), "block": Vector3(0.7, 1.4, 0.7)},
		# two more on the Circle's edge, two by the trail's arch: fire marks Cinder Hollow's way at night
		{"model": PROPS + "brazier.glb", "at": Vector2(-4.8, -5.0), "block": Vector3(0.7, 1.4, 0.7)},
		{"model": PROPS + "brazier.glb", "at": Vector2(4.5, 3.3), "block": Vector3(0.7, 1.4, 0.7)},
		{"model": PROPS + "brazier.glb", "at": Vector2(-2.4, -18.4), "block": Vector3(0.7, 1.4, 0.7)},
		{"model": PROPS + "brazier.glb", "at": Vector2(2.5, -18.4), "block": Vector3(0.7, 1.4, 0.7)},
		{"model": SCENES + "foundry-east.glb", "at": Vector2(11.675, -4.0), "block": Vector3(1.75, 1.2, 0.7)},
		{"model": SCENES + "foundry-west.glb", "at": Vector2(3.35, -11.275), "block": Vector3(1.5, 1.2, 5.35)},
		{"model": SCENES + "foundry-side.glb", "at": Vector2(14.1, -9.4), "block": Vector3(1.85, 1.1, 4.6)},
		# 8. The inn yard (the stagecoach, hitching post, trough and hay) and its front
		{"model": SCENES + "inn-yard.glb", "at": Vector2(13.3, 4.675), "block": Vector3(3.6, 1.5, 6.85), "against": true},
		{"model": SCENES + "inn-front.glb", "at": Vector2(6.77, 7.72), "block": Vector3(2.4, 0.9, 1.0), "against": true},
		{"model": PROPS + "lantern-post.glb", "at": Vector2(10.4, 8.0), "block": Vector3(0.25, 2.0, 0.25)},
		# 9. Mapledale's garden (the parterre, sundial and bench) and the urns by the door
		{"model": SCENES + "garden.glb", "at": Vector2(-13.6, 4.125), "block": Vector3(3.0, 1.0, 6.05)},
		{"model": PROPS + "stone-urn.glb", "at": Vector2(-10.4, 8.0), "block": Vector3(0.6, 1.0, 0.6), "against": true},
		{"model": PROPS + "stone-urn.glb", "at": Vector2(-6.8, 8.0), "block": Vector3(0.6, 1.0, 0.6), "against": true},
		# fallen leaves on the lawns (flat cards, walk over them)
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-14.0, -1.2), "turn": 20.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(13.9, -2.6), "turn": 140.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-13.8, 10.5), "turn": 75.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(14.1, 10.9), "turn": 210.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-2.7, -10.2), "turn": 300.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-14.3, -4.6), "turn": 45.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(13.9, -13.6), "turn": 110.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-14.3, 14.2), "turn": 260.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-2.6, 4.6), "turn": 15.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(4.2, -15.0), "turn": 330.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(-4.2, -15.0), "turn": 190.0},
		{"model": PROPS + "leaf-litter.glb", "at": Vector2(4.6, 5.2), "turn": 95.0},
		# outside, never walked: the railway along the south, its signal, the Ember River landing's sign
		{"model": MARKS + "rails.glb", "at": Vector2(-22.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(-18.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(-14.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(-10.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(-6.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(-2.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(2.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(6.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(10.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(14.0, 19.0)},
		{"model": MARKS + "rails.glb", "at": Vector2(18.0, 19.0)},
		{"model": MARKS + "signal-post.glb", "at": Vector2(-17.0, 17.4)},
		{"model": SIGNS + "sign-river.glb", "at": Vector2(18.4, 4.0)},
		# 10. Ash Trail
		{"model": PROPS + "trail-arch.glb", "at": Vector2(0.0, -18.0)},
		{"model": SIGNS + "sign-mill.glb", "at": Vector2(7.0, -18.2), "block": Vector3(0.3, 1.4, 0.2)},
		{"model": PROPS + "fence-rail.glb", "at": Vector2(8.6, -17.2)},
		{"model": PROPS + "fence-rail.glb", "at": Vector2(10.7, -17.2)},
		{"model": PROPS + "fence-rail.glb", "at": Vector2(12.8, -17.2)},
		{"model": PROPS + "fence-rail.glb", "at": Vector2(14.9, -17.2)},
		{"model": PROPS + "fence-rail.glb", "at": Vector2(17.0, -17.2)},
		{"model": PROPS + "fence-rail.glb", "at": Vector2(19.0, -17.2)},
		# the trail's own scenes (scenes/, blender/build_scenes.py): the trailhead
		# by the arch, the ranger camp in the woods below Wolf Watch (its fire ring glows at night), Dome View at
		# the upper bend (its scope on the Star Dome) and the mossy log below the mill; ferns in the shade
		{"model": SCENES + "trailhead.glb", "at": Vector2(-4.2, -19.9), "block": Vector3(2.1, 1.6, 3.6)},
		{"model": SCENES + "camp.glb", "at": Vector2(14.4, -37.6), "block": Vector3(2.8, 1.2, 3.6)},
		{"model": SCENES + "dome-view.glb", "at": Vector2(6.0, -44.4), "block": Vector3(3.1, 1.3, 2.5)},
		{"model": SCENES + "fern-log.glb", "at": Vector2(8.8, -27.0), "block": Vector3(2.4, 0.6, 0.9)},
		# camp lanterns beside the trail's bends, so the way up is lit at night
		{"model": PROPS + "camp-lantern.glb", "at": Vector2(1.9, -22.6)},
		{"model": PROPS + "camp-lantern.glb", "at": Vector2(-5.0, -26.2)},
		{"model": PROPS + "camp-lantern.glb", "at": Vector2(4.7, -32.0), "turn": 180.0},
		{"model": PROPS + "camp-lantern.glb", "at": Vector2(-5.0, -39.0)},
		{"model": PROPS + "camp-lantern.glb", "at": Vector2(4.5, -42.6), "turn": 180.0},
		{"model": PROPS + "camp-lantern.glb", "at": Vector2(-2.8, -50.2)},
		{"model": PROPS + "fern.glb", "at": Vector2(-14.6, -20.6)},
		{"model": PROPS + "fern.glb", "at": Vector2(-16.4, -24.0), "turn": 50.0},
		{"model": PROPS + "fern.glb", "at": Vector2(15.6, -28.4), "turn": 120.0},
		{"model": PROPS + "fern.glb", "at": Vector2(-17.0, -45.6), "turn": 200.0},
		{"model": PROPS + "fern.glb", "at": Vector2(17.0, -42.0), "turn": 300.0},
		{"model": PROPS + "fern.glb", "at": Vector2(-8.4, -53.0), "turn": 80.0},
		{"model": SIGNS + "trail-sign-lake.glb", "at": Vector2(-5.4, -29.4), "block": Vector3(0.3, 1.7, 0.2)},
		{"model": PROPS + "dock.glb", "at": Vector2(-8.6, -35.0), "turn": 270.0},
		{"model": PROPS + "cattails.glb", "at": Vector2(-15.8, -32.5)},
		{"model": PROPS + "cattails.glb", "at": Vector2(-9.2, -32.2), "turn": 60.0},
		{"model": PROPS + "cattails.glb", "at": Vector2(-16.2, -37.6), "turn": 130.0},
		{"model": PROPS + "cattails.glb", "at": Vector2(-10.0, -38.4), "turn": 250.0},
		# Wolf Watch stands here, not among the landmarks: a landmark with a box fades when it hides the tamer, and
		# this open deck of rails and planks would fade into a glassy box round a tamer at the camp's side of it
		{"model": MARKS + "wolf-watch.glb", "at": Vector2(12.5, -33.0), "turn": 180.0, "block": Vector3(4.6, 1.5, 2.8)},
		{"model": SIGNS + "sign-wolf-watch.glb", "at": Vector2(10.0, -30.6), "block": Vector3(1.6, 1.0, 0.2)},
		{"model": SIGNS + "trail-sign-crest.glb", "at": Vector2(-4.4, -44.4), "block": Vector3(0.3, 1.7, 0.2)},
		{"model": SIGNS + "sign-star-dome.glb", "at": Vector2(11.0, -46.4), "block": Vector3(1.4, 1.0, 0.2)},
		{"model": SIGNS + "sign-fire-tower.glb", "at": Vector2(-16.4, -47.6), "block": Vector3(1.4, 1.0, 0.2)},
		{"model": PROPS + "asters.glb", "at": Vector2(-12.0, -28.0)},
		{"model": PROPS + "asters.glb", "at": Vector2(-11.3, -28.6), "turn": 70.0},
		{"model": PROPS + "asters.glb", "at": Vector2(-12.6, -28.8), "turn": 150.0},
		{"model": PROPS + "asters.glb", "at": Vector2(11.5, -39.0)},
		{"model": PROPS + "asters.glb", "at": Vector2(12.2, -39.5), "turn": 90.0},
		{"model": PROPS + "asters.glb", "at": Vector2(11.0, -39.8), "turn": 200.0},
		{"model": PROPS + "asters.glb", "at": Vector2(-4.0, -54.8)},
		{"model": PROPS + "asters.glb", "at": Vector2(-4.7, -55.3), "turn": 120.0},
		{"model": PROPS + "asters.glb", "at": Vector2(-3.3, -55.4), "turn": 240.0},
	],
	"trees": [
		# the town's ten: an evergreen (the style's tree, first: PlacesKit fades the first
		# tree, a plain spot) in Mapledale's garden, autumn oaks, red maples, and two small gold
		# pears framing the opening to the trail
		Vector2(-14.6, 9.0),
		{"kind": TREES + "oak.glb", "at": Vector2(-14.6, -2.0), "size": 0.85, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(14.6, -1.6), "size": 0.8, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(14.8, 10.0), "size": 0.8, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(-3.2, -9.0), "size": 0.7, "radius": 0.5},
		{"at": Vector2(-15.0, -5.4), "kind": TREES + "maple.glb", "size": 0.9, "radius": 0.5},
		{"at": Vector2(14.8, -14.6), "kind": TREES + "maple.glb", "radius": 0.5},
		{"at": Vector2(-15.0, 15.0), "kind": TREES + "maple.glb", "size": 0.85, "radius": 0.5},
		{"at": Vector2(-3.1, -14.8), "kind": TREES + "pear.glb", "radius": 0.5},
		{"at": Vector2(3.4, -14.8), "kind": TREES + "pear.glb", "turn": 140.0, "radius": 0.5},
		# outside the wall (scenery, never blocking): oaks and maples on the west hills, the river's
		# sycamores, pines on the far ridge
		{"kind": TREES + "oak.glb", "at": Vector2(-18.6, -12.0), "block": false, "size": 0.9},
		{"at": Vector2(-19.0, -3.6), "kind": TREES + "maple.glb", "block": false, "size": 1.1},
		{"kind": TREES + "oak.glb", "at": Vector2(-18.6, 5.6), "block": false},
		{"at": Vector2(-19.2, 13.0), "kind": TREES + "hickory.glb", "block": false},
		{"at": Vector2(-22.4, -8.0), "kind": TREES + "maple.glb", "block": false, "size": 1.2},
		{"kind": TREES + "oak.glb", "at": Vector2(-22.8, 2.2), "block": false, "size": 1.0},
		{"at": Vector2(-22.2, 10.0), "kind": TREES + "maple.glb", "block": false},
		{"at": Vector2(18.3, -12.0), "kind": TREES + "sycamore.glb", "block": false},
		{"at": Vector2(18.3, -3.0), "kind": TREES + "sycamore.glb", "block": false, "size": 0.9},
		{"at": Vector2(18.3, 7.4), "kind": TREES + "sycamore.glb", "block": false, "size": 1.1},
		{"at": Vector2(18.3, 14.0), "kind": TREES + "sycamore.glb", "block": false},
		{"at": Vector2(31.5, -8.0), "kind": TREES + "sycamore.glb", "block": false, "size": 1.2},
		{"at": Vector2(31.5, 8.0), "kind": TREES + "sycamore.glb", "block": false},
		{"at": Vector2(-16.0, -60.0), "kind": TREES + "pine-dark.glb", "block": false, "size": 1.2},
		{"at": Vector2(-6.0, -61.0), "kind": TREES + "pine-dark.glb", "block": false, "size": 1.3},
		{"at": Vector2(4.0, -60.0), "kind": TREES + "pine-dark.glb", "block": false, "size": 1.1},
		{"at": Vector2(14.0, -61.0), "kind": TREES + "pine-dark.glb", "block": false, "size": 1.3},
		# Ash Trail (24, in groups): oaks and hickories low down, tulip poplars by the mill,
		# maples round the lake, dark pines on the upper trail and the crest
		{"kind": TREES + "oak.glb", "at": Vector2(-15.5, -19.0), "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(-17.5, -22.5), "size": 0.9, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(-13.0, -29.5), "size": 0.8, "radius": 0.5},
		{"at": Vector2(-15.5, -25.5), "kind": TREES + "hickory.glb", "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(16.5, -27.0), "radius": 0.5},
		{"at": Vector2(18.0, -33.0), "kind": TREES + "hickory.glb", "size": 0.9, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(18.0, -40.0), "size": 0.85, "radius": 0.5},
		{"at": Vector2(9.5, -29.5), "kind": TREES + "hickory.glb", "size": 0.85, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(15.0, -41.0), "size": 0.8, "radius": 0.5},
		{"kind": TREES + "oak.glb", "at": Vector2(-16.6, -44.4), "size": 0.75, "radius": 0.5},
		{"at": Vector2(5.5, -19.5), "kind": TREES + "poplar.glb", "radius": 0.5},
		{"at": Vector2(6.2, -24.5), "kind": TREES + "poplar.glb", "size": 0.9, "radius": 0.5},
		{"at": Vector2(-18.0, -33.0), "kind": TREES + "maple.glb", "radius": 0.5},
		{"at": Vector2(-18.5, -39.0), "kind": TREES + "maple.glb", "size": 0.9, "radius": 0.5},
		{"at": Vector2(-9.0, -30.0), "kind": TREES + "maple.glb", "size": 0.85, "radius": 0.5},
		{"at": Vector2(-7.6, -34.0), "kind": TREES + "maple.glb", "size": 0.8, "radius": 0.5},
		{"at": Vector2(-18.6, -47.8), "kind": TREES + "pine-dark.glb", "radius": 0.5},
		{"at": Vector2(-18.5, -54.0), "kind": TREES + "pine-dark.glb", "size": 1.1, "radius": 0.5},
		{"at": Vector2(-9.6, -54.9), "kind": TREES + "pine-dark.glb", "size": 0.9, "radius": 0.5},
		{"at": Vector2(-6.5, -55.0), "kind": TREES + "pine-dark.glb", "radius": 0.5},
		{"at": Vector2(5.0, -55.0), "kind": TREES + "pine-dark.glb", "size": 0.9, "radius": 0.5},
		{"at": Vector2(18.0, -48.5), "kind": TREES + "pine-dark.glb", "radius": 0.5},
		{"at": Vector2(18.5, -54.5), "kind": TREES + "pine-dark.glb", "size": 1.1, "radius": 0.5},
	],
	# The star gate on the crest, at the end of the trail (StarGate; docs/after-the-ending.md).
	"gate": {"at": Vector2(1.4, -54.6), "to": "ember-deep"},
	# The wild area's rocks and logs (limestone grey: the shared rocks), in twos and threes.
	"rocks": [["log", Vector2(-10.5, -20.6), 80.0, 1.0], ["rock-small", Vector2(-7.5, -20.0), 0.0, 1.1],
			["rock-small", Vector2(-6.2, -21.9), 110.0, 1.0], ["rock-small", Vector2(4.5, -24.8), 40.0, 1.2],
			["rock-big", Vector2(18.1, -35.7), 140.0, 1.0], ["rock-big", Vector2(12.5, -41.5), 75.0, 1.1],
			["rock-small", Vector2(8.4, -47.8), 200.0, 1.0], ["log", Vector2(-9.6, -44.2), 175.0, 1.0],
			["rock-big", Vector2(-17.0, -41.5), 30.0, 1.2]],
	"grass": [[Vector2(-10.5, -25.0), Vector2(7.0, 5.0)], [Vector2(7.0, -36.0), Vector2(6.0, 6.0)],
			[Vector2(-7.5, -50.5), Vector2(7.0, 5.0)], [Vector2(6.5, -50.5), Vector2(5.0, 4.0)]],
	"homes": [Vector2(-5.5, -27.0), Vector2(4.0, -28.0), Vector2(3.0, -38.0), Vector2(8.5, -40.0),
			Vector2(-5.0, -46.0), Vector2(6.8, -51.4)],
	# Brick paths with limestone kerbs; fallen-leaf patches on the grass; the Circle, drains and
	# puddles painted on.
	"ground": {
		"path": "brick",
		"colours": [Color(0.56, 0.29, 0.22), Color(0.44, 0.27, 0.22), Color(0.6, 0.5, 0.41)],
		"piece": Vector2(0.25, 0.125),
		"kerb": 0.25,
		"kerb_colour": Color(0.8, 0.73, 0.61),
		"second": Color(0.42, 0.34, 0.18),
		"second_share": 0.22,
		"second_size": 4.0,
		"step": "cobble",
		"marks": [
			{"at": Vector2(0.0, -1.0), "size": Vector2(10.0, 10.0), "colour": Color(1.0, 1.0, 1.0, 1.0),
					"texture": HERE + "textures/circle.png", "paint": "stone"},
			{"at": Vector2(1.3, 14.0), "size": Vector2(0.6, 0.35), "turn": 90.0, "colour": Color(1.0, 1.0, 1.0, 1.0),
					"texture": HERE + "textures/drain.png"},
			{"at": Vector2(-1.3, 6.5), "size": Vector2(0.6, 0.35), "turn": 90.0, "colour": Color(1.0, 1.0, 1.0, 1.0),
					"texture": HERE + "textures/drain.png"},
			{"at": Vector2(1.3, -7.5), "size": Vector2(0.6, 0.35), "turn": 90.0, "colour": Color(1.0, 1.0, 1.0, 1.0),
					"texture": HERE + "textures/drain.png"},
			{"at": Vector2(-1.3, -13.0), "size": Vector2(0.6, 0.35), "turn": 90.0, "colour": Color(1.0, 1.0, 1.0, 1.0),
					"texture": HERE + "textures/drain.png"},
			{"at": Vector2(0.9, 13.2), "size": Vector2(1.1, 0.7), "colour": Color(1.0, 1.0, 1.0, 0.9),
					"texture": HERE + "textures/puddle.png", "water": true},
			{"at": Vector2(-0.6, 7.7), "size": Vector2(1.3, 0.8), "turn": 20.0, "colour": Color(1.0, 1.0, 1.0, 0.9),
					"texture": HERE + "textures/puddle.png", "water": true},
			{"at": Vector2(0.6, -8.7), "size": Vector2(1.0, 0.7), "turn": 160.0, "colour": Color(1.0, 1.0, 1.0, 0.9),
					"texture": HERE + "textures/puddle.png", "water": true},
		],
	},
	# the Ember River (outside, east), the lake and the creek tumbling down from the crest into it (in two
	# stretches: the footbridge spans the gap; west of every walked line, so the trail stays dry),
	# and two low banks at the wild area's sides.
	"terrain": {
		"rivers": [
			# its bends are blender/build_landmarks.py's RIVER_POINTS (the banks and lights are built along them)
			{"points": [Vector2(25.4, 32.0), Vector2(25.1, 26.0), Vector2(25.9, 20.0), Vector2(27.0, 14.0), Vector2(27.2, 8.0), Vector2(26.4, 2.0),
					Vector2(25.5, -4.0), Vector2(25.6, -10.0), Vector2(26.6, -16.0), Vector2(27.5, -22.0), Vector2(27.3, -28.0), Vector2(26.3, -34.0),
					Vector2(25.5, -40.0), Vector2(25.8, -46.0), Vector2(26.9, -52.0), Vector2(27.6, -58.0), Vector2(27.2, -64.0), Vector2(26.2, -72.0)], "width": 9.0},
			{"points": [Vector2(-12.0, -56.5), Vector2(-12.4, -50.0), Vector2(-12.5, -45.8)], "width": 2.0},
			{"points": [Vector2(-12.6, -42.2), Vector2(-12.8, -40.0), Vector2(-12.6, -37.5)], "width": 2.0},
		],
		"ponds": [{"at": Vector2(-12.5, -35.0), "radius": 3.8}],
		"banks": [
			{"at": Vector2(-18.2, -28.6), "size": Vector3(3.4, 0.6, 1.2)},
			{"at": Vector2(17.8, -30.0), "size": Vector3(3.4, 0.6, 1.2)},
			{"at": Vector2(-18.8, -46.0), "size": Vector3(1.4, 0.6, 1.2)},
			{"at": Vector2(18.8, -46.0), "size": Vector3(1.4, 0.6, 1.2)},
		],
	},
	# Warm brick light leaning to dusk; a warm, ember-tinted haze; violet nights.
	"light": {"sun": Color(1.0, 0.86, 0.7), "sun_energy": 1.05, "ambient": Color(1.0, 0.9, 0.82),
			# half as much sky light again, at every hour: with less, the shade under the trees is near black on
			# the ochre grass at noon, and black at night (the key has no hours; the night stays
			# dark enough for the fires)
			"ambient_energy": 1.5,
			# The firelight's panes, pools and reflections are one or two sheets, not a shaft's many crossed ones:
			# BEAM_NIGHT alone leaves them dark. By eye.
			"beams": 7.0,
			"fog": Color(1.12, 0.9, 0.76), "saturation": 1.05},
	"sky": {"tint": {"dawn": Color(1.05, 0.95, 0.88), "noon": Color(1.08, 0.96, 0.84), "dusk": Color(1.15, 0.8, 0.62),
			"night": Color(1.2, 0.9, 1.05)}, "clouds": Color(1.0, 0.9, 0.82)},
	"ambient": [
		{"sound": "river", "at": Vector2(22.0, 0.0), "reach": 8.0, "volume": 0.45},
		{"sound": "river", "at": Vector2(-12.4, -48.0), "reach": 4.0, "volume": 0.3},
		{"sound": "water", "at": Vector2(-12.5, -35.0), "reach": 4.0, "volume": 0.35},
		{"sound": "leaves", "at": Vector2(-12.0, -24.0), "reach": 8.0, "volume": 0.25},
		{"sound": "wind", "at": Vector2(0.0, -52.0), "reach": 8.0, "volume": 0.3},
		{"sound": "birds", "volume": 0.1},
		{"sound": HERE + "sound/mill-hum.ogg", "at": Vector2(13.6, -21.0), "reach": 6.0, "volume": 0.45},
		{"sound": HERE + "sound/music-box.ogg", "at": Vector2(-9.6, -12.3), "reach": 4.0, "volume": 0.4},
		{"sound": HERE + "sound/fire-crackle.ogg", "at": Vector2(8.6, -4.4), "reach": 3.0, "volume": 0.4},
		{"sound": HERE + "sound/train-far.ogg", "at": Vector2(7.0, 19.0), "reach": 8.0, "volume": 0.4},
	],
	# No "music" key: Cinder Hollow's own tunes (forge, forge_wild, forge_room) come from StoryMusic.PLACE_TUNES,
	# and a key here naming other pieces would win over them.
	# The town's people: the mill worker, the carousel keeper, the
	# conductor and the market seller in town; the camper kid and the ranger on the trail.
	"people": {
		"who": {
			"cole": {"tint": Color(0.62, 0.74, 1.0), "hat": HERE + "hats/flat-cap.glb", "hat_at": TAMER_HEAD},
			"sizzle": {"tint": Color(1.0, 0.86, 0.8), "hat": HERE + "hats/boater.glb", "hat_at": HEALER_HEAD},
			"pip": {"tint": Color(0.6, 0.64, 0.9), "hat": HERE + "hats/peaked-cap.glb", "hat_at": TAMER_HEAD},
			"toasty": {"tint": Color(1.0, 0.82, 0.6), "hat": HERE + "hats/sunhat.glb", "hat_at": HEALER_HEAD},
			"flint": {"tint": Color(1.0, 0.72, 0.5), "hat": HERE + "hats/beanie.glb", "hat_at": TAMER_HEAD},
			"ashley": {"tint": Color(0.92, 0.86, 0.64), "hat": HERE + "hats/ranger-hat.glb", "hat_at": TAMER_HEAD},
		},
	},
}
