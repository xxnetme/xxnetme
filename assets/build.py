"""Draws the pictures of the profile README. Usage: python build.py FONT_DIR

FONT_DIR holds jb.ttf (JetBrains Mono) and on.ttf (Onest), variable fonts under the OFL.
Needs fonttools and brotli. Only the letters used are embedded, since GitHub shows SVG
files without access to the network.
"""
import base64, colorsys, io, json, random, re, sys
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools import subset
from fontTools.ttLib import TTFont

OUT, FONTS = Path(__file__).parent, Path(sys.argv[1])
INK, EDGE, OFF, TEXT, SOFT, AMBER = "#15120d", "#332b1f", "#2b241a", "#fff0d6", "#b9a88c", "#ffb020"
# The same colors on the light theme. Accents that are not here are darkened until they can be read.
LIGHT = {
    INK: "#fffaf0", EDGE: "#e6dac3", OFF: "#efe5d2", TEXT: "#2a2114", SOFT: "#6b5d45",
    "#2f6b55": "#9fcdb9", "#7a3d2d": "#e3b3a2",
}


def light(color):
    if color not in LIGHT:
        h, l, s = colorsys.rgb_to_hls(*(int(color[k:k + 2], 16) / 255 for k in (1, 3, 5)))
        while True:
            rgb = colorsys.hls_to_rgb(h, l, s)
            linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
            if 1.01 / (sum(a * b for a, b in zip(linear, (.2126, .7152, .0722))) + .05) >= 4.5:
                break
            l -= .01
        LIGHT[color] = "#" + "".join(f"{round(c * 255):02x}" for c in rgb)
    return LIGHT[color]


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
    sid = re.sub(r"\W", "", name)
    body = (f'<clipPath id="c{sid}"><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16"/></clipPath>'
            f'<g clip-path="url(#c{sid})"><g transform="skewX(-20)"><rect class="sh" x="-120" y="0" width="70" height="{h}" fill="{TEXT}" opacity=".05"/></g></g>') + body
    css += f"@keyframes sh{{0%{{transform:translateX(0)}}55%,100%{{transform:translateX({w + 260}px)}}}}.sh{{animation:sh 7s ease-in-out infinite}}"
    fonts = (font("M", "jb.ttf", mono) if mono else "") + font("S", "on.ttf", sans)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h+8}" viewBox="0 -4 {w} {h+8}" role="img" aria-label="{escape(title)}">'
        f"<style>{fonts}.m{{font-family:M,monospace}}.s{{font-family:S,sans-serif}}{css}"
        f"@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="{INK}" stroke="{EDGE}"/>{body}</svg>\n'
    )
    (OUT / name).write_text(svg)
    (OUT / name.replace(".svg", "-light.svg")).write_text(re.sub(r"#[0-9a-f]{6}\b", lambda m: light(m[0]), svg))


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


def header(name, w, h, p, cols, lines, size):
    rows, x0, y0, word = 13, (w - (cols - 1) * p) / 2, 24 if p > 10 else 20, "xxnetme"
    k0 = p / 14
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
                body += f'<circle cx="{x0+i*p:g}" cy="{y0+j*p}" r="{3.4*k0:.1f}"/>'
    body += "</g>"
    for i in range(cols):
        column = [(j, c) for (a, j), c in lit.items() if a == i]
        if column:
            body += f'<g class="c" style="animation-delay:{i*.035:.2f}s">' + "".join(dot(x0 + i * p, y0 + j * p, round(5.2 * k0, 1), c) for j, c in column) + "</g>"
    # Packets run along the rows the word leaves free.
    rng = random.Random(7)
    css = ""
    for n, (row, back) in enumerate([(0, 0), (1, 1), (11, 0), (12, 1)]):
        a, b = x0, x0 + (cols - 1) * p
        if back:
            a, b = b, a
        step = p if not back else -p
        tail = "".join(dot(-k * step, 0, round(3.8 * k0, 1), AMBER, f' opacity="{o}"') for k, o in enumerate([1, .6, .35, .15]))
        css += f"@keyframes p{n}{{0%{{transform:translate({a:g}px,{y0+row*p}px);opacity:0}}6%{{opacity:1}}55%{{opacity:1}}60%,100%{{transform:translate({b:g}px,{y0+row*p}px);opacity:0}}}}"
        body += f'<g opacity="0" style="animation:p{n} {rng.uniform(7,10):.1f}s steps({cols-1}) {n*1.7:.1f}s infinite">{tail}</g>'
    css += "@keyframes w{0%,82%,100%{opacity:1}88%{opacity:.35}}.c{animation:w 6s ease-in-out infinite}"
    for k, line in enumerate(lines):
        body += f'<text class="s" x="{w/2}" y="{y0+12*p+45+k*24}" text-anchor="middle" font-size="{size}" font-weight="450" fill="{SOFT}">{line}</text>'
    save(name, w, h, "xxnetme: " + " ".join(lines), body, "", "".join(lines), css)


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
    # A status dot with a ring that keeps pulsing outward.
    css = "@keyframes pr{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.4);opacity:0}}.pr{transform-box:fill-box;transform-origin:center;animation:pr 2.4s ease-out infinite}" + css
    body = art + f'<circle cx="390" cy="24" r="4" fill="{color}"/><circle class="pr" cx="390" cy="24" r="4" fill="none" stroke="{color}" stroke-width="1.5"/>' + f'<text class="s" x="32" y="172" font-size="25" font-weight="700" fill="{TEXT}">{name}</text>'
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


