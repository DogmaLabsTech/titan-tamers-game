extends DexTest
## The mood goes with the kind on its About tab. A clue never gives it away.


func run() -> void:
	var dex: TitanDex = await open_dex(["bubbo", "coalcub", "fizzfawn", "vinelet", "cristallord", "emberclaw"])
	var moods: Dictionary = {"bubbo": "Shy", "coalcub": "Sleepy", "fizzfawn": "Curious", "vinelet": "Bold", "cristallord": "Sleepy"}
	for id: String in moods:
		dex.open_titan(id)
		await wait_frames(3)
		await tap(dex.detail.tab_button("home"))
		await tap(dex.detail.tab_button("about"))
		var mood := dex.detail.find_child("Mood", true, false) as Label
		check(mood != null and mood.is_visible_in_tree() and mood.text.begins_with(moods[id]) and text_fits(mood),
				"%s shows its mood on About" % id)
		dex.detail.close()
	for id: String in ["emberclaw", "mossling"]:
		dex.open_titan(id)
		await wait_frames(3)
		check(dex.detail.find_child("Mood", true, false) == null, "%s gives away no hidden home or mood" % id)
		dex.detail.close()
