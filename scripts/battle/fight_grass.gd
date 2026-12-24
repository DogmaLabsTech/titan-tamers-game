class_name FightGrass
extends RefCounted
## The lawn of a fight's field: short soft tufts in thick patches, trodden low inside the ring and longer towards its
## edge, in place of the walk's tall thin blades (LookGrass), which read as spikes from the fight's low, still camera.
## Near the fight each is a full clump of thin bent blades, further off a handful of broad single triangles; the grass
## painted on the ground between them is fight_lawn.gdshader's. Laid in
## squares of SQUARE m, one MultiMesh each, so a shot draws only the squares it looks at. Its material is the
## style's grass (LookGrass.SHADER): FightStage gives it the place's colours and wind.

## Tufts a square metre near the fight and further off, and where each ends (m from the middle).
const NEAR_THICK: float = 6.8
const NEAR_RADIUS: float = 6.5
const FAR_THICK: float = 2.5
const FAR_RADIUS: float = 18.5
const NEAR_BLADES: int = 6
const FAR_BLADES: int = 4
const BLADE_LOW: float = 0.12
const BLADE_HIGH: float = 0.24
const BLADE_WIDE: float = 0.038
const FAR_WIDE: float = 0.085
const SPREAD: float = 0.11
## Inside the ring it is trodden to this share of its height; TRODDEN is that oval's half length (m).
const LOW_SHARE: float = 0.55
const TRODDEN: float = 3.3
## Right under the camera (EYE, m) it is shorter still: a blade at the glass reads as a spike.
const EYE: Vector2 = Vector2(0.0, 8.2)
const EYE_LOW: Vector2 = Vector2(1.5, 4.5)
## Two taller stands frame the picture's lower corners: where (m), how far round, and how much bigger.
const STANDS: Array[Vector2] = [Vector2(-3.1, 3.7), Vector2(3.4, 3.4)]
const STAND_RADIUS: float = 0.75
const STAND_SIZE: float = 1.9
const SQUARE: float = 8.0
## No tuft this near a spot in `clear`, nor this near the bare earth (m).
const CLEAR: float = 0.45
const EARTH_GAP: float = 0.06
const ROOT_SINK: float = 0.02


## A Node3D named "Grass" with the lawn round `clear` (the titans' spots, FightStage.clear_spots): the same seed, the
## same lawn. `share` of its tufts (a town's lawn is mostly behind its houses).
static func plant(seed_value: int, clear: Array[Vector2], share: float = 1.0) -> Node3D:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var meshes: Array[ArrayMesh] = [tuft(rng, NEAR_BLADES, 1.0), tuft(rng, FAR_BLADES, 2.1)]
	var material := ShaderMaterial.new()
	material.shader = load(LookGrass.SHADER) as Shader
	var grass := Node3D.new()
	grass.name = "Grass"
	for far: int in 2:
		var squares: Dictionary[Vector2i, Array] = {}
		var lawn: Array[Transform3D] = LandCache.get_or_make(["lawn", seed_value, clear, far, share], lay_out.bind(seed_value + far, clear, far == 1, share))
		for spot: Transform3D in lawn:
			squares.get_or_add(Vector2i(roundi(spot.origin.x / SQUARE), roundi(spot.origin.z / SQUARE)), []).append(spot)
		for square: Vector2i in squares:
			var spots: Array = squares[square]
			var many := MultiMesh.new()
			many.transform_format = MultiMesh.TRANSFORM_3D
			many.use_custom_data = true
			many.mesh = meshes[far]
			many.instance_count = spots.size()
			for i: int in spots.size():
				var at := Vector2((spots[i] as Transform3D).origin.x, (spots[i] as Transform3D).origin.z)
				many.set_instance_transform(i, spots[i])
				many.set_instance_custom_data(i, Color(clampf(rng.randf() * 1.7 - 0.9, 0.0, 1.0), rng.randf(), 0.0, LookLand.field_tint(at)))
			var node := MultiMeshInstance3D.new()
			node.name = "Lawn%s_%d_%d" % ["Far" if far == 1 else "", square.x, square.y]
			node.multimesh = many
			node.material_override = material
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.extra_cull_margin = 0.3
			grass.add_child(node)
	return grass


## Where plant() puts its tufts (tests read it here: the headless renderer keeps no MultiMesh's transforms).
static func spots_of(seed_value: int, clear: Array[Vector2], share: float = 1.0) -> Array[Transform3D]:
	var spots: Array[Transform3D] = lay_out(seed_value, clear, false, share)
	spots.append_array(lay_out(seed_value + 1, clear, true, share))
	return spots


