"""Draws the pictures of the profile README. Usage: python build.py FONT_DIR

FONT_DIR holds jb.ttf (JetBrains Mono) and on.ttf (Onest), variable fonts under the OFL.
Needs fonttools and brotli. Only the letters used are embedded, since GitHub shows SVG
files without access to the network.
"""
import base64, io, random, sys
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools import subset
from fontTools.ttLib import TTFont

OUT, FONTS = Path(__file__).parent, Path(sys.argv[1])
INK, EDGE, OFF, TEXT, SOFT, AMBER = "#15120d", "#332b1f", "#2b241a", "#fff0d6", "#b9a88c", "#ffb020"


def font(name, file, chars):
    opts = subset.Options(flavor="woff2", layout_features=["kern"])
    f = TTFont(FONTS / file)
    s = subset.Subsetter(opts)
    s.populate(text=chars)
    s.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:{name};font-weight:100 900;src:url(data:font/woff2;base64,{data})}}"


def save(name, w, h, title, body, mono, sans, css=""):
    # 4 clear units above and below keep cards apart where they wrap.
    fonts = (font("M", "jb.ttf", mono) if mono else "") + font("S", "on.ttf", sans)
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h+8}" viewBox="0 -4 {w} {h+8}" role="img" aria-label="{escape(title)}">'
        f"<style>{fonts}.m{{font-family:M,monospace}}.s{{font-family:S,sans-serif}}{css}"
        f"@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="{INK}" stroke="{EDGE}"/>{body}</svg>\n'
    )


def dot(x, y, r, fill, extra=""):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}"{extra}/>'


def bitmap(rows, x, y, pitch, r, colors, off=None):
    out = ""
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            fill = colors.get(c, off)
            if fill:
                out += dot(x + i * pitch, y + j * pitch, r, fill)
    return out


# --- header: a dot-matrix board ------------------------------------------------
LETTERS = {
    "x": ["     ", "     ", "#   #", " # # ", "  #  ", " # # ", "#   #"],
    "n": ["     ", "     ", "# ## ", "##  #", "#   #", "#   #", "#   #"],
    "e": ["     ", "     ", " ### ", "#   #", "#####", "#    ", " ####"],
    "t": [" #   ", " #   ", "#### ", " #   ", " #   ", " #  #", "  ## "],
    "m": ["     ", "     ", "## # ", "# # #", "# # #", "# # #", "# # #"],
}


def header():
    w, h, p, cols, rows = 836, 270, 14, 58, 13
    x0, y0, word = (w - (cols - 1) * p) / 2, 24, "xxnetme"
    left, top = (cols - (len(word) * 6 - 1)) // 2, 3
    lit = {}
    for k, ch in enumerate(word):
        for j, row in enumerate(LETTERS[ch]):
            for i, c in enumerate(row):
                if c == "#":
                    lit[left + k * 6 + i, top + j] = AMBER if 2 <= k <= 4 else TEXT
    body = '<g fill="%s">' % OFF
    for i in range(cols):
        for j in range(rows):
            if (i, j) not in lit:
                body += f'<circle cx="{x0+i*p:g}" cy="{y0+j*p}" r="3.4"/>'
    body += "</g>"
    for i in range(cols):
        column = [(j, c) for (a, j), c in lit.items() if a == i]
        if column:
            body += f'<g class="c" style="animation-delay:{i*.035:.2f}s">' + "".join(dot(x0 + i * p, y0 + j * p, 5.2, c) for j, c in column) + "</g>"
    # Packets run along the rows the word leaves free.
    rng = random.Random(7)
    css = ""
    for n, (row, back) in enumerate([(0, 0), (1, 1), (11, 0), (12, 1)]):
        a, b = x0, x0 + (cols - 1) * p
        if back:
            a, b = b, a
        step = p if not back else -p
        tail = "".join(dot(-k * step, 0, 3.8, AMBER, f' opacity="{o}"') for k, o in enumerate([1, .6, .35, .15]))
        css += f"@keyframes p{n}{{0%{{transform:translate({a:g}px,{y0+row*p}px);opacity:0}}6%{{opacity:1}}55%{{opacity:1}}60%,100%{{transform:translate({b:g}px,{y0+row*p}px);opacity:0}}}}"
        body += f'<g opacity="0" style="animation:p{n} {rng.uniform(7,10):.1f}s steps({cols-1}) {n*1.7:.1f}s infinite">{tail}</g>'
    css += "@keyframes w{0%,82%,100%{opacity:1}88%{opacity:.35}}.c{animation:w 6s ease-in-out infinite}"
    line = "CLI tools, an Android app, browser extensions and C++ graphics fixes"
    body += f'<text class="s" x="{w/2}" y="237" text-anchor="middle" font-size="18" font-weight="450" fill="{SOFT}">{line}</text>'
    save("header.svg", w, h, "xxnetme: " + line, body, "", line, css)


