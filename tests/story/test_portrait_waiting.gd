extends GameTest
## A titan's small picture in the pause menu, while its 3D model's picture is still being taken: the dark outline of
## the model, never of the flat card.
## Where no picture can be taken at all, the card's cut-out still stands in.

const TAKER: String = "res://scripts/game/portrait_taker.gd"


func run() -> void:
	var taker: GDScript = load(TAKER)
	var titans: GameTitans = GameTitans.of(root)
	taker.set("takes_in_scripts", true)
	for species: GameTitans.Titan in titans.all():
		if not TitanModel.has_model(species.id):
			continue
		for whole: bool in [false, true]:
			var face: MenuPortrait = MenuPortrait.make(species, whole)
			root.add_child(face)
			var shows: String = "" if face.texture == null else face.texture.resource_path
			check(shows != species.cutout, "%s waits without its old card picture (shows %s)" % [species.id, shows])
			check(shows == DexLook.PHOTO % species.id, "%s waits as its model's outline (shows %s)" % [species.id, shows])
			check(face.self_modulate == MenuPortrait.OUTLINE, "%s waits dark" % species.id)
			face.free()
	taker.set("takes_in_scripts", false)
	var last: MenuPortrait = MenuPortrait.make(titans.get_titan(titans.starter_id))
	root.add_child(last)
	check(last.texture != null and last.texture.resource_path == last.species.cutout,
			"where no picture can be taken, the card's cut-out stands in")
	last.free()
