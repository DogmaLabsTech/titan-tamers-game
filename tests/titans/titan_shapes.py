"""Checks the titan builders' shape knobs and part maps (titan_kit.py, "Shape knobs and the part map").

  python3 tests/titans/titan_shapes.py <check> [<check> ...] [--titan <id> ...] [--texture-size <px>]

Checks (each prints `ok` or `FAIL` lines, then PASS or FAILED; the exit code is 1 on any failure):
  coverage  no Blender: each committed part map covers its committed GLB (every GLB vertex has a
            part-map vertex within COVER_MM; at most MAX_UNLABELLED percent may miss), every part id
            is known, the texture triangles are labelled, and every knob has a plain label and a part
            that is in the part map.
  knobs     the committed <id>.knobs.json is what the build script's KNOBS list writes (--knobs-only).
  defaults  a build with no overrides makes the committed GLB's geometry (triangles identical,
            bounds within BOUNDS_MM, the same bone and clip names) and the committed part map.
  extremes  each knob at its min and at its max: the build keeps every bone and clip, stays under MAX_TRIS triangles and MAX_BYTES, and
            its part map still holds the knob's part, and that part moves or grows at least
            MIN_EFFECT_MM between min and max (a knob wired to nothing fails). Slow: about 25 s a build (full textures).
  edges     an unknown knob name, a value outside min..max, a value that is not a number and a file
            that is not JSON are refused (exit 2, `KNOB ERROR`); an empty overrides file builds the
            default shape; two builds with the same input are compared byte for byte.
  all       every check above.
Blender is `blender` on PATH (or $BLENDER). Without it only `coverage` runs and the script exits 3
(SKIPPED), unless TT_ALLOW_NO_BLENDER=1 (then 0).
Builds go to a temporary folder (--keep <folder> to look at them); nothing is written into assets/.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_stats  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(REPO, "assets", "titans")
SCRIPTS = os.path.join(REPO, "scripts", "titans", "blender")
TITANS = ["bubbo", "blazehound", "drageen", "diamondknite"]
BLENDER = os.environ.get("BLENDER", "blender")
MAX_TRIS = 25000  # the iPad budget (docs/how-it-works.md, tests/titans/test_titan_model.gd)
MAX_BYTES = 6 * 1024 * 1024
BOUNDS_MM = 1.0  # how far a default build's bounds may sit from the committed GLB's
COVER_MM = 2.0  # a GLB vertex counts as labelled when a part-map vertex is this near
MAX_UNLABELLED = 0.5  # percent of GLB vertices that may have no part-map vertex near them
MIN_EFFECT_MM = 5.0  # a knob's part must move or grow at least this much between its min and its max
BUILD_TIMEOUT = 300


class Checks:
    def __init__(self):
        self.failed = 0

    def check(self, ok: bool, what: str) -> bool:
        print(("ok   " if ok else "FAIL ") + what, flush=True)
        if not ok:
            self.failed += 1
        return ok


# ---- running Blender ---------------------------------------------------------------------------
def run_blender(cmd: list, **kw) -> subprocess.CompletedProcess:
    """subprocess.run with BUILD_TIMEOUT; a run that takes longer comes back as exit 124 with a
    plain message (so the check fails with a line, not a traceback)."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=BUILD_TIMEOUT, **kw)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"timed out after {BUILD_TIMEOUT} s: {' '.join(cmd[:6])}")


