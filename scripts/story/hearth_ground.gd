class_name HearthGround
extends RefCounted
## Hearthfield's own ground: which look each town path has and where the
## painted marks lie, given to the town grass's shader (grass_ground.gdshader with
## hearth_ground.gdshaderinc). Every number is here, easy to change. The paths, their edges and what
## GroundKind calls cobble stay TownLayout's and PathEdge's (the other places keep the cobble look).

## The looks (hearth_ground.gdshaderinc's path_look): the cobbles, herringbone brick, gravel with rail
## ties, running-bond brick, limestone slabs, stepping stones in moss, concrete with a blue line.
const COBBLE: int = 0
const HERRINGBONE: int = 1
const GRAVEL: int = 2
const BRICK: int = 3
const SLABS: int = 4
const STEPPING: int = 5
const CONCRETE: int = 6
## The three long paths' looks, by index in TownLayout.PATHS: the rail trail, Main Street, Tree Street.
const PATH_LOOKS: Array[int] = [GRAVEL, HERRINGBONE, BRICK]
## Each building's door path look, by its name (BuildingList): the inn's brick walk to the porch steps,
## the shop's limestone slabs, the clinic's concrete with a blue line, the gym's stepping stones.
const DOOR_LOOKS: Dictionary[String, int] = {"home": BRICK, "shop": SLABS, "medical": CONCRETE, "gym": STEPPING}

## The crosswalk over Main Street where the trail meets it: four stripes, their north edges at these z
## (each STRIPE_WIDTH deep, southwards), centred on the street (z -2.5 to 0.5).
const STRIPE_Z: Array[float] = [-2.4, -1.6, -0.8, 0.0]
const STRIPE_WIDTH: float = 0.4
## The two iron drain grates by Main Street's kerbs: middle (x, z) and half size.
const DRAINS: Array[Vector4] = [Vector4(-6.0, 0.35, 0.32, 0.14), Vector4(6.0, -2.35, 0.32, 0.14)]
## Puddles where a few bricks sank: middle (x, z), half size.
const PUDDLES: Array[Vector4] = [Vector4(-9.2, -1.7, 0.7, 0.38), Vector4(8.6, -0.3, 0.5, 0.3),
	Vector4(0.5, 8.2, 0.55, 0.32), Vector4(6.2, 11.6, 0.5, 0.28)]
## The worn earth where people cut the south-east corner of the crossroads.
const WORN_PATCH: Vector4 = Vector4(2.75, 0.95, 0.75, 0.42)
## The lawn's mowing stripes: band width, strength, and how far (m) each fades into the next.
const MOW_BAND: float = 1.5
const MOW_STRENGTH: float = 0.04
const MOW_SOFT: float = 0.5
## Hearthfield's grass (the town's lawns and Whisper Meadow's): a deeper, warmer green than the other
## places' lime, so it does not look like Galecrest by day. The tufts' blades take it too (dress()).
const GRASS_DARK: Color = Color(0.17, 0.33, 0.08)
const GRASS_LIGHT: Color = Color(0.43, 0.57, 0.16)
const GRASS_DRY: Color = Color(0.62, 0.54, 0.24)
const BLADE_ROOT: Color = Color(0.15, 0.31, 0.06)
const BLADE_TIP: Color = Color(0.54, 0.66, 0.2)
## How far round a blossom tree its petals lie.
const PETAL_REACH: float = 2.2
## The trail's old rail ties: every TIE_STEP m, TIE_WIDTH wide.
const TIE_STEP: float = 4.0
const TIE_WIDTH: float = 0.32


## How many blossom trees the ground shader drops petals under (hearth_ground.gdshaderinc petal_trees[6]).
const PETAL_SLOTS: int = 6

## Every path's look, in TownLayout.all_paths()'s order (the long paths, then the door paths).
static func looks() -> Array[int]:
	var out: Array[int] = PATH_LOOKS.duplicate()
	for house: Array in TownLayout.HOUSES:
		out.append(int(DOOR_LOOKS.get(str(house[3]), COBBLE)))
	return out


