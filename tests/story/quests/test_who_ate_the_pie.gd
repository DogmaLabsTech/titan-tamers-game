extends QuestPlay
## The secret quest "Who Ate the Pie?" played whole with a controller. Phase 1: Grandpa Crumb, the pie, two of the stories.
## Phase 2: opened again, all three, a wrong guess each, them all heard again, and the right one.


func run() -> void:
	quest = "who-ate-the-pie"
	match phase():
		1:
			await the_pie()
			next_phase()
		2:
			await who()
			clear()
	finish()


func three() -> QuestPick:
	return thing("pie-three") as QuestPick


func at_child(i: int) -> void:
	await stand(three()._nodes[i].global_position + Vector3(0.0, 0.0, -1.1))


func the_pie() -> void:
	await begin(tamer_in("cinder-hollow", [0.0, 12.5], 5))
	var said: String = await pad_talk("crumb")
	check(said.contains("not me") and has("started"), "Crumb is sad (%s)" % said)
	await stand(thing("pie-table").global_position + Vector3(0.0, 0.0, -1.4))
	check((await pad_prompt("the pie")).contains("Crumbs"), "a bite is gone")
	await calm()
	await at_child(0)
	check(quests().prompt.text == QuestPick.LISTEN and (await pad_prompt("Nell")).contains("apple"), "Nell's story")
	await calm()


func who() -> void:
	await begin()
	var coins: int = party().coins
	for i: int in 3:
		await at_child(i)
		check((await pad_prompt("child %d" % i)).contains(["apple", "socks", "asleep"][i]), "story %d" % i)
		await calm()
	check(has("heard") and title().contains("cannot be true"), "now think (%s)" % title())
	for i: int in 2:
		await at_child(i)
		check(quests().prompt.text == QuestPick.ANSWER, "the button is the answer")
		check((await pad_prompt("guess %d" % i)).contains("can be true"), "a wrong guess says why")
		await calm()
	check(not has("found"), "and nothing is lost")
	await stand(three().global_position)
	check(quests().prompt.text == "Hear them again", "they can be heard again (%s)" % quests().prompt.text)
	await pad_prompt("again", false)
	for i: int in 3:
		await at_child(i)
		check(quests().prompt.text == QuestPick.LISTEN, "child %d tells again" % i)
		await pad_prompt("child %d again" % i)
		await calm()
	await at_child(2)
	var said: String = await pad_prompt("Bo")
	await calm()
	check(said.contains("Coalcub") and said.contains("two pies"), "it was the Coalcub (%s)" % said)
	await over_and_done(coins, 120, {"wake-up-berry": 1})
	check(thing("pie-table") == null and thing("pie-cub") != null, "the Coalcub waits for its pie")
	check((await pad_talk("crumb")).contains("Two pies"), "and Crumb bakes two")
