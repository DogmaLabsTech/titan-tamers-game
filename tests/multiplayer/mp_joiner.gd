extends GameTest
## One joining copy of the game for test_instances.gd (not a test of its own: check.sh only runs
## test_*.gd). It opens Multiplayer, types the host's number on the number pad, joins, waits until
## the lobby shows every player, says hi, waits for everyone's hi, then leaves when the host's test
## says so. It reports each stage as a JSON file in --out.
## Args: -- --code <digits> --port <n> --name <name> --players <n> --out <folder>

const STAGE_SECONDS: float = 15.0
## A joiner never outlives this, even when the host's test was stopped (it would hold a port).
const LIFETIME_SECONDS: float = 60.0

var out_dir: String


func arg(key: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(key)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else ""


func run() -> void:
	create_timer(LIFETIME_SECONDS, true).timeout.connect(func() -> void:
		push_error("joiner ran over %d s, quitting" % int(LIFETIME_SECONDS))
		quit(1))
	out_dir = arg("--out")
	var my_name: String = arg("--name")
	var players: int = int(arg("--players"))
	MpTestKit.use_made_up_team(self)
	var router: GameRouter = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	await router.go("multiplayer")
	await settle()
	var s: MultiplayerScreen = current_scene as MultiplayerScreen
	s.session.port = int(arg("--port"))
	s.name_field.text = my_name
	for digit: String in arg("--code"):
		await tap(s.keypad.find_child("Key" + digit, false, false) as Control)
	await tap(s.join_button)
	var everyone: Callable = func() -> bool: return s.lobby_view.visible and s.player_list.get_child_count() == players
	check(await MpTestKit.until(self, everyone, STAGE_SECONDS), "%s sees %d players" % [my_name, players])
	report(my_name + ".joined", names_on(s))
	await tap(s.say_hi_button)
	var all_said: Callable = func() -> bool: return s.said_log.text.split("\n", false).size() == players
	check(await MpTestKit.until(self, all_said, STAGE_SECONDS), "%s hears everyone say hi" % my_name)
	report(my_name + ".heard", Array(s.said_log.text.split("\n", false)))
	var told_to_leave: Callable = func() -> bool: return FileAccess.file_exists(out_dir.path_join("leave"))
	check(await MpTestKit.until(self, told_to_leave, STAGE_SECONDS), "%s is told to leave" % my_name)
	await tap(s.leave_button)
	report(my_name + ".left", [s.start_view.visible, s.session.state == LobbySession.State.IDLE])


func names_on(s: MultiplayerScreen) -> Array:
	var names: Array = []
	for row: Node in s.player_list.get_children():
		names.append((row.find_child("PlayerName", true, false) as Label).text.replace(" (you)", ""))
	return names


## Writes a temp file and renames it, so the host's test never reads a half-written report.
func report(file_name: String, data: Array) -> void:
	var temp: String = out_dir.path_join(file_name + ".part")
	var f: FileAccess = FileAccess.open(temp, FileAccess.WRITE)
	if f == null:
		check(false, "could not write %s (%s)" % [file_name, error_string(FileAccess.get_open_error())])
		return
	f.store_string(JSON.stringify(data))
	f.close()
	check(DirAccess.rename_absolute(temp, out_dir.path_join(file_name)) == OK, "report %s written" % file_name)
