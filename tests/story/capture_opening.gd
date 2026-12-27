extends SceneTree
## Films a new player's opening (Opening: the dream and the waking) as frames, on a made-up save of its own, never the
## player's. The lines move on by themselves once they could be read. Not a test (the check does not run it); on a
## hidden screen, never the real desktop:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 1920x1080 --fixed-fps 30 \
##     --script tests/story/capture_opening.gd -- --out <folder> [--from 0 --to 90] [--every 2] [--name Sam] [--read 1.6] [--waking]
## Saves <folder>/f<number>.png for every `--every`th frame between `--from` and `--to` (seconds), and prints when each
## part, beat and line starts (`--waking` leaves out the dream). Only those frames are drawn, so several runs can share a long film.
## Frames to a film: ffmpeg -framerate 15 -pattern_type glob -i '<folder>/f*.png' -c:v libx264 -pix_fmt yuv420p out.mp4

const FPS: float = 30.0


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("capture_opening: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	RenderingServer.render_loop_enabled = false
	var from: float = float(_arg("--from", "0"))
	var to: float = float(_arg("--to", "90"))
	var every: int = maxi(1, int(_arg("--every", "2")))
	var read: float = float(_arg("--read", "1.6"))
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var file: String = "user://tests/%s/capture-opening-%d.json" % [checkout, OS.get_process_id()]
	GameSave.of(root).use_file(file)
	GameSave.of(root).set_field(HeroName.FIELD, _arg("--name", "Sam"))
	StoryLife.in_scripts = true
	Opening.in_scripts = true
	Opening.with_film = false
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	while router.is_busy():
		await process_frame
	var story: StoryLife = current_scene.get_node("StoryLife") as StoryLife
	var frame: int = 0
	var still: float = 0.0
	var told: String = ""
	while float(frame) / FPS <= to:
		var now: float = float(frame) / FPS
		var opening: Opening = story.opening
		var box: TalkBox = opening.box if opening != null else story.box
		var said: String = "%s %d %s" % [opening.part if opening != null else "game", opening.beat if opening != null else -1,
			box.text_label.text if box.is_open() else "-"]
		if frame == 2 and "--waking" in OS.get_cmdline_user_args() and opening != null:
			opening.skip()
		if said != told:
			told = said
			still = 0.0
			print("%.2f  %s" % [now, said])
		if box.is_open() and not box.typing():
			still += 1.0 / FPS
			if still >= read + 0.02 * box.text_label.text.length():
				box.advance()
		var drawn: bool = now >= from and frame % every == 0
		RenderingServer.render_loop_enabled = drawn
		await process_frame
		if drawn:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/f%05d.png" % [out, frame])
		frame += 1
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(file + suffix))
	StoryLife.in_scripts = false
	Opening.in_scripts = false
	quit(0)