def build(titan: str, out_dir: str, overrides=None, texture: int = 2048, extra: tuple = ()) -> dict:
    """Runs build_<titan>.py into out_dir. overrides: a dict (written to a file), a path, or None.
    Returns {"code", "log", "glb", "parts", "blend", "info" (the @@JSON@@ numbers or None)}."""
    os.makedirs(out_dir, exist_ok=True)
    cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1",
           "-P", os.path.join(SCRIPTS, f"build_{titan}.py"), "--",
           "--out", os.path.join(out_dir, f"{titan}.glb"), "--blend-dir", out_dir,
           "--parts-out", os.path.join(out_dir, f"{titan}.parts.json"), "--texture-size", str(texture), *extra]
    if isinstance(overrides, dict):
        path = os.path.join(out_dir, "overrides.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(overrides, f)
        cmd += ["--overrides", path]
    elif overrides is not None:
        cmd += ["--overrides", overrides]
    run = run_blender(cmd, cwd=REPO)
    log = run.stdout + run.stderr
    info = None
    for line in run.stdout.splitlines():
        if line.startswith("@@JSON@@"):
            info = json.loads(line[len("@@JSON@@"):])
    return {"code": run.returncode, "log": log, "info": info, "glb": os.path.join(out_dir, f"{titan}.glb"),
            "parts": os.path.join(out_dir, f"{titan}.parts.json"), "blend": os.path.join(out_dir, f"{titan}.blend")}


def knobs_only(titan: str, out: str, overrides: str | None = None) -> subprocess.CompletedProcess:
    cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1",
           "-P", os.path.join(SCRIPTS, f"build_{titan}.py"), "--", "--out", out + ".glb",
           "--knobs-out", out, "--knobs-only"]
    if overrides is not None:
        cmd += ["--overrides", overrides]
    return run_blender(cmd, cwd=REPO)


def last_lines(log: str, n: int = 6) -> str:
    return " | ".join(line.strip() for line in log.strip().splitlines()[-n:])


# ---- reading the committed files ---------------------------------------------------------------
def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def knob_list(titan: str) -> list:
    return load(os.path.join(ASSETS, f"{titan}.knobs.json"))["knobs"]


def part_names(pmap: dict) -> set:
    return {p["name"] for p in pmap["parts"]} | {p["group"] for p in pmap["parts"]}


def part_box(pmap: dict, part: str) -> list | None:
    """[min x, min y, min z, max x, max y, max z] in mm of the part's (or group's) vertices."""
    ids = {p["id"] for p in pmap["parts"] if part in (p["name"], p["group"])}
    pts = [v[:3] for v in pmap["vertices"] if v[3] in ids]
    if not pts:
        return None
    return [min(p[a] for p in pts) for a in range(3)] + [max(p[a] for p in pts) for a in range(3)]


def unlabelled_share(glb: str, pmap: dict) -> float:
    """Percent of the GLB's vertices with no part-map vertex within COVER_MM."""
    cell = COVER_MM
    grid: dict = {}
    for x, y, z, _ in pmap["vertices"]:
        grid.setdefault((math.floor(x / cell), math.floor(y / cell), math.floor(z / cell)), []).append((x, y, z))
    pts = glb_stats.positions(glb)
    missing = 0
    for p in pts:
        q = [c * 1000.0 for c in p]
        key = [math.floor(c / cell) for c in q]
        near = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for v in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        if (v[0] - q[0]) ** 2 + (v[1] - q[1]) ** 2 + (v[2] - q[2]) ** 2 <= cell * cell:
                            near = True
                            break
                    if near:
                        break
                if near:
                    break
        missing += not near
    return 100.0 * missing / max(1, len(pts))


def check_part_map(c: Checks, titan: str, pmap: dict, glb: str, knobs: list, where: str) -> None:
    ids = {p["id"] for p in pmap["parts"]}
    c.check(pmap.get("version") == 1 and pmap.get("titan") == titan, f"{titan} {where}: part map version 1 for {titan}")
    c.check(len(ids) == len(pmap["parts"]) and all(p["name"].strip() and p["vertices"] > 0 for p in pmap["parts"]),
            f"{titan} {where}: {len(ids)} parts, each named, with unique ids and vertices")
    c.check(all(v[3] in ids for v in pmap["vertices"]), f"{titan} {where}: every part-map vertex has a known part")
    tris = pmap["texture"]["triangles"]
    c.check(tris and all(t[6] in ids and all(0 <= u <= 10000 for u in t[:6]) for t in tris),
            f"{titan} {where}: {len(tris)} texture triangles, each with a known part and UVs inside the image")
    share = unlabelled_share(glb, pmap)
    c.check(share <= MAX_UNLABELLED, f"{titan} {where}: {share:.2f}% of the GLB's vertices have no part-map vertex within "
            f"{COVER_MM} mm (at most {MAX_UNLABELLED}%)")
    names = part_names(pmap)
    for kn in knobs:
        c.check(bool(kn["label"].strip()) and kn["part"] in names,
                f"{titan} {where}: knob {kn['name']} ('{kn['label']}') changes '{kn['part']}', a part in the map")