# --- open source ---------------------------------------------------------------
def moderncore():
    """Two triangles, filled line by line the way a GPU does it."""
    c, p, body = "#7fb2ff", 8, ""
    shapes = [([(1, 9), (12, 0), (19, 9)], c, 0), ([(22, 1), (41, 3), (27, 9)], TEXT, 1.2)]
    css = "@keyframes r{0%{opacity:0}4%,78%{opacity:1}84%,100%{opacity:0}}.r{animation:r 7s infinite backwards}"

    def inside(t, x, y):
        s = [(t[k][0] - x) * (t[k - 1][1] - y) - (t[k - 1][0] - x) * (t[k][1] - y) for k in range(3)]
        return min(s) >= -.5 or max(s) <= .5

    for j in range(10):
        for i in range(43):
            body += dot(35 + i * p, 34 + j * p, 2.9, OFF)
    for t, color, late in shapes:
        for j in range(10):
            row = [i for i in range(43) if inside(t, i, j)]
            for part in range(0, len(row), 4):
                dots = "".join(dot(35 + i * p, 34 + j * p, 2.9, color) for i in row[part:part + 4])
                body += f'<g class="r" style="animation-delay:{late + j*.12 + part*.012:.2f}s">{dots}</g>'
    main_card("moderncore.svg", body, "ModernCore", c, ["Direct3D 11 renderer for GTA: San Andreas.", "I fix D3D9 compatibility, shaders, input and frame pacing."], "C++, 140+ merged pull requests", css)


def rustify():
    """An equalizer. Each bar goes up and down in whole dots behind a mask of its column."""
    c, p, rng = "#f0784a", 8, random.Random(4)
    body = css = ""
    for i in range(43):
        for j in range(10):
            body += dot(35 + i * p, 34 + j * p, 2.9, OFF)
    for i in range(0, 43, 2):
        steps = [rng.randint(2, 9) for _ in range(5)]
        for j in range(9):
            # The dot is lit while the bar is higher than it.
            keys = "".join(f"{k*20}%{{opacity:{int(steps[k] > j)}}}" for k in range(5)) + f"100%{{opacity:{int(steps[0] > j)}}}"
            css += f"@keyframes b{i}_{j}{{{keys}}}"
            color = TEXT if j > 6 else c
            body += dot(35 + i * p, 34 + (9 - j) * p, 2.9, color, f' opacity="{int(steps[0] > j)}" style="animation:b{i}_{j} {2.6 + i % 5 * .3:.1f}s infinite"')
    main_card("rustify.svg", body, "Rustify", c, ["Music app. I work on podcast speed, picking", "many songs, local tags and synced lyrics."], "Rust, pull requests", css)


PATCHES = [
    ("stellarhub", "StellarHub", ["Compare files themselves", "before removing copies"], "#74d3e8", ["   #   ", "   #   ", "  ###  ", "#######", "  ###  ", "   #   ", "   #   "]),
    ("auto-suppress-embeds", "AutoSuppressEmbeds", ["Vencord plugin that hides", "link previews by domain"], "#a9b4ff", ["#######", "#    ##", "#   # #", "#  #  #", "# #   #", "##    #", "#######"]),
    ("normalize-quotes", "NormalizeQuotes", ["Vencord plugin for plain", "ASCII quotes and dashes"], "#9adf9a", ["       ", " ## ## ", " ## ## ", " ## ## ", " #  #  ", "       ", "       "]),
]


def patches():
    for file, name, lines, color, icon in PATCHES:
        body = bitmap(icon, 29, 31, 7, 2.7, {"#": color}, OFF)
        body += f'<text class="s" x="85" y="58" font-size="16.5" font-weight="700" fill="{TEXT}">{name}</text>'
        for k, line in enumerate(lines):
            body += f'<text class="s" x="26" y="{109+k*21}" font-size="15.5" fill="{SOFT}">{line}</text>'
        save(file + ".svg", 272, 152, f"{name}. {' '.join(lines)}", body, "", name + "".join(lines))


