extends RefCounted
## Galecrest's own keys (place id "galecrest"): merged over its entry in PlaceMaps.PLACES
## (scripts/game/place_maps.gd), a key here replacing the same key there. Every key the world kit
## knows, its default and an example: docs/world-kit.md.
##
## MADE BY make_place.gd FROM gale_layout.gd: change the layout there and run make_place.gd again
## (never edit this file by hand; tests/story/test_galecrest_place.gd checks the two agree).

const PLACE: Dictionary = {
"ambient": [{
"sound": "wind",
"volume": 0.4
}, {
"sound": "birds",
"volume": 0.1
}, {
"at": Vector2(0, -38),
"reach": 14.0,
"sound": "leaves",
"volume": 0.2
}, {
"at": Vector2(-10, -45),
"reach": 6.0,
"sound": "water",
"volume": 0.4
}, {
"at": Vector2(0, 11.2),
"reach": 3.0,
"sound": "res://assets/story/places/galecrest/sound/neon-hum.ogg",
"volume": 0.25
}, {
"at": Vector2(-9.4, -11.5),
"reach": 3.0,
"sound": "res://assets/story/places/galecrest/sound/neon-hum.ogg",
"volume": 0.25
}, {
"at": Vector2(-4.3, -8.2),
"reach": 3.0,
"sound": "res://assets/story/places/galecrest/sound/neon-hum.ogg",
"volume": 0.25
}, {
"at": Vector2(-8.3, 13.8),
"reach": 8.0,
"sound": "res://assets/story/places/galecrest/sound/busker.ogg",
"volume": 0.5
}, {
"at": Vector2(-14.3, -10.8),
"reach": 6.0,
"sound": "res://assets/story/places/galecrest/sound/creak-back.ogg",
"volume": 0.4
}, {
"at": Vector2(-11, -50),
"reach": 6.0,
"sound": "res://assets/story/places/galecrest/sound/cave-drip.ogg",
"volume": 0.5
}, {
"at": Vector2(0, -56),
"reach": 10.0,
"sound": "res://assets/story/places/galecrest/sound/turbine.ogg",
"volume": 0.3
}, {
"at": Vector2(30, -10),
"reach": 20.0,
"sound": "res://assets/story/places/galecrest/sound/crowd-far.ogg",
"volume": 0.35
}, {
"at": Vector2(26, -5),
"reach": 16.0,
"sound": "res://assets/story/places/galecrest/sound/engine-far.ogg",
"volume": 0.3
}, {
"at": Vector2(0, 26),
"reach": 18.0,
"sound": "res://assets/story/places/galecrest/sound/train-far.ogg",
"volume": 0.35
}, {
"at": Vector2(0, -60),
"reach": 40.0,
"sound": "res://assets/story/places/galecrest/sound/thunder-far.ogg",
"volume": 0.25
}],
"buildings": {
"gym": {
"door_width": 1.12,
"model": "res://assets/story/places/galecrest/models/gym-outside.glb"
},
"home": {
"door_width": 0.96,
"model": "res://assets/story/places/galecrest/models/home-outside.glb"
},
"medical": {
"door_width": 1.06,
"model": "res://assets/story/places/galecrest/models/medical-outside.glb"
},
"shop": {
"door_width": 1.02,
"model": "res://assets/story/places/galecrest/models/shop-outside.glb"
}
},
"edge": "none",
"gate": {
"at": Vector2(2, -54.6),
"to": "thunder-shelf"
},
"ground": {
"colours": [Color(0.22745098, 0.24705882, 0.29411766, 1), Color(0.27058825, 0.29411766, 0.34509805, 1), Color(0.18039216, 0.19607843, 0.23529412, 1)],
"kerb": 0.25,
"kerb_colour": Color(0.56078434, 0.53333336, 0.47843137, 1),
"lines": false,
"marks": [{
"at": Vector2(0, 0),
"colour": Color(1, 1, 1, 1),
"paint": "res://assets/story/places/galecrest/textures/ground-town-kinds.png",
"size": Vector2(32, 32),
"texture": "res://assets/story/places/galecrest/textures/ground-town.png"
}, {
"at": Vector2(0, -36),
"colour": Color(1, 1, 1, 1),
"paint": "res://assets/story/places/galecrest/textures/ground-ridge-kinds.png",
"size": Vector2(40, 40),
"texture": "res://assets/story/places/galecrest/textures/ground-ridge.png"
}, {
"at": Vector2(0, 20.85),
"colour": Color(1, 1, 1, 1),
"paint": "res://assets/story/places/galecrest/textures/ground-south-kinds.png",
"size": Vector2(40, 9.3),
"texture": "res://assets/story/places/galecrest/textures/ground-south.png"
}],
"path": "asphalt",
"second": Color(0.4862745, 0.41568628, 0.22745098, 1),
"second_share": 0.25,
"second_size": 5.0
},
"landmarks": [{
"at": Vector2(0, 11.2),
"model": "res://assets/story/places/galecrest/models/gale-sign.glb",
"turn": 0.0
}, {
"at": Vector2(-9.4, -14.2),
"block": Vector3(8.2, 5, 2.9),
"block_at": Vector3(0, 2.5, -0.05),
"model": "res://assets/story/places/galecrest/models/theatre.glb",
"turn": 0.0
}, {
"at": Vector2(9.5, 13.9),
"block": Vector3(6.6, 3.6, 2.8),
"block_at": Vector3(0, 1.8, 0.6),
"model": "res://assets/story/places/galecrest/models/depot.glb",
"turn": 0.0
}, {
"at": Vector2(-4.3, -4.2),
"block": Vector3(1.3, 2, 1.2),
"block_at": Vector3(0, 1, 0),
"model": "res://assets/story/places/galecrest/models/guitar-statue.glb",
"turn": 0.0
}, {
"at": Vector2(-14.3, -10.8),
"block": Vector3(2.4, 2, 2.4),
"block_at": Vector3(0, 1, 0),
"model": "res://assets/story/places/galecrest/models/windpump.glb",
"turn": 0.0
}, {
"at": Vector2(-14, -52.5),
"block": Vector3(8.4, 4, 4.8),
"block_at": Vector3(0, 2, -0.5),
"model": "res://assets/story/places/galecrest/models/cave-knoll.glb",
"turn": 0.0
}, {
"at": Vector2(0, -16),
"model": "res://assets/story/places/galecrest/models/gateway.glb",
"turn": 0.0
}, {
"at": Vector2(12.6, -35.4),
"block": Vector3(7, 2.1, 1.6),
"block_at": Vector3(0, 3.35, 0),
"model": "res://assets/story/places/galecrest/models/rock-arch.glb",
"turn": 0.0
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/grandstand.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/track-bank.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/town-shadows.glb"
}, {
"at": Vector2(0, 9),
"model": "res://assets/story/places/galecrest/models/rail-yard.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/hill-houses.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/hill-front.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/ridge.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/ridge-west.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/flood-beams.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-lamps-south.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-lamps-north.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-lamps-gate.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-street-south.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-street-north.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-street-gate.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-line.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-south.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-mid.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-north.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-west-1.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-west-2.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-west-3.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-west-4.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-east-1.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-east-2.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-east-3.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-edge-east-4.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-small-south.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-small-mid.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-small-north.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-small-gate.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-park.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-west-1.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-west-2.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-west-3.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-west-4.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-east-1.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-east-2.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-east-3.glb"
}, {
"at": Vector2(0, 0),
"model": "res://assets/story/places/galecrest/models/set-wild-east-4.glb"
}],
"light": {
"ambient": Color(0.92, 0.95, 1.08, 1),
"beams": 3.0,
"fog": Color(0.86, 0.92, 1.06, 1),
"fog_density": 0.45,
"saturation": 1.1,
"sun": Color(1, 0.97, 0.92, 1),
"sun_energy": 1.0,
"sun_turn": -20.0
},
"look": {
"dirt": Color(0.5764706, 0.47843137, 0.33333334, 1),
"grass": [Color(0.20784314, 0.3764706, 0.18431373, 1), Color(0.33333334, 0.5019608, 0.22745098, 1), Color(0.56078434, 0.5411765, 0.26666668, 1)],
"leaves": [Color(0.08, 0.26, 0.14, 1), Color(0.22, 0.46, 0.26, 1), Color(0.42, 0.64, 0.36, 1)],
"tall_grass": Color(0.95, 0.86, 0.6, 1)
},
"people": {
"who": {
"breeze": {
"hat": "res://assets/story/places/galecrest/models/hat-checker-cap.glb"
},
"dot": {
"hat": "res://assets/story/places/galecrest/models/hat-straw.glb",
"hat_at": Vector3(0, 1.626, 0)
},
"gusty": {
"hat": "res://assets/story/places/galecrest/models/hat-back-cap.glb"
},
"kite": {
"hat": "res://assets/story/places/galecrest/models/hat-beret.glb"
},
"skye": {
"hat": "res://assets/story/places/galecrest/models/hat-hood.glb"
},
"tuck": {
"hat": "res://assets/story/places/galecrest/models/hat-scarf.glb",
"hat_at": Vector3(0, 1.12, 0)
}
}
},
"props": [{
"at": Vector2(3.6, 12.9),
"block": Vector3(1.3, 0.8, 0.64),
"block_at": Vector3(0, 0.4, 0),
"model": "res://assets/story/places/galecrest/models/iris-planter.glb",
"turn": 0.0
}, {
"at": Vector2(-4.1, 4.4),
"block": Vector3(1.5, 0.9, 0.5),
"block_at": Vector3(0, 0.45, 0),
"model": "res://assets/story/places/galecrest/models/bench-west.glb",
"turn": 90.0
}, {
"at": Vector2(4.3, 4.6),
"block": Vector3(1.5, 0.9, 0.5),
"block_at": Vector3(0, 0.45, 0),
"model": "res://assets/story/places/galecrest/models/bench-east.glb",
"turn": -90.0
}, {
"at": Vector2(-4.3, -8.2),
"block": Vector3(0.9, 1.7, 0.65),
"block_at": Vector3(0, 0.85, 0.04),
"model": "res://assets/story/places/galecrest/models/jukebox.glb",
"turn": 90.0
}, {
"against": true,
"at": Vector2(-4.4, -13.6),
"block": Vector3(1.4, 1.5, 1.1),
"block_at": Vector3(0, 0.75, 0),
"model": "res://assets/story/places/galecrest/models/popcorn-cart.glb",
"turn": -20.0
}, {
"against": true,
"at": Vector2(-13.2, -9.8),
"block": Vector3(0.95, 0.6, 0.5),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/hay-bale.glb",
"turn": 20.0
}, {
"against": true,
"at": Vector2(-12.4, -11.6),
"block": Vector3(0.95, 0.6, 0.5),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/hay-bale.glb",
"turn": -35.0
}, ["res://assets/story/places/galecrest/models/checker-flag.glb", Vector2(7.2, -4.6), 0.0], ["res://assets/story/places/galecrest/models/checker-flag.glb", Vector2(10, -4.6), 0.0], {
"at": Vector2(5.7, -4.1),
"block": Vector3(0.7, 1, 0.7),
"block_at": Vector3(0, 0.5, 0),
"model": "res://assets/story/places/galecrest/models/tyre-stack.glb",
"turn": 0.0
}, {
"at": Vector2(12, -4.2),
"block": Vector3(0.7, 1, 0.7),
"block_at": Vector3(0, 0.5, 0),
"model": "res://assets/story/places/galecrest/models/tyre-stack.glb",
"turn": 30.0
}, {
"at": Vector2(14.3, -3.6),
"block": Vector3(0.6, 2, 0.6),
"block_at": Vector3(0, 1, 0),
"model": "res://assets/story/places/galecrest/models/weather-mast.glb",
"turn": 0.0
}, {
"at": Vector2(-13.6, 3),
"block": Vector3(1, 1, 1),
"block_at": Vector3(0, 0.5, 0),
"model": "res://assets/story/places/galecrest/models/cafe-table.glb",
"turn": 0.0
}, {
"at": Vector2(-13.6, 6.2),
"block": Vector3(1, 1, 1),
"block_at": Vector3(0, 0.5, 0),
"model": "res://assets/story/places/galecrest/models/cafe-table.glb",
"turn": 22.0
}, {
"at": Vector2(4.4, 6.4),
"block": Vector3(1.3, 0.8, 0.64),
"block_at": Vector3(0, 0.4, 0),
"model": "res://assets/story/places/galecrest/models/iris-planter.glb",
"turn": 0.0
}, {
"at": Vector2(12.6, 6.4),
"block": Vector3(1.3, 0.8, 0.64),
"block_at": Vector3(0, 0.4, 0),
"model": "res://assets/story/places/galecrest/models/iris-planter.glb",
"turn": 0.0
}, {
"at": Vector2(13.4, 2.2),
"block": Vector3(0.6, 1.1, 0.6),
"block_at": Vector3(0, 0.55, 0),
"model": "res://assets/story/places/galecrest/models/drinking-fountain.glb",
"turn": -90.0
}, {
"at": Vector2(13.6, 4.6),
"block": Vector3(1.5, 0.9, 0.5),
"block_at": Vector3(0, 0.45, 0),
"model": "res://assets/story/places/galecrest/models/bench-east.glb",
"turn": -90.0
}, {
"at": Vector2(-8.3, 13.8),
"block": Vector3(2.6, 0.42, 2),
"block_at": Vector3(0, 0.21, 0.2),
"model": "res://assets/story/places/galecrest/models/busker-stage.glb",
"turn": 0.0
}, {
"against": true,
"at": Vector2(-11.6, 12.8),
"block": Vector3(0.95, 0.6, 0.5),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/hay-bale.glb",
"turn": 90.0
}, {
"against": true,
"at": Vector2(-11.6, 14.3),
"block": Vector3(0.95, 0.6, 0.5),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/hay-bale.glb",
"turn": 90.0
}, {
"against": true,
"at": Vector2(-13, 13.6),
"block": Vector3(0.95, 0.6, 0.5),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/hay-bale.glb",
"turn": 0.0
}, {
"against": true,
"at": Vector2(6.8, 12.4),
"block": Vector3(1.9, 1.1, 0.85),
"block_at": Vector3(0.25, 0.55, 0),
"model": "res://assets/story/places/galecrest/models/luggage-cart.glb",
"turn": 0.0
}, {
"at": Vector2(12.6, 12.3),
"block": Vector3(1.5, 0.9, 0.5),
"block_at": Vector3(0, 0.45, 0),
"model": "res://assets/story/places/galecrest/models/bench-east.glb",
"turn": 0.0
}, {
"at": Vector2(9, -51.5),
"block": Vector3(2.2, 1.3, 1.8),
"block_at": Vector3(0, 0.65, 0),
"model": "res://assets/story/places/galecrest/models/outcrop-big.glb",
"turn": 60.0
}, {
"at": Vector2(-5.2, -33.4),
"block": Vector3(1.5, 0.55, 1.2),
"block_at": Vector3(0, 0.28, 0),
"model": "res://assets/story/places/galecrest/models/outcrop-small.glb",
"turn": 90.0
}, {
"at": Vector2(-14.5, -40),
"block": Vector3(2.2, 1.3, 1.8),
"block_at": Vector3(0, 0.65, 0),
"model": "res://assets/story/places/galecrest/models/outcrop-big.glb",
"turn": 20.0
}, {
"at": Vector2(13.5, -21),
"block": Vector3(1.5, 0.55, 1.2),
"block_at": Vector3(0, 0.28, 0),
"model": "res://assets/story/places/galecrest/models/outcrop-small.glb",
"turn": 110.0
}, {
"at": Vector2(-16.6, -29.5),
"block": Vector3(2.9, 2.6, 2.6),
"block_at": Vector3(0, 1.3, 0.05),
"model": "res://assets/story/places/galecrest/models/storm-hut.glb",
"turn": 90.0
}, ["res://assets/story/places/galecrest/models/kite.glb", Vector2(-16.5, -48), 0.0], {
"at": Vector2(-5, -28.3),
"block": Vector3(1.7, 0.6, 0.45),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/log-bench.glb",
"turn": 80.0
}, {
"at": Vector2(3, -27.2),
"block": Vector3(1.7, 0.6, 0.45),
"block_at": Vector3(0, 0.3, 0),
"model": "res://assets/story/places/galecrest/models/log-bench.glb",
"turn": -80.0
}, {
"at": Vector2(-6.5, -50),
"block": Vector3(1.7, 0.8, 1.5),
"block_at": Vector3(0, 0.4, 0),
"model": "res://assets/story/places/galecrest/models/picnic-table.glb",
"turn": 15.0
}, {
"at": Vector2(-18.2, -41.8),
"block": Vector3(3, 1.2, 1.8),
"block_at": Vector3(0, 0.6, 0),
"model": "res://assets/story/places/galecrest/models/limestone-shelf.glb",
"turn": 90.0
}, {
"at": Vector2(18, -31),
"block": Vector3(3, 1.2, 1.8),
"block_at": Vector3(0, 0.6, 0),
"model": "res://assets/story/places/galecrest/models/limestone-shelf.glb",
"turn": -90.0
}, {
"at": Vector2(-2, -18.25),
"block": Vector3(10.5, 1.1, 0.4),
"block_at": Vector3(4.5, 0.55, 0),
"model": "res://assets/story/places/galecrest/models/split-rail-fence.glb",
"turn": 90.0
}, ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-2, -19.75), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-2, -21.25), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-2, -22.75), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-2, -24.25), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-2, -25.75), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-2, -27.25), 90.0], {
"at": Vector2(2, -18.166666),
"block": Vector3(4, 1.1, 0.4),
"block_at": Vector3(1.3333334, 0.55, 0),
"model": "res://assets/story/places/galecrest/models/split-rail-fence.glb",
"turn": 90.0
}, ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(2, -19.5), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(2, -20.833334), 90.0], {
"at": Vector2(-4, -33.833332),
"block": Vector3(5, 1.1, 0.4),
"block_at": Vector3(1.6666666, 0.55, 0),
"model": "res://assets/story/places/galecrest/models/split-rail-fence.glb",
"turn": 90.0
}, ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-4, -35.5), 90.0], ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(-4, -37.166668), 90.0], {
"at": Vector2(6.6, -20),
"block": Vector3(3.1999989, 1.1, 0.4),
"block_at": Vector3(0.7999997, 0.55, 0),
"model": "res://assets/story/places/galecrest/models/split-rail-fence.glb",
"turn": 90.0
}, ["res://assets/story/places/galecrest/models/split-rail-fence.glb", Vector2(6.6, -21.6), 90.0], {
"against": true,
"at": Vector2(9.8, -35.4),
"block": Vector3(1.6, 2.4, 1.7),
"block_at": Vector3(0, 1.2, 0),
"model": "res://assets/story/places/galecrest/models/outcrop-small.glb",
"turn": 0.0
}, {
"against": true,
"at": Vector2(15.400001, -35.4),
"block": Vector3(1.6, 2.4, 1.7),
"block_at": Vector3(0, 1.2, 0),
"model": "res://assets/story/places/galecrest/models/outcrop-small.glb",
"turn": 0.0
}],
"rocks": [["log", Vector2(-7, -21.5), 80.0, 1.0]],
"signpost": {
"words": ["Line Street"]
},
"sky": {
"clouds": Color(0.88, 0.88, 1, 1),
"tint": {
"dawn": Color(1, 0.93, 0.88, 1),
"dusk": Color(0.95, 0.78, 0.95, 1),
"night": Color(0.82, 0.8, 1.12, 1),
"noon": Color(0.92, 0.98, 1.08, 1)
}
},
"trees": [Vector2(-5, -54), {
"at": Vector2(14.5, -1.5),
"kind": "res://assets/story/places/galecrest/models/oak.glb",
"radius": 0.45,
"size": 1.0,
"turn": 0.0
}, {
"at": Vector2(-14.5, -1.5),
"kind": "res://assets/story/places/galecrest/models/oak.glb",
"radius": 0.45,
"size": 1.0,
"turn": 70.0
}, {
"at": Vector2(14, 9.5),
"kind": "res://assets/story/places/galecrest/models/oak.glb",
"radius": 0.45,
"size": 1.0,
"turn": 140.0
}, {
"at": Vector2(-14, 9.5),
"kind": "res://assets/story/places/galecrest/models/oak.glb",
"radius": 0.45,
"size": 1.0,
"turn": 210.0
}, {
"at": Vector2(-16.5, -22),
"kind": "res://assets/story/places/galecrest/models/pine-bent.glb",
"radius": 0.4,
"size": 0.9,
"turn": 0.0
}, {
"at": Vector2(16.5, -26),
"kind": "res://assets/story/places/galecrest/models/pine-bent.glb",
"radius": 0.4,
"size": 1.0,
"turn": 0.0
}, {
"at": Vector2(-16, -34),
"kind": "res://assets/story/places/galecrest/models/pine-bent.glb",
"radius": 0.4,
"size": 1.1,
"turn": 0.0
}, {
"at": Vector2(-16.5, -48),
"kind": "res://assets/story/places/galecrest/models/pine-bent.glb",
"radius": 0.4,
"size": 0.9,
"turn": 0.0
}, {
"at": Vector2(16, -52),
"kind": "res://assets/story/places/galecrest/models/pine-bent.glb",
"radius": 0.4,
"size": 1.0,
"turn": 0.0
}, {
"at": Vector2(15.6, -37.5),
"kind": "res://assets/story/places/galecrest/models/lightning-tree.glb",
"radius": 0.6,
"size": 1.0,
"turn": 0.0
}, {
"at": Vector2(10.5, -22.5),
"kind": "res://assets/story/places/galecrest/models/walnut.glb",
"radius": 0.45,
"size": 1.0,
"turn": 0.0
}, {
"at": Vector2(17, -19.5),
"kind": "res://assets/story/places/galecrest/models/walnut.glb",
"radius": 0.45,
"size": 1.0,
"turn": 140.0
}, {
"at": Vector2(-11.5, -37.5),
"kind": "res://assets/story/places/galecrest/models/walnut.glb",
"radius": 0.45,
"size": 1.0,
"turn": 250.0
}]
}
