#!/usr/bin/env python3
"""Prints a Godot .tscn/.tres with the parts that change on every save made the same.

Godot gives resources and nodes new random ids (and a different id per save path), so two builds of the
same scene differ even when nothing real changed. This renumbers resource ids in the order they are
defined and drops uid and unique_id values. tests/check.sh compares a fresh build with the committed
file through it, to catch a scene nobody re-built after changing its builder.

Run: python3 tools/normalize_scene.py <file>
"""

import re
import sys

ID_DEF = re.compile(r'^\[(?:ext|sub)_resource [^\]]*\bid="([^"]+)"')
UID = re.compile(r' uid="uid://[^"]*"')
UNIQUE_ID = re.compile(r' unique_id=\d+')


def normalize(text: str) -> str:
    names: dict[str, str] = {}
    for line in text.splitlines():
        match = ID_DEF.match(line)
        if match and match.group(1) not in names:
            names[match.group(1)] = f"id{len(names)}"
    out = UNIQUE_ID.sub("", UID.sub("", text))
    for old, new in names.items():
        out = out.replace(f'"{old}"', f'"{new}"')
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        sys.stdout.write(normalize(f.read()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
