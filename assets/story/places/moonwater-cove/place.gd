extends RefCounted
## Moonwater Cove, the small place behind the star gate in the river gorge (GamePlaces.BEYOND, PlaceMaps.BEYOND): its whole
## data, in the world kit's keys (docs/world-kit.md) and those of a place behind a star gate: walk, start, gate, shells
## (the singing shells to step on), tides (the water's line before the first one and after each), moon (the round hole
## overhead: its light and its picture on the pool), guardian. docs/after-the-ending.md has the idea.
##
## The one idea: a sea cave at high tide, lit by the moon through a hole in its roof. The player walks the sea away: every
## shell they step on sings, and the water draws back over the sand to the next one, until the cave lies dry and the
## moon pool's guardian comes up. Rock worn smooth by the tide closes it in.
## Spots are metres from the place's middle line (x east, -z north). Models: blender/cove_models.py.

const DIR: String = "res://assets/story/places/moonwater-cove/"

const PLACE: Dictionary = {
	"origin": Vector3(-400.0, 0.0, 0.0),
	"walk": Rect2(-15.0, -37.0, 30.0, 39.0),
	"start": Vector2(0.0, -4.9),
	"gate": {"at": Vector2(0.0, 0.0), "to": "shellport"},
	"look": {
		# Sand by moonlight.
		"grass": [Color(0.62, 0.52, 0.52), Color(0.95, 0.83, 0.74), Color(1.0, 0.92, 0.8)],
		"leaves": [Color(0.12, 0.3, 0.38), Color(0.16, 0.44, 0.46), Color(0.3, 0.62, 0.6)],
		"dirt": Color(1.0, 0.92, 0.8),
		"tall_grass": Color(0.45, 0.8, 5.5),
	},
	"ground": {"sand": true, "second": Color(0.62, 0.5, 0.55), "second_share": 0.3, "second_size": 5.0},
	# Always the middle of a moonlit night.
	"light": {"hour": 0.9, "ambient": Color(0.9, 1.0, 1.15), "ambient_energy": 1.3, "sun": Color(0.85, 0.95, 1.15), "sun_energy": 1.5,
			"exposure": 1.05, "saturation": 1.1, "fog": Color(0.7, 0.95, 1.3)},
	"sky": {"tint": Color(0.75, 0.9, 1.15)},
	"music": {"wild": "river_room"},
	"ambient": [{"sound": "water", "volume": 0.3}, {"sound": "river", "volume": 0.18, "at": Vector2(0.0, -30.0), "reach": 12.0}],
	"edge": {"model": DIR + "cove-wall.glb", "step": 3.1, "toon": false, "vary": true},
	"houses": [],
	"sea": [],
	"rocks": [],
	"wild_path": [Vector2(0.0, -4.4), Vector2(1.8, -8.2), Vector2(-1.6, -12.8), Vector2(1.6, -17.6), Vector2(-1.4, -21.8), Vector2(0.0, -25.0)],
	"water": [[Vector2(0.0, -30.6), 3.3]],
	"moon": {"at": Vector2(0.0, -30.6), "radius": 3.3, "face": Vector3(0.0, 13.4, -62.0), "wide": 15.0},
	"grass": [[Vector2(-10.4, -7.6), Vector2(5.0, 4.0)], [Vector2(11.2, -12.6), Vector2(4.6, 4.0)], [Vector2(-10.8, -17.4), Vector2(4.6, 4.0)],
			[Vector2(11.2, -22.2), Vector2(4.6, 4.0)], [Vector2(-10.0, -29.2), Vector2(5.0, 4.6)]],
	"homes": [Vector2(-6.4, -7.0), Vector2(3.6, -14.0), Vector2(-4.6, -17.4), Vector2(4.8, -21.6), Vector2(-10.4, -26.4), Vector2(10.6, -31.4)],
	"pool": ["splashfin", "gnashor", "abyssa"],
	"levels": Vector2i(31, 35),
	"shells": [Vector2(5.4, -8.2), Vector2(-7.4, -13.2), Vector2(8.0, -17.6), Vector2(-8.0, -22.0), Vector2(7.4, -26.4)],
	"tides": [-10.6, -15.4, -19.8, -24.2, -28.4, -44.0],
	"guardian": {"titan": "tsunamaw", "at": Vector2(0.0, -25.0), "level": 38, "tall": 2.3, "flag": "cove_dry"},
	"landmarks": [
		{"model": DIR + "shell-throne.glb", "at": Vector2(0.0, -35.4), "block": Vector3(9.0, 5.0, 2.6)},
		{"model": DIR + "moon-jellies.glb", "at": Vector2(-7.0, -10.0), "spin": 5.0, "backdrop": false},
		{"model": DIR + "moon-jellies.glb", "at": Vector2(7.0, -19.0), "turn": 90.0, "spin": -4.0, "backdrop": false},
		{"model": DIR + "moon-jellies.glb", "at": Vector2(-3.0, -28.0), "turn": 200.0, "spin": 5.0, "backdrop": false},
	],
	"props": [
		# Rocks the way winds round, clams with a pearl, corals.
		{"model": DIR + "tide-rock.glb", "at": Vector2(-3.6, -9.4), "turn": 20.0, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(4.4, -11.8), "turn": 160.0, "scale": 1.25, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(-12.4, -12.6), "turn": 80.0, "scale": 1.3, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(-2.2, -15.8), "turn": 250.0, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(12.6, -18.2), "turn": 300.0, "scale": 1.35, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(3.8, -19.4), "turn": 40.0, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(-4.4, -24.2), "turn": 120.0, "scale": 1.15, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "tide-rock.glb", "at": Vector2(12.4, -27.4), "turn": 200.0, "scale": 1.3, "block": Vector3(1.9, 1.4, 1.3)},
		{"model": DIR + "pearl-clam.glb", "at": Vector2(11.8, -5.2), "turn": -30.0, "block": Vector3(1.9, 1.3, 1.5)},
		{"model": DIR + "pearl-clam.glb", "at": Vector2(-12.6, -20.8), "turn": 35.0, "block": Vector3(1.9, 1.3, 1.5)},
		{"model": DIR + "pearl-clam.glb", "at": Vector2(5.8, -31.0), "turn": -25.0, "block": Vector3(1.9, 1.3, 1.5)},
		{"model": DIR + "pearl-clam.glb", "at": Vector2(-5.6, -32.4), "turn": 25.0, "block": Vector3(1.9, 1.3, 1.5)},
		{"model": DIR + "fan-coral.glb", "at": Vector2(-4.4, -2.6), "turn": 15.0, "scale": 1.1, "block": Vector3(1.4, 1.2, 0.7)},
		{"model": DIR + "fan-coral.glb", "at": Vector2(9.4, -9.6), "turn": -20.0, "scale": 1.15, "block": Vector3(1.4, 1.2, 0.7)},
		{"model": DIR + "fan-coral.glb", "at": Vector2(-11.6, -15.0), "turn": 30.0, "scale": 1.2, "block": Vector3(1.4, 1.2, 0.7)},
		{"model": DIR + "fan-coral.glb", "at": Vector2(5.4, -24.0), "turn": 10.0, "block": Vector3(1.4, 1.2, 0.7)},
		{"model": DIR + "fan-coral.glb", "at": Vector2(12.0, -33.8), "turn": -30.0, "scale": 1.3, "block": Vector3(1.4, 1.2, 0.7)},
		{"model": DIR + "tube-coral.glb", "at": Vector2(3.6, -3.0), "turn": 0.0, "block": Vector3(1.3, 1.1, 1.2)},
		{"model": DIR + "tube-coral.glb", "at": Vector2(-13.0, -4.0), "turn": 100.0, "scale": 1.2, "block": Vector3(1.3, 1.1, 1.2)},
		{"model": DIR + "tube-coral.glb", "at": Vector2(6.4, -14.6), "turn": 60.0, "block": Vector3(1.3, 1.1, 1.2)},
		{"model": DIR + "tube-coral.glb", "at": Vector2(-5.0, -20.0), "turn": 200.0, "block": Vector3(1.3, 1.1, 1.2)},
		{"model": DIR + "tube-coral.glb", "at": Vector2(-12.4, -33.6), "turn": 300.0, "scale": 1.3, "block": Vector3(1.3, 1.1, 1.2)},
		[DIR + "sea-flowers.glb", Vector2(-6.4, -4.2), 0.0, 1.1], [DIR + "sea-flowers.glb", Vector2(8.0, -5.0), 60.0, 1.1],
		[DIR + "sea-flowers.glb", Vector2(0.6, -11.0), 120.0, 1.2], [DIR + "sea-flowers.glb", Vector2(-9.8, -10.6), 200.0, 1.2],
		[DIR + "sea-flowers.glb", Vector2(12.6, -15.4), 40.0, 1.2], [DIR + "sea-flowers.glb", Vector2(0.2, -19.4), 250.0, 1.1],
		[DIR + "sea-flowers.glb", Vector2(9.4, -20.6), 300.0, 1.2], [DIR + "sea-flowers.glb", Vector2(-11.6, -24.4), 80.0, 1.2],
		[DIR + "sea-flowers.glb", Vector2(4.4, -27.8), 20.0, 1.2], [DIR + "sea-flowers.glb", Vector2(-4.6, -28.4), 160.0, 1.2],
		[DIR + "beach-bits.glb", Vector2(2.6, -6.6), 0.0, 1.1], [DIR + "beach-bits.glb", Vector2(-2.0, -7.0), 130.0, 1.0],
		[DIR + "beach-bits.glb", Vector2(-4.8, -13.0), 220.0, 1.1], [DIR + "beach-bits.glb", Vector2(5.0, -16.6), 60.0, 1.1],
		[DIR + "beach-bits.glb", Vector2(-5.6, -22.4), 310.0, 1.1], [DIR + "beach-bits.glb", Vector2(3.6, -25.8), 180.0, 1.1],
		[DIR + "kelp.glb", Vector2(9.6, -15.0), 0.0, 1.0], [DIR + "kelp.glb", Vector2(-13.4, -17.0), 70.0, 1.2],
		[DIR + "kelp.glb", Vector2(-9.6, -19.8), 140.0, 1.0], [DIR + "kelp.glb", Vector2(13.4, -24.6), 210.0, 1.2],
		[DIR + "kelp.glb", Vector2(-13.2, -27.6), 280.0, 1.2], [DIR + "kelp.glb", Vector2(9.0, -29.4), 30.0, 1.1],
		[DIR + "kelp.glb", Vector2(-8.0, -33.8), 100.0, 1.2], [DIR + "kelp.glb", Vector2(8.6, -34.2), 160.0, 1.3],
	],
	# The cave itself, its hole to the north (a "tree" is drawn in its own soft shading).
	"trees": [{"at": Vector2(0.0, 0.0), "kind": DIR + "cavern.glb", "size": 1.0, "turn": 0.0, "block": false}],
	"cuts": [-10.0, -23.0],
	"no_shadow": [DIR + "cavern.glb", DIR + "cove-wall.glb", DIR + "sea-flowers.glb", DIR + "beach-bits.glb", DIR + "kelp.glb", DIR + "fan-coral.glb", DIR + "tube-coral.glb"],
}
