extends GameTest
## The titan builders' shape knobs and part maps (scripts/titans/blender/titan_kit.py, "Shape knobs
## and the part map"; assets/titans/README.md), checked by tests/titans/titan_shapes.py:
## phase 1: every committed part map covers its GLB, every knob has a plain label and a part that is
## in the map, and each knobs file is what its build script's KNOBS list writes;
## phases 2 to 5: a default build of one titan each (Bubbo, Blazehound, Drageen, Diamondknite) makes
## the committed geometry (triangles, bounds within 1 mm, bones, clips) and the committed part map.
## One titan per phase keeps each run inside check.sh's 120 s. Without Blender only the coverage runs.
## The knob extremes and edge cases take about 25 minutes, so they run by hand:
##   python3 tests/titans/titan_shapes.py extremes edges

const TITANS: Array[String] = ["bubbo", "blazehound", "drageen", "diamondknite"]


func run() -> void:
	var at: int = phase()
	var args: PackedStringArray = ["coverage", "knobs"] if at == 1 else ["defaults", "--titan", TITANS[at - 2]]
	var script: String = ProjectSettings.globalize_path("res://tests/titans/titan_shapes.py")
	var output: Array = []
	var code: int = OS.execute("python3", PackedStringArray([script]) + args, output, true)
	print("".join(output))
	check(code == 0, "tests/titans/titan_shapes.py %s passes (exit %d; its FAIL lines are above)" % [" ".join(args), code])
	if at <= TITANS.size():
		next_phase()
