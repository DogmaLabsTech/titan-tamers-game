"""Brings a freshly built titan into Godot with the settings the titan test wants (docs/titan-bar.md).

  python3 tests/titans/import_titan.py <id> [<id> ...]      (from the repo root; needs `godot` on PATH)

For each titan whose assets/titans/<id>.glb exists: imports it once (Godot writes the .glb.import and
extracts the baked pictures as <id>_<id>-colour.jpg, -normal.jpg and, for a titan with glow,
-glow.jpg; Driplet has a -splash.jpg too), then sets import_script/path to titan_import.gd in the .glb.import and compress/mode=2
(plus compress/normal_map=1 on the normal map) in each picture's .import, and imports again so the
settings take. Prints what it changed; exits 1 when a file it needs is missing after the import.
Godot runs headless, at low priority, with the dummy audio driver (never a window).
"""

import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(REPO, "assets", "titans")
PICTURES = ("colour", "normal", "glow", "splash")


def godot_import() -> None:
    """Godot's headless import; stops the script (exit 1, Godot's last lines shown) when it fails or times out."""
    r = subprocess.run(["nice", "-n", "10", "timeout", "600", "godot", "--headless", "--path", REPO, "--audio-driver", "Dummy",
                        "--import"], check=False, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FAIL godot --import exited {r.returncode}")
        print("\n".join((r.stdout + r.stderr).splitlines()[-20:]))
        sys.exit(1)


def set_line(path: str, key: str, value: str) -> bool:
    """Sets `key=value` in an .import file's [params]; True when it changed."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    line = f"{key}={value}"
    if re.search(rf"^{re.escape(line)}$", text, re.M):
        return False
    if re.search(rf"^{re.escape(key)}=", text, re.M):
        text = re.sub(rf"^{re.escape(key)}=.*$", line, text, flags=re.M)
    else:
        text = text.rstrip("\n") + "\n" + line + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def main(ids: list) -> int:
    godot_import()
    bad = 0
    for tid in ids:
        glb = os.path.join(ASSETS, f"{tid}.glb")
        if not os.path.exists(glb) or not os.path.exists(glb + ".import"):
            print(f"FAIL {tid}: no {glb} (or Godot did not import it)")
            bad += 1
            continue
        changed = []
        if set_line(glb + ".import", "import_script/path", '"res://scripts/titans/titan_import.gd"'):
            changed.append("import script")
        for pic in PICTURES:
            imp = os.path.join(ASSETS, f"{tid}_{tid}-{pic}.jpg.import")
            if not os.path.exists(imp):
                if pic not in ("glow", "splash"):  # only some titans have these
                    print(f"FAIL {tid}: no {os.path.basename(imp)} after the import")
                    bad += 1
                continue
            if set_line(imp, "compress/mode", "2"):
                changed.append(f"{pic} compressed")
            if pic == "normal" and set_line(imp, "compress/normal_map", "1"):
                changed.append("normal map")
        os.utime(glb)
        print(f"ok   {tid}: {', '.join(changed) or 'already set'}")
    godot_import()
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))
