extends GameTest
## Ashley's ranger hat holds their hair in: no hair comes through the crown. A ray from the middle of the head to each point of hair over the brim must end
## inside the hat: the hat's outermost surface on that ray lies beyond the hair (the band's and crown's inner
## faces do not count).

const HAT: String = "res://assets/story/places/cinder-hollow/hats/ranger-hat.glb"
## The top of the hat's brim over its origin (build_hats.py: BAND_Y and half the brim's thickness).
const BRIM_TOP: float = 0.067
## Where the hat is worn (cinder-hollow/place.gd, TAMER_HEAD).
const HEAD := Vector3(0.0, 1.45, -0.012)


func run() -> void:
	var figure: StoryFigure = StoryFigure.make("ashley", "tamer", Color(0.92, 0.86, 0.64))
	root.add_child(figure)
	figure.dress(1.0, HAT, HEAD)
	await process_frame
	var hat: Node3D = figure.get_node_or_null("Hat") as Node3D
	check(hat != null, "Ashley wears the ranger hat")
	if hat == null:
		return
	var crown: PackedVector3Array = _over_brim(hat)
	check(crown.size() > 0, "the hat has a crown over its brim")
	var head_height: float = PeopleLooks.HEADS[PeopleLooks.model_of("ashley", "tamer")].x
	var middle := Vector3(0.0, head_height, 0.0)
	var hair: int = PeoplePaint.PARTS.find("hair")
	var looked: int = 0
	var through: int = 0
	var worst: float = 0.0
	for mesh_node: MeshInstance3D in PeoplePaint.meshes_of(figure):
		var parts: PackedByteArray = PeoplePaint.parts_of(mesh_node.get_meta(PeoplePaint.OWN_MESH))
		var points: PackedVector3Array = mesh_node.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var to_figure: Transform3D = figure.global_transform.affine_inverse() * mesh_node.global_transform
		for i: int in points.size():
			var at: Vector3 = to_figure * points[i]
			if parts[i] != hair or (hat.transform.affine_inverse() * at).y <= BRIM_TOP:
				continue
			looked += 1
			var reach: Vector3 = at - middle
			var out_to: float = 0.0
			for t: int in range(0, crown.size(), 3):
				var hit: Variant = Geometry3D.ray_intersects_triangle(middle, reach.normalized(), crown[t], crown[t + 1], crown[t + 2])
				if hit != null:
					out_to = maxf(out_to, (hit as Vector3).distance_to(middle))
			if reach.length() > out_to + 0.001:
				through += 1
				worst = maxf(worst, reach.length() - out_to)
	check(looked > 0, "there is hair under the crown to look at")
	check(through == 0, "%d of %d points of hair come through the hat, up to %.1f mm" % [through, looked, worst * 1000.0])


## The hat's triangles that stand over its brim, in the figure's space.
func _over_brim(hat: Node3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	for found: Node in hat.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := found as MeshInstance3D
		var to_hat: Transform3D = hat.global_transform.affine_inverse() * mesh_node.global_transform
		var faces: PackedVector3Array = mesh_node.mesh.get_faces()
		for t: int in range(0, faces.size(), 3):
			var high: float = maxf((to_hat * faces[t]).y, maxf((to_hat * faces[t + 1]).y, (to_hat * faces[t + 2]).y))
			if high > BRIM_TOP:
				for k: int in 3:
					out.append(hat.transform * (to_hat * faces[t + k]))
	return out