# --- stack ---------------------------------------------------------------------
# Logos from Simple Icons (CC0), Java and VS Code from its older versions, sampled into dots of three sizes in stack.json.
STACK = [
    ("typescript", "TypeScript", "#5aa2f0"), ("javascript", "JavaScript", "#f5da4c"), ("openjdk", "Java", "#ff9d5c"), ("cplusplus", "C++", "#6fa8e8"),
    ("rust", "Rust", "#f0784a"), ("python", "Python", "#ffd35c"), ("nodedotjs", "Node.js", "#7cc56a"), ("react", "React", "#6fdcf5"),
    ("webpack", "Webpack", "#8fd0f7"), ("androidstudio", "Android Studio", "#6fe3a0"), ("git", "Git", "#ff7a59"), ("github", "GitHub", "#fff0d6"),
    ("linux", "Linux", "#ffcf4d"), ("docker", "Docker", "#58acf5"), ("visualstudiocode", "VS Code", "#58b0f0"), ("pnpm", "pnpm", "#ffb84d"),
]


def stack():
    logos = json.loads((OUT / "stack.json").read_text())
    body, p, cell = "", 3, 99
    for n, (key, name, color) in enumerate(STACK):
        x0, y0 = 22 + n % 8 * cell, 26 + n // 8 * 122
        left, top = x0 + (cell - 21 * p) / 2, y0
        body += f'<g class="l" style="animation-delay:{n*.07:.2f}s" stroke="{color}" stroke-linecap="round">'
        for size, width in (("1", 1.3), ("2", 2), ("3", 2.7)):
            d = "".join(f"M{left+i*p:g} {top+j*p}h0" for j, row in enumerate(logos[key]) for i, c in enumerate(row) if c == size)
            body += f'<path stroke-width="{width}" d="{d}"/>'
        body += f'</g><text class="s" x="{x0+cell/2}" y="{y0+88}" text-anchor="middle" font-size="13" fill="{SOFT}">{name}</text>'
    names = [name for _, name, _ in STACK]
    save("stack.svg", 836, 262, "Stack: " + ", ".join(names), body, "", "".join(names), "@keyframes l{from{opacity:.15}}.l{animation:l .6s ease-out backwards}")


# --- shipped: merged pull requests in other people's projects -------------------
# Data comes from shipped.json, which update_shipped.py writes from the GitHub API.
COLORS = ["#7fb2ff", "#f0784a", "#74d3e8", "#ffb020", "#8fd16a"]


def shipped():
    data = json.loads((OUT / "shipped.json").read_text(encoding="utf-8"))
    total, rows, latest = data["total"], data["by_repo"], data["latest"]
    top = rows[0]["merged"] if rows else 1
    w, h, p, body, css = 836, 230, 9, "", "@keyframes on{from{opacity:.08}}.d{animation:on .5s ease-out backwards}"
    body += f'<text class="s" x="36" y="52" font-size="26" font-weight="700" fill="{TEXT}">Shipped to other projects</text>'
    body += f'<text class="s" x="36" y="122" font-size="72" font-weight="700" fill="{AMBER}">{total}</text>'
    body += f'<text class="s" x="236" y="112" font-size="18" fill="{SOFT}">merged pull requests</text>'
    body += f'<text class="s" x="236" y="136" font-size="18" fill="{SOFT}">in repositories I do not own</text>'
    if latest:
        body += f'<text class="s" x="520" y="80" font-size="14" fill="{SOFT}">Latest merges, {escape(latest[0]["repo"])}</text>'
        numbers = [f"#{pr['number']}" for pr in latest if pr["repo"] == latest[0]["repo"]][:5]
        body += f'<text class="m" x="520" y="108" font-size="16" fill="{TEXT}">' + "   ".join(numbers) + "</text>"
    for r, row in enumerate(rows[:3]):
        y = 166 + r * 22
        color = COLORS[r]
        body += f'<text class="s" x="36" y="{y + 5}" font-size="15" fill="{SOFT}">{escape(row["repo"])}</text>'
        cells = max(1, round(row["merged"] / top * 36))
        body += "".join(f'<circle class="d" style="animation-delay:{r * .3 + i * .02:.2f}s" cx="{160 + i * p}" cy="{y}" r="2.9" fill="{color}"/>' for i in range(cells))
        body += f'<text class="s" x="{160 + 36 * p + 12}" y="{y + 5}" font-size="15" font-weight="700" fill="{TEXT}">{row["merged"]}</text>'
    names = " ".join(row["repo"] for row in rows[:3])
    save("shipped.svg", w, h, f"Shipped to other projects: {total} merged pull requests", body, "", names + "Shipped to other projects merged pull requests in repositories I do not own Latest merges 0123456789", css)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "shipped":
        shipped()
    else:
        header("header.svg", 836, 270, 14, 58, ["CLI tools, an Android app, browser extensions and C++ graphics fixes"], 18)
        header("header-small.svg", 414, 220, 9, 43, ["CLI tools, an Android app,", "browser extensions and C++ graphics fixes"], 17)
        pocketbridge(), rutube(), tools(), moderncore(), rustify(), patches(), stack()
        shipped()