# ---- the checks ---------------------------------------------------------------------------------
def coverage(c: Checks, titans: list, **_) -> None:
    for titan in titans:
        files = [os.path.join(ASSETS, f"{titan}{ext}") for ext in (".glb", ".parts.json", ".knobs.json")]
        if not c.check(all(os.path.isfile(f) for f in files), f"{titan}: GLB, part map and knobs file are committed"):
            continue
        doc = load(files[2])
        knobs = doc["knobs"]
        c.check(doc.get("version") == 1 and doc.get("titan") == titan and 4 <= len(knobs) <= 8,
                f"{titan}: knobs file version 1 with 4 to 8 knobs ({len(knobs)})")
        c.check(all(kn["min"] <= kn["default"] <= kn["max"] and kn["min"] < kn["max"] for kn in knobs),
                f"{titan}: every knob's default lies inside its min..max")
        c.check(all(kn["default"] == 1.0 for kn in knobs if kn["unit"] == "x"), f"{titan}: every factor knob (unit x) defaults to 1.0")
        check_part_map(c, titan, load(files[1]), files[0], knobs, "committed")


def knobs(c: Checks, titans: list, tmp: str, **_) -> None:
    for titan in titans:
        out = os.path.join(tmp, f"{titan}.knobs.json")
        run = knobs_only(titan, out)
        if not c.check(run.returncode == 0 and os.path.isfile(out), f"{titan}: --knobs-only writes the knobs file"):
            print("     " + last_lines(run.stdout + run.stderr))
            continue
        c.check(load(out) == load(os.path.join(ASSETS, f"{titan}.knobs.json")),
                f"{titan}: the committed knobs file is what the script's KNOBS list writes")


def same_geometry(c: Checks, titan: str, built: str, committed: str, what: str, ref: str = "the committed GLB") -> None:
    a, b = glb_stats.stats(built), glb_stats.stats(committed)
    c.check(a["tris"] == b["tris"], f"{titan} {what}: {a['tris']} triangles, as {ref} ({b['tris']})")
    gap = max(abs(x - y) for lo_hi in zip(a["bounds"], b["bounds"]) for x, y in zip(*lo_hi)) * 1000.0
    c.check(gap <= BOUNDS_MM, f"{titan} {what}: bounds within {BOUNDS_MM} mm of {ref} ({gap:.3f} mm)")
    c.check(a["bones"] == b["bones"], f"{titan} {what}: the same {len(b['bones'])} bones")
    c.check(a["clips"] == b["clips"], f"{titan} {what}: the same clips {b['clips']}")


def defaults(c: Checks, titans: list, tmp: str, texture: int, **_) -> None:
    for titan in titans:
        r = build(titan, os.path.join(tmp, f"{titan}-default"), texture=texture)
        if not c.check(r["code"] == 0 and r["info"], f"{titan}: default build runs (texture {texture})"):
            print("     " + last_lines(r["log"]))
            continue
        same_geometry(c, titan, r["glb"], os.path.join(ASSETS, f"{titan}.glb"), "default build")
        c.check(load(r["parts"]) == load(os.path.join(ASSETS, f"{titan}.parts.json")),
                f"{titan}: the default build's part map is the committed one")