## The blossom trees (TownLayout's dogwoods and redbuds, and the redbuds in Main Street's planters) as
## (x, z, reach, 0 white or 1 pink).
static func petal_trees() -> Array[Vector4]:
	var out: Array[Vector4] = []
	for i: int in TownLayout.TREES.size():
		var kind: String = TownLayout.TREE_KINDS[i]
		if kind == "dogwood" or kind == "redbud":
			var at: Vector3 = TownLayout.TREES[i]
			out.append(Vector4(at.x, at.z, PETAL_REACH, 1.0 if kind == "redbud" else 0.0))
	for spot: Array in TownLayout.PROPS:
		if spot[0] == "brick-planter":
			var at: Vector3 = spot[1]
			out.append(Vector4(at.x, at.z, PETAL_REACH * 0.8, 1.0))
	return out


## Switches the Hearthfield ground on in the town grass's `material` (after PathEdge.apply).
static func apply(material: ShaderMaterial) -> void:
	material.set_shader_parameter("hearth_ground", true)
	material.set_shader_parameter("path_look", looks())
	material.set_shader_parameter("kerb", TownLayout.KERB_WIDTH)
	var trail: Array = TownLayout.PATHS[0]
	var half: float = (trail[1] as Vector2).x / 2.0
	material.set_shader_parameter("crosswalk_x", Vector2((trail[0] as Vector3).x - half, (trail[0] as Vector3).x + half))
	material.set_shader_parameter("stripe_z", STRIPE_Z)
	material.set_shader_parameter("stripe_width", STRIPE_WIDTH)
	material.set_shader_parameter("drains", DRAINS)
	material.set_shader_parameter("puddles", PUDDLES)
	material.set_shader_parameter("worn_patch", WORN_PATCH)
	material.set_shader_parameter("mow_band", MOW_BAND)
	material.set_shader_parameter("mow_strength", MOW_STRENGTH)
	material.set_shader_parameter("mow_soft", MOW_SOFT)
	grass(material)
	var petals: Array[Vector4] = petal_trees()
	if petals.size() > PETAL_SLOTS:
		push_error("HearthGround: %d blossom trees, but the ground shader holds petals under only %d (hearth_ground.gdshaderinc petal_trees)" % [petals.size(), PETAL_SLOTS])
	material.set_shader_parameter("petal_trees", petals)
	material.set_shader_parameter("petal_count", mini(petals.size(), PETAL_SLOTS))
	material.set_shader_parameter("tie_step", TIE_STEP)
	material.set_shader_parameter("tie_width", TIE_WIDTH)
	var holes: Array[Vector4] = HearthScenery.ground_holes()
	material.set_shader_parameter("creek_hole", holes[0])
	material.set_shader_parameter("pool_hole", Vector3(holes[1].x, holes[1].y, holes[1].z))


static var _tuft: ArrayMesh


## Hearthfield's grass colours in a grass material (the town's or the wild area's).
static func grass(material: ShaderMaterial) -> void:
	material.set_shader_parameter("grass_dark", GRASS_DARK)
	material.set_shader_parameter("grass_light", GRASS_LIGHT)
	material.set_shader_parameter("grass_dry", GRASS_DRY)


## GroundCover's grass tuft with Hearthfield's blades (BLADE_ROOT to BLADE_TIP up the blade).
static func tuft_mesh() -> ArrayMesh:
	if _tuft == null:
		var arrays: Array = GroundCover.tuft_mesh().surface_get_arrays(0)
		var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		var root: Color = BLADE_ROOT.srgb_to_linear()
		var tip: Color = BLADE_TIP.srgb_to_linear()
		for i: int in colours.size():
			# The alpha is how far up the blade the point is (the wind's and the push's share): keep it.
			var up: float = colours[i].a
			colours[i] = Color(root.lerp(tip, up), up)
		arrays[Mesh.ARRAY_COLOR] = colours
		_tuft = ArrayMesh.new()
		_tuft.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return _tuft


## Gives the town's and the wild area's ground and grass tufts under `world` Hearthfield's colours (both, so
## no seam shows at the gate). Call once they have built themselves.
static func dress(world: Node) -> void:
	for node: Node in world.get_children():
		if node is WildGround:
			for piece: Node in node.get_children():
				if piece is MeshInstance3D and String(piece.name).begins_with("Grass"):
					grass((piece as MeshInstance3D).material_override as ShaderMaterial)
		elif node is GroundCover or node is WildCover:
			for patch: Node in node.get_children():
				if patch is MultiMeshInstance3D and String(patch.name).begins_with("Tufts"):
					(patch as MultiMeshInstance3D).multimesh.mesh = tuft_mesh()
