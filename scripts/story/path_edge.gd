class_name PathEdge
extends RefCounted
## The town's cobbled paths are painted into the grass (assets/story/shaders/grass_ground.gdshader),
## not drawn as boxes: the stones reach past each path's edge (TownLayout.all_paths()) by between
## EDGE_BASE and EDGE_BASE + the path's reach, wandering in and out along the side, and a whole stone
## is either laid or grass, so the edge is broken stone by stone where grass creeps in. This script
## gives the shader its numbers and mirrors its edge (the wobble and the line), so the tests can read
## where stone meets grass without a screen. Keep the two the same.

## Stones always reach this far past a path's edge (TownLayout.KERB_WIDTH: what GroundKind calls cobble).
const EDGE_BASE: float = TownLayout.KERB_WIDTH
## How far further the edge wanders out, at most; a narrow path wanders less (EDGE_SHARE of its half width).
const EDGE_REACH: float = 0.4
const EDGE_SHARE: float = 0.4
## A stone reaches at most this far from its middle: each stone's middle lies within 0.05-0.95 of its
## grid cell (1 / 2.6 m, cobble_path.gdshaderinc), so any point of a cell is within 0.95 x the cell's
## diagonal (0.52 m) of that cell's middle, and its nearest middle is no further.
const STONE_RADIUS: float = 0.55
## The most paths the shader holds (its uniform array).
const SHADER_PATHS: int = 8

## The paths as [middle (x, z), half size], made once (TownLayout.all_paths() builds a new list each
## call; the layout never changes).
static var _rects: Array[Array] = []


static func rects() -> Array[Array]:
	if _rects.is_empty():
		for path: Array in TownLayout.all_paths():
			var middle: Vector3 = path[0]
			_rects.append([Vector2(middle.x, middle.z), (path[1] as Vector2) / 2.0])
	return _rects


## Gives the ground's material the paths and the edge numbers.
static func apply(material: ShaderMaterial) -> void:
	var paths: Array[Vector4] = []
	for path: Array in TownLayout.all_paths():
		var middle: Vector3 = path[0]
		var half: Vector2 = (path[1] as Vector2) / 2.0
		paths.append(Vector4(middle.x, middle.z, half.x, half.y))
	if paths.size() > SHADER_PATHS:
		push_error("PathEdge: grass_ground.gdshader holds %d paths; TownLayout has %d (grow the shader's array)" % [SHADER_PATHS, paths.size()])
	material.set_shader_parameter("paths", paths)
	material.set_shader_parameter("path_count", mini(paths.size(), SHADER_PATHS))
	material.set_shader_parameter("edge_base", EDGE_BASE)
	material.set_shader_parameter("edge_reach", EDGE_REACH)
	material.set_shader_parameter("edge_share", EDGE_SHARE)


## The shader's edge wobble at a point on the ground, 0 to 1 (three slow waves across the ground).
static func wobble(p: Vector2) -> float:
	var w: float = 0.5
	w += 0.22 * sin(p.x * 2.3 + p.y * 1.1)
	w += 0.17 * sin(-p.x * 1.7 + p.y * 3.9 + 1.3)
	w += 0.11 * sin(p.x * 5.3 - p.y * 4.1 + 2.0)
	return clampf(w, 0.0, 1.0)


## How far past the edge of the path with half size `half` stones reach at `p`.
static func reach_at(p: Vector2, half: Vector2) -> float:
	return EDGE_BASE + minf(EDGE_REACH, EDGE_SHARE * minf(half.x, half.y)) * wobble(p)


## Distance from `p` to the path rectangle (middle, half size): below 0 inside.
static func box_distance(p: Vector2, middle: Vector2, half: Vector2) -> float:
	var d: Vector2 = (p - middle).abs() - half
	return Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length() + minf(maxf(d.x, d.y), 0.0)


## True when a stone whose middle is at `p` is laid: inside a path or within its wandering edge.
static func stone_laid(p: Vector2) -> bool:
	for rect: Array in rects():
		if box_distance(p, rect[0], rect[1]) < reach_at(p, rect[1]):
			return true
	return false


## True when `p` may lie on a stone: within a stone's size of the furthest the edge ever wanders
## (whether a stone is laid depends on the wobble at its middle, up to STONE_RADIUS away, so the
## wobble at `p` alone is not enough). Nothing meant for grass, a tuft or a print, lands on a cobble.
static func near_stones(p: Vector2) -> bool:
	for rect: Array in rects():
		var half: Vector2 = rect[1]
		var furthest: float = EDGE_BASE + minf(EDGE_REACH, EDGE_SHARE * minf(half.x, half.y))
		if box_distance(p, rect[0], half) < furthest + STONE_RADIUS:
			return true
	return false