# --- the two main projects -----------------------------------------------------
def pocketbridge():
    c = "#6fe3b4"
    d = "#2f6b55"
    phone = ["#######", "#     #", "# ooo #", "#     #", "# ooo #", "#     #", "# oo  #", "#     #", "#######", "#  o  #", "#######"]
    page = ["###############", "# o o         #", "###############", "#             #", "# ooo ooo ooo #", "# ooo ooo ooo #", "#             #", "# ooo ooo ooo #", "# ooo ooo ooo #", "#             #", "###############"]
    x, y, p = 35, 34, 8
    body = bitmap(phone, x, y, p, 2.9, {"#": c, "o": d})
    body += bitmap(page, 267, y, p, 2.9, {"#": c, "o": d})
    css = "@keyframes f{0%{transform:translateX(0);opacity:0}10%,80%{opacity:1}100%{transform:translateX(136px);opacity:0}}"
    for n, row in enumerate([3, 5, 7]):
        body += "".join(dot(106 + i * p, y + row * p, 1.6, OFF) for i in range(18))
        body += f'<g style="animation:f 2.8s steps(17) {n*.8:.1f}s infinite">' + dot(106, y + row * p, 3.2, TEXT) + dot(98, y + row * p, 2.4, c) + "</g>"
    main_card("pocketbridge.svg", body, "PocketBridge", c, ["Phone files on your computer over Wi-Fi.", "Nothing to install on the computer."], "Java, Android, WebDAV", css)


def rutube():
    c = "#ff7a59"
    d = "#7a3d2d"
    body, css = "", "@keyframes h{to{transform:translateX(304px)}}"
    p = 8
    for f in range(4):
        x = 35 + f * 88
        # A shape that moves on from frame to frame.
        for i in range(9):
            for j in range(7):
                hill = j >= 6 - abs(4 - i) // -2 - 2 - (1 if abs(i - 4) < 2 else 0)
                sun = (i - 1 - f * 2) ** 2 + (j - 1) ** 2 <= 1
                body += dot(x + i * p, 34 + j * p, 2.9, TEXT if sun else c if hill and j > 3 else OFF)
    for i in range(43):
        body += dot(35 + i * p, 106, 2.2 if i % 11 else 3, d if i % 11 else c)
    body += f'<g style="animation:h 6s steps(38) infinite alternate">' + "".join(dot(35, 98 + k * p, 3, TEXT) for k in range(3)) + "</g>"
    main_card("rutube-tools.svg", body, "RuTube Tools", c, ["Save RuTube videos and playlists as MP4,", "step through frames and grab them as PNG."], "JavaScript, Firefox, Chromium", css)


def main_card(file, art, name, color, lines, stack, css):
    body = art + f'<text class="s" x="32" y="172" font-size="25" font-weight="700" fill="{TEXT}">{name}</text>'
    for k, line in enumerate(lines):
        body += f'<text class="s" x="32" y="{201+k*22}" font-size="16" fill="{SOFT}">{line}</text>'
    body += f'<text class="m" x="32" y="260" font-size="13.5" font-weight="500" fill="{color}">{stack}</text>'
    save(file, 414, 286, f"{name}. {' '.join(lines)}", body, stack, name + "".join(lines), css)


# --- command line tools --------------------------------------------------------
TOOLS = [
    ("portx", ["Find what holds a port", "and stop it"], "#ffb020", ["#######", "#     #", "# # # #", "# # # #", "#     #", "##   ##", " ##### "]),
    ("env-guard", ["Audit .env files and", "catch leaked secrets"], "#8fd16a", ["  ###  ", " #   # ", " #   # ", "#######", "### ###", "### ###", "#######"]),
    ("unghost", ["Reveal invisible and", "Trojan Source Unicode"], "#b9a5ff", ["  ###  ", " ##### ", "## # ##", "## # ##", "#######", "#######", "# # # #"]),
    ("promptpak", ["Pack a codebase into", "one prompt for an LLM"], "#63c7f2", ["###### ", "#    ##", "# ## ##", "#    ##", "# ## ##", "#    ##", "###### "]),
    ("benchx", ["Benchmark commands and", "compare the results"], "#ff8fb1", ["     ##", "     ##", "  ## ##", "  ## ##", "  ## ##", "#### ##", "#######"]),
    ("git-tidy", ["Prune merged and stale", "Git branches safely"], "#f2d64b", ["##   ##", "##   ##", " #   # ", " # ##  ", " ##    ", "##     ", "##     "]),
]


def tools():
    for name, lines, color, icon in TOOLS:
        body = bitmap(icon, 29, 31, 7, 2.7, {"#": color}, OFF)
        body += f'<text class="m" x="88" y="59" font-size="20" font-weight="700" fill="{TEXT}">{name}</text>'
        for k, line in enumerate(lines):
            body += f'<text class="s" x="26" y="{109+k*21}" font-size="15.5" fill="{SOFT}">{line}</text>'
        save(name + ".svg", 272, 152, f"{name}. {' '.join(lines)}", body, name, "".join(lines))


header(), pocketbridge(), rutube(), tools()
