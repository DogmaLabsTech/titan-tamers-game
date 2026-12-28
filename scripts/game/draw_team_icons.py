"""Draws the Team page's icons as .svg: the five types, the kinds of move and the page's buttons.

    python3 scripts/game/draw_team_icons.py assets/game/team/icons

Each is 96 x 96: one plump shape in two tones with a light on its upper left, and a dark round edge.
"""
import math
import os
import sys

INK = "#21264a"


def star(points, big, small, cx=48, cy=48, turn=-90):
    out = []
    for k in range(points * 2):
        r = big if k % 2 == 0 else small
        a = math.radians(turn + k * 180 / points)
        out.append(f"{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}")
    return "M" + " L".join(out) + "Z"


# name -> (upper colour, lower colour, the shape, what is drawn over it)
ICONS = {
    "fire": ("#ffd84f", "#f2572c", "M50 8 C54 26 78 34 78 60 C78 78 65 89 48 89 C31 89 18 78 18 60 C18 46 27 40 30 26 C37 30 40 36 40 42 C48 34 51 22 50 8Z",
             '<path d="M49 52 C52 60 62 63 62 73 C62 81 56 85 48 85 C40 85 34 81 34 73 C34 65 46 62 49 52Z" fill="#fff1a8"/>'),
    "water": ("#8fe3ff", "#2478df", "M48 8 C58 26 77 42 77 61 C77 78 64 89 48 89 C32 89 19 78 19 61 C19 42 38 26 48 8Z",
              '<path d="M31 60 C31 71 38 78 47 79" fill="none" stroke="#e9fbff" stroke-width="7" stroke-linecap="round"/>'),
    "nature": ("#c3ec62", "#3a9d43", "M84 12 C88 48 74 82 42 82 C24 82 14 69 16 54 C19 28 50 20 84 12Z",
               '<path d="M12 88 C26 66 44 48 66 32" fill="none" stroke="#1f6b35" stroke-width="6" stroke-linecap="round"/>'),
    "storm": ("#fff08a", "#f0a51c", "M56 6 L20 52 L42 52 L34 90 L76 38 L52 38 L62 6Z", ""),
    "cosmic": ("#e6c4ff", "#7a49d6", star(4, 42, 15), '<circle cx="77" cy="21" r="7" fill="#fff3c4"/><circle cx="21" cy="77" r="5" fill="#fff3c4"/>'),
    "plain": ("#f1e2c4", "#b08a63", star(8, 41, 28, turn=-80), ""),
    "guard": ("#a9d4ff", "#3f73cf", "M48 8 C58 16 70 19 82 19 C84 52 72 78 48 90 C24 78 12 52 14 19 C26 19 38 16 48 8Z",
              '<path d="M48 22 C54 26 62 29 70 30 C70 52 62 68 48 77Z" fill="#ffffff" fill-opacity=".38"/>'),
    "heal": ("#ff9db2", "#e0446b", "M48 86 C18 64 10 50 10 35 C10 20 21 12 31 12 C39 12 45 17 48 24 C51 17 57 12 65 12 C75 12 86 20 86 35 C86 50 78 64 48 86Z",
             '<path d="M23 36 C23 29 27 25 33 24" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-opacity=".9"/>'),
    "swap": ("#7fd3f2", "#2f7fc4", "M30 8 L52 32 L38 32 L38 62 L22 62 L22 32 L8 32Z M66 88 L44 64 L58 64 L58 34 L74 34 L74 64 L88 64Z", ""),
    "pencil": ("#ffd75a", "#f0962a", "M66 10 L86 30 L36 80 L12 86 L16 60Z",
               '<path d="M66 10 L86 30 L77 39 L57 19Z" fill="#f2708a"/><path d="M12 86 L15 68 L30 83Z" fill="#ffe9c9"/><path d="M12 86 L13.5 77 L21 84.5Z" fill="#21264a"/>'),
    "potion": ("#ffb3c6", "#e54d77", "M38 10 L58 10 L58 32 C74 39 82 50 82 63 C82 79 68 88 48 88 C28 88 14 79 14 63 C14 50 22 39 38 32Z",
               '<path d="M36 8 L60 8 L60 19 L36 19Z" fill="#c68a4e"/><path d="M27 58 C27 51 31 47 37 45" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-opacity=".9"/><path d="M48 80 C38 73 36 68 36 63 C36 56 45 55 48 62 C51 55 60 56 60 63 C60 68 58 73 48 80Z" fill="#fff"/>'),
    "flag": ("#ff8f6b", "#dc3f3f", "M22 10 L82 24 L60 42 L74 62 L22 56Z", '<path d="M20 8 L20 90" stroke="#8a5a34" stroke-width="9" stroke-linecap="round"/>'),
    "home": ("#ffc27a", "#e0703c", "M48 10 L90 48 L78 48 L78 86 L18 86 L18 48 L6 48Z", '<path d="M39 86 L39 64 C39 52 57 52 57 64 L57 86Z" fill="#fff1cf"/>'),
    "dice": ("#ffffff", "#c9d6ee", "M22 12 L74 12 C81 12 84 15 84 22 L84 74 C84 81 81 84 74 84 L22 84 C15 84 12 81 12 74 L12 22 C12 15 15 12 22 12Z",
             "".join(f'<circle cx="{x}" cy="{y}" r="7.5" fill="#e0446b"/>' for x, y in ((31, 31), (65, 31), (48, 48), (31, 65), (65, 65)))),
    "tick": ("#b7ee7c", "#3f9f47", "M14 50 L30 34 L42 47 L68 16 L85 31 L44 81Z", ""),
}


