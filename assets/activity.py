"""Draws activity.svg and its light twin from the public GitHub activity. A workflow runs it every day.

Usage: GITHUB_TOKEN=... python activity.py LOGIN. Needs nothing but Python.
"""
import base64, json, os, re, sys, urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
INK, EDGE, TEXT, SOFT, AMBER = "#15120d", "#332b1f", "#fff0d6", "#b9a88c", "#ffb020"
# From a quiet day to a busy one.
LEVELS = [(0, "#2b241a", 5), (1, "#6b4a12", 6), (5, "#a87217", 7), (15, AMBER, 8), (40, "#ffe0a0", 8.5)]
LIGHT = {
    INK: "#fffaf0", EDGE: "#e6dac3", TEXT: "#2a2114", SOFT: "#6b5d45",
    "#2b241a": "#efe5d2", "#6b4a12": "#f0cf8a", "#a87217": "#e0a030", AMBER: "#b06a00", "#ffe0a0": "#6e3f00",
}
WEEKS, PITCH, X, Y, W, H = 22, 21, 40, 62, 836, 236

QUERY = """query($login: String!, $merged: String!) {
  user(login: $login) { contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { date weekday contributionCount } } } } }
  search(query: $merged, type: ISSUE) { issueCount }
}"""


def fetch(login):
    body = json.dumps({"query": QUERY, "variables": {"login": login, "merged": f"author:{login} is:pr is:merged is:public"}})
    request = urllib.request.Request("https://api.github.com/graphql", body.encode(), {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit(f"GitHub answered: {answer['errors']}")
    return answer["data"]


def draw(data):
    calendar = data["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"][-WEEKS:]
    days = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    out, month, last_label = "", None, -9
    for i, week in enumerate(weeks):
        x = X + i * PITCH
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        # A month is named over its first whole week, if the name before leaves room.
        if first.month != month:
            if month is not None and i - last_label > 2 and i < WEEKS - 1:
                out += f'<text x="{x-6}" y="36" font-size="13" fill="{SOFT}">{first:%b}</text>'
                last_label = i
            month = first.month
        out += f'<g class="c" style="animation-delay:{i*.05:.2f}s">'
        for d in week["contributionDays"]:
            color, r = next((c, r) for least, c, r in reversed(LEVELS) if d["contributionCount"] >= least)
            cy = Y + d["weekday"] * PITCH
            if d is days[-1]:
                # Today: a solid dot with a ring that keeps pulsing outward.
                out += f'<circle class="now" cx="{x}" cy="{cy}" r="{r}" fill="{color}"/><circle class="ring" cx="{x}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="1.5"/>'
            else:
                out += f'<circle cx="{x}" cy="{cy}" r="{r}" fill="{color}"/>'
        out += "</g>"
    active = sum(d["contributionCount"] > 0 for d in days)
    figures = [(calendar["totalContributions"], "contributions in a year"), (data["search"]["issueCount"], "merged pull requests"), (active, "active days")]
    for k, (number, label) in enumerate(figures):
        y = 66 + k * 62
        out += f'<text x="556" y="{y}" font-size="34" font-weight="700" fill="{AMBER if k == 0 else TEXT}">{number:,}</text><text x="556" y="{y+21}" font-size="15" fill="{SOFT}">{label}</text>'
    title = "Activity: " + ", ".join(f"{n:,} {label}" for n, label in figures)
    font = base64.b64encode((HERE / "onest.woff2").read_bytes()).decode()
    css = (
        f"@font-face{{font-family:S;font-weight:100 900;src:url(data:font/woff2;base64,{font})}}text{{font-family:S,sans-serif}}"
        "@keyframes in{from{opacity:.15}}@keyframes wave{0%,100%{opacity:1}50%{opacity:.4}}"
        ".c{animation:in .5s ease-out backwards,wave 5s ease-in-out infinite}"
        "@keyframes ring{0%{transform:scale(1);opacity:.9}100%{transform:scale(3);opacity:0}}"
        ".ring{transform-box:fill-box;transform-origin:center;animation:ring 2.2s ease-out infinite}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{title}"><style>{css}</style>'
        f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{INK}" stroke="{EDGE}"/>{out}</svg>\n'
    )


if __name__ == "__main__":
    svg = draw(fetch(sys.argv[1]))
    (HERE / "activity.svg").write_text(svg)
    (HERE / "activity-light.svg").write_text(re.sub(r"#[0-9a-f]{6}\b", lambda m: LIGHT[m[0]], svg))
