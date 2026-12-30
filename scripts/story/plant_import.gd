@tool
extends "res://scripts/story/piece_import.gd"
## Runs when Godot imports a model with plants of the towns' tree picture (scripts/story/blender/build_trees.py; set in each
## file's .import as import_script/path): its "Plants" surfaces are drawn by the leaf shader (two tones, swaying;
## DayCycle.SHADE_SHADERS sets its shade through the day), its other surfaces as piece_import.gd does.

const SHADOW: GDScript = preload("res://scripts/story/leaf_shadow.gd")
const PLANTS_NAME: String = "Plants"
const LEAF_SHADER: String = "res://assets/titans/look/look_leaves_tinted.gdshader"
const PICTURE: String = "res://assets/story/plants/trees.png"
## What a leaf's colour is times deep in a crown, and on its sunny tops.
const INNER: Color = Color(0.8, 0.8, 0.86)
const OUTER: Color = Color(1.12, 1.1, 1.0)
## The shade tone's strength (the style's one green has 0.7): red, white and deep green leaves need more to stay coloured
## in the shade.
const SHADE: float = 1.0
## The shade tone's colour: the style's own is a cool green, which would turn yellow leaves olive and pink blossom grey.
const SHADE_COLOUR: Color = Color(0.6, 0.56, 0.6)
## Background hills built one flat facet at a time: smooth their terrain
## normals and blend face colours softly across slopes at import (keeping steep bluffs and towers crisp).
const SMOOTH_HILLS: Array[String] = ["hill-round", "hill-long", "hill-ridge", "ridge", "ridge-west"]


func _post_import(scene: Node) -> Object:
	var look := ShaderMaterial.new()
	look.resource_name = PLANTS_NAME
	look.shader = load(LEAF_SHADER) as Shader
	look.set_shader_parameter(&"leaves", load(PICTURE) as Texture2D)
	look.set_shader_parameter(&"inner_tint", INNER)
	look.set_shader_parameter(&"outer_tint", OUTER)
	look.set_shader_parameter(&"shade_level", SHADE)
	look.set_shader_parameter(&"shade_colour", SHADE_COLOUR)
	if look.get_shader_parameter(&"leaves") == null:
		push_error("plant_import: %s is missing (build_tree_picture.py paints it), so %s will draw white" % [PICTURE, get_source_file()])
	var smooth_hill: bool = get_source_file().get_file().get_basename() in SMOOTH_HILLS
	var pieces: bool = false
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var shown := found as MeshInstance3D
		var mesh: Mesh = SHADOW.thinned(shown.mesh, PLANTS_NAME)
		if smooth_hill and not shown.name.begins_with("Rotor"):
			mesh = _smooth_hill(mesh)
		shown.mesh = mesh
		for i: int in mesh.get_surface_count():
			var material: Material = mesh.surface_get_material(i)
			if material != null and _named(material, PLANTS_NAME):
				mesh.surface_set_material(i, look)
			else:
				pieces = true
	return super(scene) if pieces else scene


## Smooths terrain slope normals and blends adjacent triangle colours across shared positions on
## background hills, leaving steep cliff bluffs and bright white structures (wind turbines) crisp.
static func _smooth_hill(mesh: Mesh) -> Mesh:
	var made := ImporterMesh.new()
	var changed: bool = false
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var material: Material = mesh.surface_get_material(s)
		if material != null and _named(material, PALETTE_NAME) and arrays[Mesh.ARRAY_COLOR] != null:
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = (arrays[Mesh.ARRAY_NORMAL] as PackedVector3Array).duplicate()
			var colours: PackedColorArray = (arrays[Mesh.ARRAY_COLOR] as PackedColorArray).duplicate()
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
			var n_sum: Dictionary[Vector3i, Vector3] = {}
			var c_sum: Dictionary[Vector3i, Color] = {}
			var w_sum: Dictionary[Vector3i, float] = {}
			var face_ok: Array[bool] = []
			var face_n: Array[Vector3] = []
			var tri_count: int = index.size() / 3
			face_ok.resize(tri_count)
			face_n.resize(tri_count)
			for f: int in tri_count:
				var i0: int = index[f * 3]
				var i1: int = index[f * 3 + 1]
				var i2: int = index[f * 3 + 2]
				var cross: Vector3 = (points[i1] - points[i0]).cross(points[i2] - points[i0])
				var area: float = cross.length()
				if area < 1e-6:
					face_ok[f] = false
					continue
				var fn: Vector3 = cross / area
				# Godot's glTF winding may give upward terrain faces +y or -y depending on source; check vertex normal sign.
				if fn.dot(normals[i0]) < 0.0:
					fn = -fn
				var c0: Color = colours[i0]
				var is_white: bool = c0.v > 0.82 and c0.s < 0.1
				var ok: bool = fn.y > 0.18 and not is_white
				face_ok[f] = ok
				face_n[f] = fn
				if not ok:
					continue
				for k: int in 3:
					var vi: int = index[f * 3 + k]
					var key := Vector3i((points[vi] * 50.0).round())
					n_sum[key] = n_sum.get(key, Vector3.ZERO) + fn * area
					var prev_c: Color = c_sum.get(key, Color(0.0, 0.0, 0.0, 0.0))
					var vc: Color = colours[vi]
					c_sum[key] = Color(prev_c.r + vc.r * area, prev_c.g + vc.g * area, prev_c.b + vc.b * area, prev_c.a + vc.a * area)
					w_sum[key] = w_sum.get(key, 0.0) + area
			for f: int in tri_count:
				if not face_ok[f]:
					continue
				var fn: Vector3 = face_n[f]
				for k: int in 3:
					var vi: int = index[f * 3 + k]
					var key := Vector3i((points[vi] * 50.0).round())
					var w: float = w_sum.get(key, 0.0)
					if w <= 0.0:
						continue
					var sn: Vector3 = n_sum[key].normalized()
					if sn.dot(fn) > 0.25:
						normals[vi] = sn
						var sc: Color = c_sum[key]
						var avg := Color(sc.r / w, sc.g / w, sc.b / w, sc.a / w)
						colours[vi] = colours[vi].lerp(avg, 0.85)
			arrays[Mesh.ARRAY_NORMAL] = normals
			arrays[Mesh.ARRAY_COLOR] = colours
			changed = true
		made.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, material, mesh.surface_get_name(s) if mesh is ArrayMesh else "")
	if not changed:
		return mesh
	made.generate_lods(60.0, 60.0, [])
	var out: ArrayMesh = made.get_mesh()
	out.resource_name = mesh.resource_name
	return out
