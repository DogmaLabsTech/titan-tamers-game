"""Writes how Godot takes in the map's pictures (assets/game/map/*.import): the big ones packed for the graphics card
and all but the paper with smaller copies of themselves, so they stay clean when they are drawn small. Only for a picture
that has no .import yet; Godot fills in the rest at its next import.

    python3 scripts/game/map/write_imports.py assets/game/map
"""
import os
import sys

PACKED = ("island", "sea", "card-")
PLAIN = ("sheet", "tag", "frame")

folder = sys.argv[1]
for file in sorted(os.listdir(folder)):
    if not file.endswith(".webp") or os.path.exists(f"{folder}/{file}.import"):
        continue
    packed, plain = file.startswith(PACKED), file.startswith(PLAIN)
    with open(f"{folder}/{file}.import", "w") as out:
        out.write(f"""[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://{folder}/{file}"

[params]

compress/mode={2 if packed else 0}
compress/high_quality={"true" if packed else "false"}
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map=0
compress/channel_pack=0
mipmaps/generate={"false" if plain else "true"}
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/fix_alpha_border={"false" if file.startswith("card-") else "true"}
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
""")
        print(file)