def extremes(c: Checks, titans: list, tmp: str, texture: int, knob: list | None = None, **_) -> None:
    for titan in titans:
        committed = glb_stats.stats(os.path.join(ASSETS, f"{titan}.glb"))
        for kn in knob_list(titan):
            if knob and kn["name"] not in knob:
                continue
            boxes: dict = {}
            for end in ("min", "max"):
                what = f"{titan} {kn['name']}={kn[end]} ({end})"
                r = build(titan, os.path.join(tmp, f"{titan}-{kn['name']}-{end}"), {kn["name"]: kn[end]}, texture)
                if not c.check(r["code"] == 0 and r["info"], f"{what}: builds"):
                    print("     " + last_lines(r["log"]))
                    continue
                s = glb_stats.stats(r["glb"])
                c.check(s["bones"] == committed["bones"], f"{what}: keeps all {len(committed['bones'])} bones")
                c.check(s["clips"] == committed["clips"], f"{what}: keeps the clips {committed['clips']}")
                c.check(s["tris"] < MAX_TRIS, f"{what}: {s['tris']} triangles (under {MAX_TRIS})")
                c.check(s["bytes"] < MAX_BYTES, f"{what}: {s['bytes'] / 1048576:.2f} MB (under {MAX_BYTES // 1048576} MB)")
                pmap = load(r["parts"])
                c.check(kn["part"] in part_names(pmap), f"{what}: its part '{kn['part']}' is in its part map")
                boxes[end] = part_box(pmap, kn["part"])
                if not c.check(r["info"]["knobs"].get(kn["name"]) == kn[end], f"{what}: the build used the override"):
                    print(f"     it used {r['info']['knobs']}")
            if boxes.get("min") and boxes.get("max"):
                moved = max(abs(a - b) for a, b in zip(boxes["min"], boxes["max"]))
                c.check(moved >= MIN_EFFECT_MM, f"{titan} {kn['name']}: {kn['part']} changes between min and max "
                        f"(its box moves {moved:.1f} mm; at least {MIN_EFFECT_MM} mm)")