def draw(name):
    top, low, shape, over = ICONS[name]
    detail = {
        "nature": '<path d="M34 57L34 40M44 49L61 50" stroke="#257742" stroke-width="5" stroke-linecap="round"/>',
        "home": '<path d="M7 48L48 10L89 48H76L48 26L20 48Z" fill="#d84236"/><circle cx="48" cy="43" r="6" fill="#884332"/>',
        "flag": '<path d="M36 15L52 18L45 58L33 57Z" fill="#fff" opacity=".32"/><circle cx="20" cy="9" r="7" fill="#ffcd57"/>',
        "water": '<circle cx="34" cy="46" r="5" fill="#fff"/>',
        "storm": '<path d="M52 38L42 52L34 90L76 38Z" fill="#ff941a"/>',
        "guard": '<path d="M48 30L59 46L48 63L37 46Z" fill="#fff4bf"/>',
        "cosmic": '<path d="M48 30L57 48L48 66L39 48Z" fill="#fff4ca"/>',
        "pencil": '<path d="M57 19L77 39L72 44L52 24Z" fill="#fef6cf"/>',
        "potion": '<path d="M35 24H61" stroke="#fff2cc" stroke-width="6" stroke-linecap="round"/>',
    }.get(name, "")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">
<defs><linearGradient id="g" x1="0.25" y1="0" x2="0.6" y2="1"><stop offset="0.1" stop-color="{top}"/><stop offset="0.95" stop-color="{low}"/></linearGradient>
<clipPath id="c"><path d="{shape}"/></clipPath></defs>
<path d="{shape}" fill="{INK}" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>
<path d="{shape}" fill="url(#g)" stroke="url(#g)" stroke-width="2" stroke-linejoin="round"/>
<g clip-path="url(#c)" fill="none"><path d="{shape}" stroke="#fff" stroke-opacity=".68" stroke-width="7" transform="translate(3.5 4)"/>
<path d="{shape}" stroke="#391653" stroke-linejoin="round" stroke-opacity=".20" stroke-width="5" transform="translate(-2.5 -3)"/></g>
{over}{detail}
</svg>
'''


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in ICONS:
        with open(os.path.join(out, name + ".svg"), "w", newline="\n") as f:
            f.write(draw(name))
    print("drew", len(ICONS))


if __name__ == "__main__":
    main()
