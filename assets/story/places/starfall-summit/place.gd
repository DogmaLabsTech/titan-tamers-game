extends RefCounted
## Starfall Summit's own keys (place id "starfall-summit"): merged over its entry in PlaceMaps.PLACES
## (scripts/game/place_maps.gd), a key here replacing the same key there. Every key the world kit
## knows, its default and an example: docs/world-kit.md.
## Every model named here is in this folder, made by the Blender scripts in blender/.
##
## The one idea: the only place that is high. A grassy gap between mountain tops: flagstone paths with
## grass in the joints, a split-rail fence with rhododendron domes as its edge, spruce in groups like
## spires, and past every edge the land falls away to a sea of clouds.
## Own trees never fade (docs/world-kit.md): the firs within reach of the hedges are young ones, so none
## hides ground the tamer can walk to.
##
## Spots are metres from the place's middle (x east, -z north). The rhododendrons stand in clumps and
## drifts of six shapes and many sizes, 1.4 to 3.3 m outside the town's south, west and east fence (the north line
## is the wild's own edge); the wild's spruce groves stand outside its sides and north wall. Both are
## plain data here.

const DIR: String = "res://assets/story/places/starfall-summit/"

const PLACE: Dictionary = {
	"look": {
		# The high meadow: deep spruce green in the hollows, clear mountain green, and gold oat grass on the
		# balds (its blue light cools them; a paler, greyer green washes out to teal).
		"grass": [Color(0.14, 0.31, 0.2), Color(0.32, 0.46, 0.28), Color(0.76, 0.62, 0.36)],
		"leaves": [Color(0.1, 0.2, 0.15), Color(0.17, 0.3, 0.2), Color(0.32, 0.46, 0.3)],
		"dirt": Color(0.55, 0.48, 0.38),
		"tall_grass": Color(0.92, 1.0, 0.82),
	},
	# The edge: a split-rail fence laid along the middle of every edge line (x or z = +-16 round the town, the
	# wild's sides and north; each line still blocks with its box). The rhododendrons stand outside it,
	# clear of the fence.
	"edge": {"model": DIR + "rail-fence.glb", "step": 2.0},
	"buildings": {
		"shop": {"model": DIR + "gap-shop.glb", "sign": ""},
		"gym": {"model": DIR + "star-dome.glb", "sign": ""},
		"home": {"model": DIR + "cloud-inn.glb", "sign": ""},
		"medical": {"model": DIR + "ranger-post.glb", "sign": ""},
	},
	"landmarks": [
		# Flat ground details (the star mosaic, needles, the trail's edges, puddles, the rill) and the cloud sea
		# (lit by the sun and moon alone, summit_import.gd: white by day, sunk in the dark at night). Nothing flat or drifting stands behind a fight ("backdrop": false).
		{"model": DIR + "town-ground.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "wild-ground.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		# The wild trail's own surface over the kit's plain strip, and the meadow's plants in drifts (heather, oat
		# grass, ferns, blueberry, flowers): spots of their own, off the paths (blender/summit_meadow.py).
		{"model": DIR + "trail.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "meadow-town.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "meadow-wild.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "cloud-sea-south.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "cloud-sea-side.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "cloud-sea-side.glb", "at": Vector2(0.0, 0.0), "turn": 180.0, "backdrop": false},
		{"model": DIR + "cloud-sea-wild.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		{"model": DIR + "cloud-sea-wild.glb", "at": Vector2(0.0, -91.0), "turn": 180.0, "backdrop": false},
		{"model": DIR + "cloud-sea-far.glb", "at": Vector2(0.0, 0.0), "backdrop": false},
		# B. The trailhead's gate; H. the marker stone.
		{"model": DIR + "summit-arch.glb", "at": Vector2(0.0, -15.6)},
		{"model": DIR + "gap-cairn.glb", "at": Vector2(-2.6, 3.2), "block": Vector3(0.9, 1.4, 0.9)},
		# The wild area's landmarks: the lookout tower, the old hotel's ruins, the trail shelter, the gardens.
		{"model": DIR + "star-lookout.glb", "at": Vector2(14.0, -50.0), "block": Vector3(3.1, 9.5, 3.1)},
		{"model": DIR + "cloudtop-ruins.glb", "at": Vector2(-15.0, -51.0), "block": Vector3(5.8, 4.4, 4.8)},
		{"model": DIR + "trail-shelter.glb", "at": Vector2(-15.0, -39.0), "block": Vector3(4.4, 3.2, 3.6)},
		{"model": DIR + "garden-loop.glb", "at": Vector2(12.0, -30.0), "backdrop": false},
		# Fog drifting (a slow "spin" turns each swirl of low wisps round its middle): past the town's fence
		# among the rhododendrons and the spruce, and over the wild's balds.
		{"model": DIR + "fog-drift.glb", "at": Vector2(-22.0, 3.0), "spin": 6.0, "backdrop": false},
		{"model": DIR + "fog-drift.glb", "at": Vector2(22.0, -6.0), "turn": 120.0, "spin": -5.0, "backdrop": false},
		{"model": DIR + "fog-drift.glb", "at": Vector2(-9.0, 22.0), "turn": 60.0, "spin": 4.0, "backdrop": false},
		{"model": DIR + "fog-drift.glb", "at": Vector2(10.0, 22.0), "turn": 200.0, "spin": -6.0, "backdrop": false},
		{"model": DIR + "fog-drift.glb", "at": Vector2(-24.0, -27.0), "turn": 30.0, "spin": 5.0, "backdrop": false},
		{"model": DIR + "fog-drift.glb", "at": Vector2(24.0, -41.0), "turn": 250.0, "spin": -4.0, "backdrop": false},
		{"model": DIR + "fog-drift.glb", "at": Vector2(-9.0, -46.0), "turn": 300.0, "spin": 3.0, "backdrop": false},
		# Star sparks wheeling slowly (they shine in starlight from dusk): over the square's star mosaic, the
		# star yard, the gardens, a bald and the spring.
		{"model": DIR + "star-sparks.glb", "at": Vector2(0.0, -1.0), "spin": 9.0, "backdrop": false},
		{"model": DIR + "star-sparks.glb", "at": Vector2(-6.4, -5.6), "turn": 90.0, "spin": -7.0, "backdrop": false},
		{"model": DIR + "star-sparks.glb", "at": Vector2(12.0, -30.0), "turn": 45.0, "spin": 6.0, "backdrop": false},
		{"model": DIR + "star-sparks.glb", "at": Vector2(-8.0, -36.0), "turn": 180.0, "spin": -8.0, "backdrop": false},
		{"model": DIR + "star-sparks.glb", "at": Vector2(-16.0, -45.0), "turn": 270.0, "spin": 10.0, "backdrop": false},
	],
	"props": [
		# The lantern posts (their glass glows at night): A. four round the square, C. by the shop, D. by the
		# inn's walk, G. at the start.
		{"model": DIR + "lantern-post.glb", "at": Vector2(-2.2, -2.9), "block": Vector3(0.3, 2.5, 0.3)},
		{"model": DIR + "lantern-post.glb", "at": Vector2(2.2, -2.9), "turn": 180.0, "block": Vector3(0.3, 2.5, 0.3)},
		{"model": DIR + "lantern-post.glb", "at": Vector2(-2.2, 1.0), "block": Vector3(0.3, 2.5, 0.3)},
		{"model": DIR + "lantern-post.glb", "at": Vector2(2.2, 1.0), "turn": 180.0, "block": Vector3(0.3, 2.5, 0.3)},
		# Low stone lanterns (amber behind slate slots) by the shop, the inn's walk and the start: fewer tall lamps.
		{"model": DIR + "stone-lantern.glb", "at": Vector2(12.6, -3.3), "turn": 270.0, "block": Vector3(0.6, 1.2, 0.6)},
		{"model": DIR + "stone-lantern.glb", "at": Vector2(-4.6, 7.9), "turn": 90.0, "block": Vector3(0.6, 1.2, 0.6)},
		{"model": DIR + "stone-lantern.glb", "at": Vector2(2.3, 7.9), "turn": 180.0, "block": Vector3(0.6, 1.2, 0.6)},
		# A. Gap Square: benches, the notice board, bunting between the lantern posts.
		{"model": DIR + "log-bench.glb", "at": Vector2(-4.6, 1.4), "turn": 180.0, "block": Vector3(1.7, 0.6, 0.4)},
		{"model": DIR + "log-bench.glb", "at": Vector2(4.6, 1.4), "turn": 180.0, "block": Vector3(1.7, 0.6, 0.4)},
		{"model": DIR + "notice-board.glb", "at": Vector2(4.0, -3.8), "block": Vector3(1.5, 1.9, 0.3)},
		[DIR + "bunting-line.glb", Vector2(0.0, -2.9), 0.0],
		[DIR + "bunting-line.glb", Vector2(0.0, 1.0), 0.0],
		# B. Trailhead.
		{"model": DIR + "trail-blaze-post.glb", "at": Vector2(2.6, -13.5), "block": Vector3(0.2, 1.3, 0.2)},
		{"model": DIR + "trail-register.glb", "at": Vector2(-2.6, -13.2), "turn": 90.0, "block": Vector3(0.45, 1.3, 0.45)},
		[DIR + "stick-barrel.glb", Vector2(-3.3, -12.4), 0.0],
		{"model": DIR + "trail-sign.glb", "at": Vector2(4.0, -12.6), "block": Vector3(1.1, 1.8, 0.3)},
		[DIR + "rail-fence.glb", Vector2(-3.8, -15.0), 0.0],
		[DIR + "rail-fence.glb", Vector2(3.8, -15.0), 0.0],
		# C. The Gap Shop's stoop.
		[DIR + "snowshoe-rack.glb", Vector2(7.2, -4.75), 0.0],
		[DIR + "sapling-crate.glb", Vector2(8.9, -4.62), 0.0, 0.8],
		{"model": DIR + "firewood-stack.glb", "at": Vector2(13.2, -6.5), "turn": 90.0, "block": Vector3(1.8, 1.0, 0.6)},
		[DIR + "stick-barrel.glb", Vector2(6.3, -4.5), 0.0],
		# D. The Cloud Inn's porch and yard.
		[DIR + "rocking-chair.glb", Vector2(-10.1, 6.5), 20.0],
		[DIR + "rocking-chair.glb", Vector2(-8.75, 6.55), -10.0],
		[DIR + "quilt-rail.glb", Vector2(-6.05, 7.12), 0.0, 0.8],
		{"model": DIR + "firewood-stack.glb", "at": Vector2(-12.6, 4.0), "turn": 90.0, "block": Vector3(1.8, 1.0, 0.6)},
		{"model": DIR + "mailbox.glb", "at": Vector2(-6.4, 8.0), "block": Vector3(0.3, 1.2, 0.5)},
		[DIR + "rhodo-dome.glb", Vector2(-12.9, 7.9), 0.0, 0.9],
		[DIR + "rhodo-catawba.glb", Vector2(-4.4, 3.6), 40.0, 0.65],
		# E. The Ranger Post.
		[DIR + "rescue-sled.glb", Vector2(11.6, 5.0), 90.0],
		{"model": DIR + "bell-post.glb", "at": Vector2(6.8, 8.2), "turn": 90.0, "block": Vector3(0.25, 2.2, 0.25)},
		{"model": DIR + "flag-pole.glb", "at": Vector2(12.6, 8.6), "block": Vector3(0.3, 4.0, 0.3)},
		{"model": DIR + "map-board.glb", "at": Vector2(12.8, 2.4), "turn": 270.0, "block": Vector3(1.5, 1.9, 0.3)},
		{"model": DIR + "log-bench.glb", "at": Vector2(5.2, 6.0), "turn": 90.0, "block": Vector3(1.7, 0.6, 0.4)},
		{"model": DIR + "hay-bale.glb", "at": Vector2(12.9, 6.9), "turn": 80.0, "block": Vector3(1.0, 0.5, 0.6)},
		# F. The star yard before the Star Dome.
		{"model": DIR + "armillary.glb", "at": Vector2(-6.2, -4.1), "block": Vector3(0.8, 1.5, 0.8)},
		{"model": DIR + "telescope.glb", "at": Vector2(-3.0, -8.4), "turn": 30.0, "block": Vector3(0.6, 1.4, 0.6)},
		{"model": DIR + "telescope.glb", "at": Vector2(-11.4, -4.0), "turn": 200.0, "block": Vector3(0.6, 1.4, 0.6)},
		{"model": DIR + "sundial.glb", "at": Vector2(-13.4, -4.3), "block": Vector3(0.65, 1.0, 0.65)},
		[DIR + "star-stone.glb", Vector2(-7.2, -4.5), 0.0],
		[DIR + "star-stone.glb", Vector2(-6.9, -3.4), 30.0],
		[DIR + "star-stone.glb", Vector2(-5.5, -3.4), 60.0],
		[DIR + "star-stone.glb", Vector2(-5.2, -4.5), 90.0],
		# G. The arrival corner (the signpost stands at SIGN).
		{"model": DIR + "spring-trough.glb", "at": Vector2(4.4, 13.0), "block": Vector3(1.5, 0.8, 0.7)},
		{"model": DIR + "farm-stand.glb", "at": Vector2(-8.0, 13.6), "block": Vector3(1.9, 1.8, 0.9)},
		{"model": DIR + "hay-bale.glb", "at": Vector2(-10.2, 13.5), "block": Vector3(1.0, 0.5, 0.6)},
		[DIR + "hay-bale.glb", Vector2(-10.4, 14.4), 30.0],
		{"model": DIR + "mile-stone.glb", "at": Vector2(3.4, 14.6), "block": Vector3(0.4, 0.8, 0.3)},
		[DIR + "festival-banner.glb", Vector2(0.0, 14.8), 0.0],
		[DIR + "rail-fence.glb", Vector2(-2.5, 14.0), 90.0],
		[DIR + "rail-fence.glb", Vector2(2.5, 14.0), 90.0],
		# G. Bloom Days round the arrival: tubs of flowers by the banner, hives beside the honey stall, a quilt
		# spread for star watching, hikers' packs left by the spring.
		{"model": DIR + "bloom-tub.glb", "at": Vector2(-5.0, 12.5), "block": Vector3(0.7, 0.8, 0.7)},
		{"model": DIR + "bloom-tub.glb", "at": Vector2(2.35, 12.6), "turn": 130.0, "block": Vector3(0.7, 0.8, 0.7)},
		{"model": DIR + "bee-hives.glb", "at": Vector2(-5.9, 14.9), "turn": 8.0, "block": Vector3(2.0, 1.1, 0.6)},
		{"model": DIR + "hiker-packs.glb", "at": Vector2(7.2, 12.8), "turn": 345.0, "block": Vector3(1.8, 0.8, 1.1)},
		[DIR + "star-picnic.glb", Vector2(8.7, 14.6), 12.0],
		# D, E. Tubs by the inn's walk and the Ranger Post's bench; a young rhododendron by the marker stone.
		{"model": DIR + "bloom-tub.glb", "at": Vector2(-4.4, 5.6), "turn": 60.0, "block": Vector3(0.7, 0.8, 0.7)},
		{"model": DIR + "bloom-tub.glb", "at": Vector2(3.6, 7.6), "turn": 200.0, "block": Vector3(0.7, 0.8, 0.7)},
		[DIR + "rhodo-sprig.glb", Vector2(-3.7, 2.9), 20.0, 1.0],
		# H. Corners: rhododendron groups, azaleas, small outcrops.
		{"model": DIR + "rhodo-blush.glb", "at": Vector2(-14.0, 13.6), "block": Vector3(1.8, 1.2, 1.8)},
		[DIR + "rhodo-catawba.glb", Vector2(-12.6, 14.4), 70.0, 0.8],
		[DIR + "rhodo-dome.glb", Vector2(-14.4, 12.2), 150.0, 0.7],
		{"model": DIR + "rhodo-blush.glb", "at": Vector2(14.0, 13.6), "turn": 200.0, "block": Vector3(1.8, 1.2, 1.8)},
		[DIR + "rhodo-blush.glb", Vector2(12.6, 14.4), 20.0, 0.8],
		[DIR + "rhodo-dome.glb", Vector2(14.4, 12.2), 110.0, 0.7],
		{"model": DIR + "azalea-bush.glb", "at": Vector2(-14.2, -1.4), "block": Vector3(1.0, 1.0, 1.0)},
		{"model": DIR + "azalea-bush.glb", "at": Vector2(14.4, -0.6), "turn": 90.0, "block": Vector3(1.0, 1.0, 1.0)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(-14.2, 10.8), "turn": 30.0, "scale": 0.5, "block": Vector3(1.4, 0.6, 0.8)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(14.4, -3.6), "turn": 200.0, "scale": 0.5, "block": Vector3(1.4, 0.6, 0.8)},
		# H. The edge: rhododendrons past the fence in clumps and drifts, not a hedge: six shapes (round, two-headed,
		# low and spreading, a long thicket, old and leggy, knee-high young ones), from hard by the rails to down
		# the bank, with gaps between the clumps where the meadow runs through to the clouds.
		[DIR + "rhodo-old.glb", Vector2(-17.6, 18.9), 20.0, 1.15],
		[DIR + "rhodo-thicket.glb", Vector2(-13.9, 18.3), 8.0, 1.1],
		[DIR + "rhodo-sprig.glb", Vector2(-11.2, 17.4), 60.0, 1.1],
		[DIR + "rhodo-catawba.glb", Vector2(-10.6, 19.6), 130.0, 1.25],
		[DIR + "rhodo-blush.glb", Vector2(-6.6, 18.0), 170.0, 1.2],
		[DIR + "rhodo-dome.glb", Vector2(-4.9, 19.5), 40.0, 1.45],
		[DIR + "rhodo-sprig.glb", Vector2(-4.3, 17.3), 200.0, 0.9],
		[DIR + "rhodo-catawba.glb", Vector2(0.6, 19.3), 210.0, 1.05],
		[DIR + "rhodo-thicket.glb", Vector2(4.6, 18.6), 348.0, 1.0],
		[DIR + "rhodo-sprig.glb", Vector2(2.0, 17.5), 100.0, 1.25],
		[DIR + "rhodo-dome.glb", Vector2(7.4, 17.9), 300.0, 0.8],
		[DIR + "rhodo-old.glb", Vector2(10.9, 19.2), 150.0, 1.2],
		[DIR + "rhodo-blush.glb", Vector2(12.3, 17.7), 15.0, 0.85],
		[DIR + "rhodo-dome.glb", Vector2(15.2, 18.7), 80.0, 1.35],
		[DIR + "rhodo-sprig.glb", Vector2(14.0, 17.4), 250.0, 0.8],
		[DIR + "rhodo-blush.glb", Vector2(18.0, 19.3), 330.0, 1.3],
		[DIR + "rhodo-thicket.glb", Vector2(-18.5, -9.4), 84.0, 0.95],
		[DIR + "rhodo-sprig.glb", Vector2(-17.4, -6.9), 10.0, 1.0],
		[DIR + "rhodo-dome.glb", Vector2(-18.3, -3.6), 120.0, 1.3],
		[DIR + "rhodo-catawba.glb", Vector2(-19.3, -1.9), 30.0, 1.1],
		[DIR + "rhodo-blush.glb", Vector2(-17.6, -0.4), 200.0, 0.75],
		[DIR + "rhodo-old.glb", Vector2(-18.6, 4.4), 260.0, 1.1],
		[DIR + "rhodo-sprig.glb", Vector2(-17.4, 5.8), 70.0, 1.2],
		[DIR + "rhodo-thicket.glb", Vector2(-18.8, 9.8), 98.0, 1.1],
		[DIR + "rhodo-blush.glb", Vector2(-17.7, 12.6), 290.0, 0.9],
		[DIR + "rhodo-catawba.glb", Vector2(-18.7, 15.6), 160.0, 1.3],
		[DIR + "rhodo-dome.glb", Vector2(18.7, -11.2), 20.0, 1.15],
		[DIR + "rhodo-sprig.glb", Vector2(17.5, -9.6), 140.0, 1.2],
		[DIR + "rhodo-old.glb", Vector2(18.9, -5.6), 310.0, 1.0],
		[DIR + "rhodo-blush.glb", Vector2(17.8, -3.9), 75.0, 1.1],
		[DIR + "rhodo-catawba.glb", Vector2(18.3, 0.8), 220.0, 1.35],
		[DIR + "rhodo-sprig.glb", Vector2(17.4, 2.2), 15.0, 0.9],
		[DIR + "rhodo-dome.glb", Vector2(19.4, 3.1), 170.0, 0.9],
		[DIR + "rhodo-thicket.glb", Vector2(18.5, 7.6), 280.0, 1.05],
		[DIR + "rhodo-sprig.glb", Vector2(17.5, 10.6), 40.0, 1.1],
		[DIR + "rhodo-catawba.glb", Vector2(18.9, 13.1), 350.0, 0.95],
		[DIR + "rhodo-blush.glb", Vector2(17.8, 15.3), 110.0, 1.25],
		# Wild: trail blazes beside the trail, log steps across it where it climbs.
		{"model": DIR + "trail-blaze-post.glb", "at": Vector2(2.2, -20.0), "block": Vector3(0.2, 1.3, 0.2)},
		{"model": DIR + "trail-blaze-post.glb", "at": Vector2(2.6, -30.0), "block": Vector3(0.2, 1.3, 0.2)},
		{"model": DIR + "trail-blaze-post.glb", "at": Vector2(5.6, -40.5), "block": Vector3(0.2, 1.3, 0.2)},
		{"model": DIR + "trail-blaze-post.glb", "at": Vector2(4.4, -46.0), "block": Vector3(0.2, 1.3, 0.2)},
		{"model": DIR + "trail-blaze-post.glb", "at": Vector2(-3.6, -54.2), "block": Vector3(0.2, 1.3, 0.2)},
		[DIR + "log-step.glb", Vector2(0.0, -19.0), 0.0],
		[DIR + "log-step.glb", Vector2(0.0, -21.0), 0.0],
		[DIR + "log-step.glb", Vector2(0.0, -23.0), 0.0],
		[DIR + "log-step.glb", Vector2(0.64, -31.0), -12.0],
		[DIR + "log-step.glb", Vector2(1.07, -33.0), -12.0],
		[DIR + "log-step.glb", Vector2(1.5, -35.0), -12.0],
		[DIR + "log-step.glb", Vector2(2.79, -41.0), -12.0],
		[DIR + "log-step.glb", Vector2(2.75, -43.0), 14.0],
		# Wild: layered slate outcrops and small slate rocks, flame azaleas on the balds.
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(-6.5, -24.0), "turn": 30.0, "block": Vector3(2.8, 1.2, 1.4)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(15.6, -24.6), "turn": 160.0, "scale": 0.8, "block": Vector3(2.3, 1.0, 1.2)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(-9.8, -38.5), "turn": 75.0, "scale": 0.8, "block": Vector3(2.3, 1.0, 1.2)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(15.3, -41.2), "turn": 210.0, "block": Vector3(2.8, 1.2, 1.4)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(-6.5, -53.5), "turn": 300.0, "block": Vector3(2.8, 1.2, 1.4)},
		{"model": DIR + "rock-outcrop.glb", "at": Vector2(17.0, -45.0), "turn": 120.0, "scale": 0.9, "block": Vector3(2.6, 1.1, 1.3)},
		{"model": "res://assets/story/wild/rock-small.glb", "at": Vector2(4.0, -22.0), "block": Vector3(0.8, 0.5, 0.8)},
		{"model": "res://assets/story/wild/rock-small.glb", "at": Vector2(-13.5, -20.5), "turn": 110.0, "scale": 1.2, "block": Vector3(0.9, 0.6, 0.9)},
		{"model": "res://assets/story/wild/rock-small.glb", "at": Vector2(-1.5, -36.0), "turn": 200.0, "block": Vector3(0.8, 0.5, 0.8)},
		{"model": "res://assets/story/wild/rock-small.glb", "at": Vector2(9.0, -42.0), "turn": 30.0, "scale": 0.8},
		{"model": "res://assets/story/wild/rock-small.glb", "at": Vector2(12.0, -54.0), "turn": 80.0, "scale": 1.1},
		{"model": DIR + "azalea-bush.glb", "at": Vector2(-17.0, -27.0), "block": Vector3(1.0, 1.0, 1.0)},
		{"model": DIR + "azalea-bush.glb", "at": Vector2(17.5, -34.0), "turn": 60.0, "block": Vector3(1.0, 1.0, 1.0)},
		{"model": DIR + "azalea-bush.glb", "at": Vector2(-13.5, -35.0), "turn": 120.0, "block": Vector3(1.0, 1.0, 1.0)},
		# Wild: the Rhododendron Gardens round the boardwalk loop (12, -30): seven inside, seven outside
		# on its west and south sides; four domes at the trail's start.
		[DIR + "rhodo-old.glb", Vector2(12.0, -30.2), 0.0, 1.1],
		[DIR + "rhodo-catawba.glb", Vector2(10.4, -29.0), 50.0, 0.8],
		[DIR + "rhodo-blush.glb", Vector2(13.3, -28.6), 100.0, 0.75],
		[DIR + "rhodo-catawba.glb", Vector2(11.0, -31.8), 150.0, 0.85],
		[DIR + "rhodo-dome.glb", Vector2(13.6, -31.5), 200.0, 0.7],
		[DIR + "rhodo-blush.glb", Vector2(12.3, -27.8), 250.0, 0.6],
		[DIR + "rhodo-sprig.glb", Vector2(9.9, -30.6), 300.0, 1.1],
		[DIR + "rhodo-dome.glb", Vector2(5.4, -30.6), 20.0, 0.95],
		[DIR + "rhodo-sprig.glb", Vector2(5.0, -32.1), 90.0, 1.2],
		[DIR + "rhodo-thicket.glb", Vector2(7.3, -34.9), 340.0, 0.75],
		[DIR + "rhodo-catawba.glb", Vector2(14.6, -34.1), 200.0, 0.7],
		[DIR + "rhodo-blush.glb", Vector2(9.0, -25.0), 240.0, 0.8],
		{"model": DIR + "rhodo-catawba.glb", "at": Vector2(17.6, -27.2), "turn": 300.0, "scale": 0.9, "block": Vector3(1.6, 1.1, 1.6)},
		{"model": DIR + "rhodo-dome.glb", "at": Vector2(15.6, -36.5), "turn": 330.0, "scale": 0.8, "block": Vector3(1.5, 1.0, 1.5)},
		{"model": DIR + "rhodo-blush.glb", "at": Vector2(-4.0, -18.0), "block": Vector3(1.8, 1.2, 1.8)},
		[DIR + "rhodo-blush.glb", Vector2(-6.0, -19.5), 90.0, 0.8],
		{"model": DIR + "rhodo-dome.glb", "at": Vector2(4.5, -18.2), "turn": 180.0, "block": Vector3(1.8, 1.2, 1.8)},
		[DIR + "rhodo-catawba.glb", Vector2(6.5, -19.6), 270.0, 0.8],
		# Wild: a bench on the garden deck, the fire ring before the shelter.
		{"model": DIR + "log-bench.glb", "at": Vector2(15.1, -30.9), "turn": 270.0, "block": Vector3(1.7, 0.6, 0.4)},
		[DIR + "fire-ring.glb", Vector2(-12.0, -39.0), 0.0],
		# Star kites flying from posts on the windy balds.
		{"model": DIR + "kite-post.glb", "at": Vector2(3.4, -26.4), "block": Vector3(0.2, 1.0, 0.2)},
		{"model": DIR + "kite-post.glb", "at": Vector2(6.8, -55.0), "turn": 20.0, "scale": 1.2, "block": Vector3(0.2, 1.2, 0.2)},
		# Hikers' cairns: by the trailhead, the shop's lawn and the arrival corner in town, and beside the trail and on the balds.
		{"model": DIR + "cairn.glb", "at": Vector2(5.6, -14.0), "turn": 20.0, "scale": 0.8, "block": Vector3(0.6, 0.8, 0.6)},
		{"model": DIR + "cairn.glb", "at": Vector2(11.0, -10.6), "turn": 140.0, "block": Vector3(0.7, 0.9, 0.7)},
		{"model": DIR + "cairn.glb", "at": Vector2(10.6, 12.6), "turn": 70.0, "scale": 0.7, "block": Vector3(0.5, 0.7, 0.5)},
		{"model": DIR + "cairn.glb", "at": Vector2(-2.6, -25.0), "turn": 200.0, "block": Vector3(0.7, 0.9, 0.7)},
		{"model": DIR + "cairn.glb", "at": Vector2(-17.0, -21.0), "turn": 300.0, "scale": 1.2, "block": Vector3(0.85, 1.1, 0.85)},
		{"model": DIR + "cairn.glb", "at": Vector2(-2.8, -50.5), "turn": 90.0, "block": Vector3(0.7, 0.9, 0.7)},
	],
	"rocks": [],
	"water": [[Vector2(-16.0, -45.0), 1.4]],
	"trees": [
		{"at": Vector2(-14.0, -11.3), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		# Town: a group north-east, one behind the Star Dome, two young firs by the inn.
		{"at": Vector2(11.6, -14.4), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(13.3, -14.7), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(14.6, -12.8), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(12.3, -12.4), "kind": DIR + "fir-young.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(14.7, -10.6), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(-14.6, -13.6), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(-14.8, -9.0), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(-14.3, -6.8), "kind": DIR + "fir-young.glb", "size": 1.1, "radius": 0.4},
		{"at": Vector2(-14.2, 1.8), "kind": DIR + "fir-young.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(-14.4, 9.0), "kind": DIR + "fir-young.glb", "size": 0.9, "radius": 0.4},
		# Wild: a grove round the shelter, one behind the lookout, six young firs alone on the balds.
		{"at": Vector2(-18.9, -35.4), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(-18.9, -39.2), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(-11.0, -35.0), "kind": DIR + "fir-young.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(-19.0, -43.0), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.4},
		{"at": Vector2(-13.0, -43.2), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(17.6, -48.0), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(17.8, -52.5), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(10.8, -53.6), "kind": DIR + "fir-young.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(15.5, -54.6), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.5},
		{"at": Vector2(-7.5, -27.5), "kind": DIR + "fir-young.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(8.0, -25.0), "kind": DIR + "fir-young.glb", "size": 0.9, "radius": 0.4},
		{"at": Vector2(-10.0, -44.0), "kind": DIR + "fir-young.glb", "size": 1.1, "radius": 0.4},
		{"at": Vector2(6.0, -51.0), "kind": DIR + "fir-young.glb", "size": 1.0, "radius": 0.4},
		{"at": Vector2(-15.0, -31.0), "kind": DIR + "fir-young.glb", "size": 1.2, "radius": 0.4},
		{"at": Vector2(9.5, -50.5), "kind": DIR + "fir-young.glb", "size": 0.9, "radius": 0.4},
		# Wild: the spruce groves outside its sides and the dark wall past its north wall.
		{"at": Vector2(-22.3, -18.5), "kind": DIR + "fir-full.glb", "size": 0.82, "block": false},
		{"at": Vector2(-22.8, -21.6), "kind": DIR + "fir-slim.glb", "size": 1.09, "block": false},
		{"at": Vector2(-22.17, -24.7), "kind": DIR + "fir-full.glb", "size": 0.88, "block": false},
		{"at": Vector2(-21.84, -27.8), "kind": DIR + "fir-full.glb", "size": 0.89, "block": false},
		{"at": Vector2(-22.55, -30.9), "kind": DIR + "fir-slim.glb", "size": 1.09, "block": false},
		{"at": Vector2(-22.7, -34.0), "kind": DIR + "fir-full.glb", "size": 0.82, "block": false},
		{"at": Vector2(-21.95, -37.1), "kind": DIR + "fir-slim.glb", "size": 0.98, "block": false},
		{"at": Vector2(-21.99, -40.2), "kind": DIR + "fir-full.glb", "size": 1.04, "block": false},
		{"at": Vector2(-22.73, -43.3), "kind": DIR + "fir-full.glb", "size": 0.8, "block": false},
		{"at": Vector2(-22.5, -46.4), "kind": DIR + "fir-slim.glb", "size": 1.06, "block": false},
		{"at": Vector2(-21.82, -49.5), "kind": DIR + "fir-full.glb", "size": 0.95, "block": false},
		{"at": Vector2(-22.23, -52.6), "kind": DIR + "fir-slim.glb", "size": 0.84, "block": false},
		{"at": Vector2(-22.8, -55.7), "kind": DIR + "fir-full.glb", "size": 1.1, "block": false},
		{"at": Vector2(-22.25, -58.8), "kind": DIR + "fir-full.glb", "size": 0.86, "block": false},
		{"at": Vector2(22.3, -18.5), "kind": DIR + "fir-full.glb", "size": 1.08, "block": false},
		{"at": Vector2(22.8, -21.6), "kind": DIR + "fir-slim.glb", "size": 0.93, "block": false},
		{"at": Vector2(22.17, -24.7), "kind": DIR + "fir-full.glb", "size": 0.86, "block": false},
		{"at": Vector2(21.84, -27.8), "kind": DIR + "fir-full.glb", "size": 1.1, "block": false},
		{"at": Vector2(22.55, -30.9), "kind": DIR + "fir-slim.glb", "size": 0.85, "block": false},
		{"at": Vector2(22.7, -34.0), "kind": DIR + "fir-full.glb", "size": 0.94, "block": false},
		{"at": Vector2(21.95, -37.1), "kind": DIR + "fir-slim.glb", "size": 1.07, "block": false},
		{"at": Vector2(21.99, -40.2), "kind": DIR + "fir-full.glb", "size": 0.8, "block": false},
		{"at": Vector2(22.73, -43.3), "kind": DIR + "fir-full.glb", "size": 1.03, "block": false},
		{"at": Vector2(22.5, -46.4), "kind": DIR + "fir-slim.glb", "size": 0.99, "block": false},
		{"at": Vector2(21.82, -49.5), "kind": DIR + "fir-full.glb", "size": 0.81, "block": false},
		{"at": Vector2(22.23, -52.6), "kind": DIR + "fir-slim.glb", "size": 1.09, "block": false},
		{"at": Vector2(22.8, -55.7), "kind": DIR + "fir-full.glb", "size": 0.9, "block": false},
		{"at": Vector2(22.25, -58.8), "kind": DIR + "fir-full.glb", "size": 0.88, "block": false},
		{"at": Vector2(-23.0, -62.5), "kind": DIR + "fir-full.glb", "size": 1.0, "block": false},
		{"at": Vector2(-19.46, -63.92), "kind": DIR + "fir-slim.glb", "size": 1.13, "block": false},
		{"at": Vector2(-15.92, -61.58), "kind": DIR + "fir-full.glb", "size": 1.12, "block": false},
		{"at": Vector2(-12.38, -61.67), "kind": DIR + "fir-slim.glb", "size": 0.98, "block": false},
		{"at": Vector2(-8.85, -63.95), "kind": DIR + "fir-full.glb", "size": 0.86, "block": false},
		{"at": Vector2(-5.31, -62.39), "kind": DIR + "fir-slim.glb", "size": 0.89, "block": false},
		{"at": Vector2(-1.77, -61.12), "kind": DIR + "fir-full.glb", "size": 1.05, "block": false},
		{"at": Vector2(1.77, -63.5), "kind": DIR + "fir-slim.glb", "size": 1.15, "block": false},
		{"at": Vector2(5.31, -63.23), "kind": DIR + "fir-full.glb", "size": 1.09, "block": false},
		{"at": Vector2(8.85, -61.02), "kind": DIR + "fir-slim.glb", "size": 0.93, "block": false},
		{"at": Vector2(12.38, -62.72), "kind": DIR + "fir-full.glb", "size": 0.85, "block": false},
		{"at": Vector2(15.92, -63.83), "kind": DIR + "fir-slim.glb", "size": 0.93, "block": false},
		{"at": Vector2(19.46, -61.41), "kind": DIR + "fir-full.glb", "size": 1.09, "block": false},
		{"at": Vector2(23.0, -61.87), "kind": DIR + "fir-slim.glb", "size": 1.15, "block": false},
		# Spruce on the land's lip past the town's fence, black against the cloud sea (none stands where it
		# could hide ground the tamer walks): wind-flagged ones nearest the drop, full ones behind.
		{"at": Vector2(-21.0, -12.5), "kind": DIR + "fir-full.glb", "size": 0.9, "block": false},
		{"at": Vector2(-22.6, -8.8), "kind": DIR + "fir-slim.glb", "size": 1.0, "block": false},
		{"at": Vector2(-20.6, -5.0), "kind": DIR + "fir-flagged.glb", "size": 1.0, "turn": 180.0, "block": false},
		{"at": Vector2(-21.4, 6.5), "kind": DIR + "fir-flagged.glb", "size": 0.85, "turn": 170.0, "block": false},
		{"at": Vector2(-22.8, 9.6), "kind": DIR + "fir-full.glb", "size": 0.8, "block": false},
		{"at": Vector2(-21.0, 13.2), "kind": DIR + "fir-slim.glb", "size": 0.85, "block": false},
		{"at": Vector2(21.2, -12.0), "kind": DIR + "fir-slim.glb", "size": 1.05, "block": false},
		{"at": Vector2(22.8, -1.5), "kind": DIR + "fir-full.glb", "size": 0.85, "block": false},
		{"at": Vector2(20.8, 2.6), "kind": DIR + "fir-flagged.glb", "size": 0.95, "block": false},
		{"at": Vector2(21.6, 10.8), "kind": DIR + "fir-full.glb", "size": 0.9, "block": false},
		{"at": Vector2(-14.0, 21.2), "kind": DIR + "fir-flagged.glb", "size": 0.9, "turn": 10.0, "block": false},
		{"at": Vector2(-11.2, 22.8), "kind": DIR + "fir-full.glb", "size": 0.75, "block": false},
		{"at": Vector2(12.6, 21.4), "kind": DIR + "fir-flagged.glb", "size": 0.8, "turn": -15.0, "block": false},
		{"at": Vector2(15.0, 22.6), "kind": DIR + "fir-slim.glb", "size": 0.8, "block": false},
		# Wind-flagged spruce alone on the wild's balds (young-sized, so none hides the trail).
		{"at": Vector2(-14.0, -22.5), "kind": DIR + "fir-flagged.glb", "size": 0.6, "radius": 0.3},
		{"at": Vector2(-18.2, -30.2), "kind": DIR + "fir-flagged.glb", "size": 0.55, "turn": 20.0, "radius": 0.3},
	],
	# Blue-grey mountain slate with moss in its joints; the second colour is golden sedge in broad soft sweeps
	# (the heather and blueberry are plants of their own: meadow-town, meadow-wild).
	# The last star gate, at the trail's end (StarGate; docs/after-the-ending.md).
	"gate": {"at": Vector2(0.4, -54.6), "to": "star-garden"},
	"ground": {"path": "flagstone", "piece": Vector2(0.62, 0.5),
			"colours": [Color(0.52, 0.53, 0.56), Color(0.35, 0.39, 0.47), Color(0.17, 0.27, 0.12)],
			"kerb": 0.2, "kerb_colour": Color(0.27, 0.3, 0.36),
			"second": Color(0.5, 0.46, 0.25), "second_share": 0.3, "second_size": 7.0},
	"terrain": {
		# The high bald rising past the wild's north wall (only the edges rise; the walkable ground is flat).
		"hills": [{"at": Vector2(0.0, -68.0), "size": Vector2(46.0, 12.0), "height": 3.2, "colour": Color(0.42, 0.52, 0.34)},
				{"at": Vector2(-16.0, -64.5), "size": Vector2(12.0, 6.0), "height": 1.8, "colour": Color(0.46, 0.55, 0.36)},
				{"at": Vector2(17.0, -64.0), "size": Vector2(10.0, 6.0), "height": 1.6, "colour": Color(0.46, 0.55, 0.36)}],
	},
	# High and windswept: a cold blue-white sun, blue shade, a lilac haze (cooler than any valley town).
	"light": {"sun": Color(0.9, 0.94, 1.06), "sun_energy": 1.1, "ambient": Color(0.84, 0.9, 1.14),
			"fog": Color(0.84, 0.84, 1.0), "saturation": 1.05,
			# Fog drifting over the balds in the morning.
			"mist": 0.6},
	# Big sky colours at the edges: a rose dawn, a clear blue noon, a magenta dusk; at night the haze (and so the
	# cloud sea under it) sinks to a deep blue, darker than the lit town.
	"sky": {"tint": {"dawn": Color(1.0, 0.74, 0.9), "noon": Color(0.9, 0.97, 1.12), "dusk": Color(0.98, 0.58, 0.96),
			"night": Color(0.34, 0.38, 0.82)}, "clouds": Color(0.94, 0.94, 1.06)},
	"ambient": [
		{"sound": "wind", "volume": 0.5},
		{"sound": "birds", "volume": 0.1},
		{"sound": "leaves", "at": Vector2(13.0, -12.5), "reach": 5.0, "volume": 0.25},
		{"sound": "leaves", "at": Vector2(-14.5, -10.0), "reach": 5.0, "volume": 0.25},
		{"sound": "leaves", "at": Vector2(-22.0, -36.0), "reach": 8.0, "volume": 0.3},
		{"sound": "leaves", "at": Vector2(22.0, -36.0), "reach": 8.0, "volume": 0.3},
		{"sound": "water", "at": Vector2(4.4, 13.0), "reach": 3.0, "volume": 0.3},
		{"sound": "water", "at": Vector2(-16.0, -45.0), "reach": 4.0, "volume": 0.35},
		{"sound": "bell", "at": Vector2(-5.8, 6.6), "reach": 3.0, "volume": 0.08},
	],
	"signpost": {"words": ["Summit Trail"]},
	# No summit tune of its own (GameAudio.LOOPS): the calm title tune plays in town and rooms, the shared wild
	# tune in the Highlands. Another loop is one name here.
	"music": {"town": "title", "room": "title"},
	"people": {
		"who": {
			"lumi": {"hat": DIR + "beanie.glb"},
			"orbit": {"hat": DIR + "felt-hat.glb", "hat_at": Vector3(0.0, 1.666, 0.0)},
			"astra": {"hat": DIR + "hood.glb", "hat_at": Vector3(0.0, 1.645, -0.03)},
			"vega": {"hat": DIR + "climb-helmet.glb"},
		},
	},
}