def edges(c: Checks, titans: list, tmp: str, **_) -> None:
    titan = titans[0]
    kn = knob_list(titan)[0]
    cases = [
        ("an unknown knob name", {"no_such_knob": 1.0}, "'no_such_knob' is not a knob of"),
        ("a value under the min", {kn["name"]: kn["min"] - abs(kn["min"]) * 0.5 - 0.01}, "must be between"),
        ("a value over the max", {kn["name"]: kn["max"] * 2 + 1}, "must be between"),
        ("a value that is not a number", {kn["name"]: "big"}, "must be a number"),
        ("true as a value", {kn["name"]: True}, "must be a number"),
        ("a list instead of an object", [1, 2], "must hold"),
    ]
    for what, data, words in cases:
        path = os.path.join(tmp, "bad.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        run = knobs_only(titan, os.path.join(tmp, "edge.knobs.json"), path)
        err = run.stderr + run.stdout
        c.check(run.returncode == 2 and "KNOB ERROR" in err and words in err,
                f"{titan}: {what} is refused with a plain message (exit {run.returncode}: "
                f"{next((ln for ln in err.splitlines() if 'KNOB ERROR' in ln), last_lines(err, 2))})")
    raw_cases = [  # files json.dump cannot write: each must still be refused with KNOB ERROR and exit 2
        ("a 5000-digit integer", ('{"%s": 1%s}' % (kn["name"], "0" * 5000)).encode()),
        ("bytes that are not UTF-8", b'{"' + kn["name"].encode() + b'": 1.0, "\xff\xfe": 2}'),
        ("JSON nested 100000 deep (Python gives up)", b"[" * 100000 + b"]" * 100000),
    ]
    for what, raw in raw_cases:
        path = os.path.join(tmp, "raw.json")
        with open(path, "wb") as f:
            f.write(raw)
        run = knobs_only(titan, os.path.join(tmp, "edge.knobs.json"), path)
        err = run.stderr + run.stdout
        c.check(run.returncode == 2 and "KNOB ERROR" in err and "Traceback" not in err,
                f"{titan}: {what} is refused with a plain message (exit {run.returncode}: "
                f"{next((ln for ln in err.splitlines() if 'KNOB ERROR' in ln), last_lines(err, 2))[:160]})")
    path = os.path.join(tmp, "not-json.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{knob: 1")
    run = knobs_only(titan, os.path.join(tmp, "edge.knobs.json"), path)
    c.check(run.returncode == 2 and "is not JSON" in run.stderr, f"{titan}: a file that is not JSON is refused (exit {run.returncode})")
    run = knobs_only(titan, os.path.join(tmp, "edge.knobs.json"), os.path.join(tmp, "missing.json"))
    c.check(run.returncode == 2 and "cannot read" in run.stderr, f"{titan}: a missing overrides file is refused (exit {run.returncode})")
    empty = os.path.join(tmp, "empty.json")
    open(empty, "w").close()
    r = build(titan, os.path.join(tmp, f"{titan}-empty"), empty, texture=256)
    if c.check(r["code"] == 0 and "is empty" in r["log"], f"{titan}: an empty overrides file builds, with a note"):
        same_geometry(c, titan, r["glb"], os.path.join(ASSETS, f"{titan}.glb"), "empty overrides")
    # the same input twice: byte for byte?
    over = {kn["name"]: kn["max"]}
    a = build(titan, os.path.join(tmp, f"{titan}-twice-a"), over, texture=256)
    b = build(titan, os.path.join(tmp, f"{titan}-twice-b"), over, texture=256)
    if c.check(a["code"] == 0 and b["code"] == 0, f"{titan}: the same overrides build twice"):
        same = open(a["glb"], "rb").read() == open(b["glb"], "rb").read()
        diff = glb_stats.differences(a["glb"], b["glb"])
        geometry = [d for d in diff if d not in ("mesh triangles", "mesh NORMAL", "mesh TANGENT")]
        print(f"     identical bytes: {same}; differs in: {diff or 'nothing'}")
        c.check(not geometry, f"{titan}: two builds differ at most in triangle order and float noise in normals "
                f"(the glTF exporter's), never in positions, UVs, weights, clips or images: {geometry or 'none'}")
        same_geometry(c, titan, b["glb"], a["glb"], "second build", "the first build")
        c.check(load(a["parts"]) == load(b["parts"]), f"{titan}: two builds write the same part map")


CHECKS = {"coverage": coverage, "knobs": knobs, "defaults": defaults, "extremes": extremes, "edges": edges}


def main() -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    p.add_argument("checks", nargs="+", choices=[*CHECKS, "all"])
    p.add_argument("--titan", action="append", choices=TITANS, help="only this titan (repeat for more)")
    p.add_argument("--texture-size", type=int, default=None,
                   help="texture size for the builds (default: 512 for defaults, 2048 for extremes)")
    p.add_argument("--keep", default=None, help="build into this folder and keep it")
    p.add_argument("--knob", action="append", help="extremes: only this knob (repeat for more)")
    a = p.parse_args()
    names = list(CHECKS) if "all" in a.checks else a.checks
    needs_blender = any(n != "coverage" for n in names)
    skipped = []
    if needs_blender and shutil.which(BLENDER) is None:
        skipped = [n for n in names if n != "coverage"]
        print(f"SKIPPED {', '.join(skipped)}: Blender ({BLENDER}) is not installed; only the coverage check can run")
        names = [n for n in names if n == "coverage"]
    c = Checks()
    tmp = a.keep or tempfile.mkdtemp(prefix="titan-shapes-")
    os.makedirs(tmp, exist_ok=True)
    try:
        for name in names:
            print(f"\n== {name}", flush=True)
            texture = a.texture_size or (2048 if name == "extremes" else 512)
            CHECKS[name](c, a.titan or TITANS, tmp=tmp, texture=texture, knob=a.knob)
    finally:
        if not a.keep:
            shutil.rmtree(tmp, ignore_errors=True)
    if c.failed:
        print("\nFAILED")
        return 1
    if skipped:
        allowed = os.environ.get("TT_ALLOW_NO_BLENDER") == "1"
        print(f"\n{'PASS, but ' if allowed else 'FAILED: '}SKIPPED (no Blender): {', '.join(skipped)}"
              + ("" if allowed else " (install Blender, or set TT_ALLOW_NO_BLENDER=1 to accept the skip)"))
        return 0 if allowed else 3
    print("\nPASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
