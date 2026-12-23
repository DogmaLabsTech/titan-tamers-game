extends GameTest
## Two, then three copies of the game on this computer (separate headless Godot processes, only on
## 127.0.0.1): this copy hosts on its Multiplayer screen, the others (mp_joiner.gd) join with the
## number pad. Everyone sees the same players in the same order, everyone's hi reaches everyone,
## and the joiners leave cleanly: the host's lobby is back to one, and every copy exits without error.

## Short enough that both rounds finish well inside check.sh's 120 s per test.
const STAGE_SECONDS: float = 20.0
const JOINER_NAMES: PackedStringArray = ["Quibble", "Snorf"]

var router: GameRouter
var port: int


func run() -> void:
	MpTestKit.use_made_up_team(self)
	router = GameRouter.of(root)
	port = MpTestKit.free_port()
	await router.go(GameRouter.MENU)
	await settle()
	await router.go("multiplayer")
	await settle()
	for players: int in [2, 3]:
		await play_together(players)


func play_together(players: int) -> void:
	var s: MultiplayerScreen = current_scene as MultiplayerScreen
	s.session.bind_address = "127.0.0.1"
	s.session.port = port
	s.name_field.text = "Zorblax"
	await tap(s.host_button)
	check(s.session.is_listening(), "%d copies: this copy hosts" % players)
	var out_dir: String = ProjectSettings.globalize_path("res://.godot/check/mp-instances-%d-%d" % [OS.get_process_id(), players])
	DirAccess.make_dir_recursive_absolute(out_dir)
	var pids: Array[int] = []
	for i: int in players - 1:
		pids.append(start_joiner(JOINER_NAMES[i], players, out_dir))

	var full: Callable = func() -> bool: return s.player_list.get_child_count() == players
	check(await MpTestKit.until(self, full, STAGE_SECONDS), "%d copies: the host sees %d players" % [players, players])
	var host_sees: Array = names_on(s)
	var joined: Callable = func() -> bool: return all_reported(out_dir, ".joined", players - 1)
	check(await MpTestKit.until(self, joined, STAGE_SECONDS), "%d copies: every joiner sees the lobby" % players)
	for i: int in players - 1:
		var seen: Variant = read_report(out_dir, JOINER_NAMES[i] + ".joined")
		check(seen == host_sees, "%d copies: %s sees the host's list %s (got %s)" % [players, JOINER_NAMES[i], host_sees, seen])

	await tap(s.say_hi_button)
	var all_said: Callable = func() -> bool: return s.said_log.text.split("\n", false).size() == players
	check(await MpTestKit.until(self, all_said, STAGE_SECONDS), "%d copies: the host hears everyone (got %s)" % [players, s.said_log.text])
	var heard: Callable = func() -> bool: return all_reported(out_dir, ".heard", players - 1)
	check(await MpTestKit.until(self, heard, STAGE_SECONDS), "%d copies: every joiner hears everyone" % players)
	var expected: Array = []
	for i: int in players - 1:
		expected.append(JOINER_NAMES[i] + " says hi!")
	expected.append("Zorblax says hi!")
	expected.sort()
	for i: int in players - 1:
		var lines: Variant = read_report(out_dir, JOINER_NAMES[i] + ".heard")
		var sorted: Array = (lines as Array).duplicate() if lines is Array else []
		sorted.sort()
		check(sorted == expected, "%d copies: %s heard %s (got %s)" % [players, JOINER_NAMES[i], expected, lines])

	FileAccess.open(out_dir.path_join("leave"), FileAccess.WRITE).close()
	var left: Callable = func() -> bool: return all_reported(out_dir, ".left", players - 1)
	check(await MpTestKit.until(self, left, STAGE_SECONDS), "%d copies: every joiner leaves" % players)
	for i: int in players - 1:
		check(read_report(out_dir, JOINER_NAMES[i] + ".left") == [true, true], "%d copies: %s is back on the start view" % [players, JOINER_NAMES[i]])
	var alone: Callable = func() -> bool: return s.player_list.get_child_count() == 1
	check(await MpTestKit.until(self, alone, STAGE_SECONDS), "%d copies: the host's lobby is back to one" % players)
	var exited: Callable = func() -> bool: return pids.all(func(pid: int) -> bool: return not OS.is_process_running(pid))
	check(await MpTestKit.until(self, exited, STAGE_SECONDS), "%d copies: every joiner exits" % players)
	for pid: int in pids:
		if OS.is_process_running(pid):
			OS.kill(pid)
		else:
			check(OS.get_process_exit_code(pid) == 0, "%d copies: joiner %d passed its own checks (exit %d)" % [players, pid, OS.get_process_exit_code(pid)])
	await tap(s.leave_button)
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	check(MpTestKit.port_is_free(port), "%d copies: nothing listens after the host leaves" % players)
	for file_name: String in DirAccess.get_files_at(out_dir):
		DirAccess.remove_absolute(out_dir.path_join(file_name))
	DirAccess.remove_absolute(out_dir)


func start_joiner(joiner_name: String, players: int, out_dir: String) -> int:
	var args: PackedStringArray = [
		"--headless", "--path", ProjectSettings.globalize_path("res://"),
		"--script", "res://tests/multiplayer/mp_joiner.gd", "--",
		"--code", JoinCode.encode("127.0.0.1"), "--port", str(port),
		"--name", joiner_name, "--players", str(players), "--out", out_dir,
	]
	var pid: int = OS.create_process(OS.get_executable_path(), args)
	check(pid > 0, "started joiner %s" % joiner_name)
	return pid


func names_on(s: MultiplayerScreen) -> Array:
	var names: Array = []
	for row: Node in s.player_list.get_children():
		names.append((row.find_child("PlayerName", true, false) as Label).text.replace(" (you)", ""))
	return names


func all_reported(out_dir: String, suffix: String, count: int) -> bool:
	var found: int = 0
	for i: int in count:
		if FileAccess.file_exists(out_dir.path_join(JOINER_NAMES[i] + suffix)):
			found += 1
	return found == count


func read_report(out_dir: String, file_name: String) -> Variant:
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(out_dir.path_join(file_name))) != OK:
		return null
	return json.data