static func lay_out(seed_value: int, clear: Array[Vector2], far: bool, share: float) -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var inner: float = NEAR_RADIUS if far else 0.0
	var outer: float = FAR_RADIUS if far else NEAR_RADIUS
	var spots: Array[Transform3D] = []
	for i: int in int(PI * (outer * outer - inner * inner) * (FAR_THICK if far else NEAR_THICK) * share):
		var r: float = sqrt(lerpf(inner * inner, outer * outer, rng.randf()))
		var a: float = rng.randf() * TAU
		var at := Vector2(cos(a), sin(a)) * r
		var keep: float = rng.randf()
		var size: float = rng.randf_range(0.75, 1.25)
		var turn: float = rng.randf() * TAU
		# Thick patches with thin ones between, as a field grows.
		var patch: float = smoothstep(0.3, 0.62, LookLand.noise(at * 0.55 + Vector2(1.7, 4.2)))
		var reach: float = LookLand.bare_reach(at)
		if reach < EARTH_GAP or keep > (0.34 + 0.66 * patch) * smoothstep(EARTH_GAP - 0.2, 0.7, reach) or _too_close(at, clear):
			continue
		size *= lerpf(LOW_SHARE, 1.0, smoothstep(TRODDEN * 0.75, TRODDEN * 1.35, Vector2(at.x, at.y * 1.35).length()))
		size *= lerpf(0.8, 1.1, patch) * lerpf(0.6, 1.0, smoothstep(0.0, 0.8, reach))
		size *= lerpf(0.55, 1.0, smoothstep(EYE_LOW.x, EYE_LOW.y, at.distance_to(EYE)))
		for stand: Vector2 in STANDS:
			size *= lerpf(STAND_SIZE, 1.0, smoothstep(STAND_RADIUS * 0.4, STAND_RADIUS, at.distance_to(stand)))
		if far:
			size *= 1.0 - smoothstep(FAR_RADIUS * 0.7, FAR_RADIUS, r) * 0.7
		spots.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size), Vector3(at.x, LookGround.surface_height(at) - ROOT_SINK, at.y)))
	return spots


static func _too_close(at: Vector2, clear: Array[Vector2]) -> bool:
	for spot: Vector2 in clear:
		if at.distance_squared_to(spot) < CLEAR * CLEAR:
			return true
	return false


## One tuft of `blades` blades leaning out from its middle, `size` times as wide as the near one: near ones thin and bent
## over at the tip (three triangles), far ones broad and straight (one). UV.y is the share of the way up a blade (the
## shader colours and bends by it).
static func tuft(rng: RandomNumberGenerator, blades: int, size: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bent: bool = size <= 1.0
	for b: int in blades:
		var turn: float = TAU * (b + rng.randf() * 0.7) / blades
		var out := Vector3(cos(turn), 0.0, sin(turn))
		# A near blade shows its flat side to the camera, more or less.
		var face: float = rng.randf_range(-0.7, 0.7) if bent else rng.randf() * PI
		var across: Vector3 = Vector3(cos(face), 0.0, sin(face)) * (BLADE_WIDE if bent else FAR_WIDE * size) * rng.randf_range(0.4, 0.6)
		var root: Vector3 = out * SPREAD * size * rng.randf_range(0.1, 0.8)
		var tall: float = rng.randf_range(BLADE_LOW, BLADE_HIGH) * (1.0 if bent else 0.75 * lerpf(1.0, size, 0.45))
		var lean: float = rng.randf_range(0.25, 0.75) if bent else rng.randf_range(0.2, 0.45)
		var tip: Vector3 = root + (out * lean + Vector3.UP) * tall
		var normal: Vector3 = (out * 0.35 + Vector3.UP).normalized()
		var corners: Array = [[root - across, 0.0], [tip, 1.0], [root + across, 0.0]]
		if bent:
			var knee: Vector3 = root + (out * lean * 0.3 + Vector3.UP * 0.62) * tall
			var a: Vector3 = knee - across * 0.8
			var c: Vector3 = knee + across * 0.8
			corners = [[root - across, 0.0], [a, 0.6], [root + across, 0.0], [a, 0.6], [c, 0.6], [root + across, 0.0], [a, 0.6], [tip, 1.0], [c, 0.6]]
		for corner: Array in corners:
			st.set_normal(normal)
			st.set_uv(Vector2(0.5, corner[1]))
			st.add_vertex(corner[0])
	return st.commit()
