"""Draws orbit-stats.svg, the last part of the profile poster, from public GitHub data.

Usage: GITHUB_TOKEN=... python scripts/stats.py [output.svg]
"""
import base64
import json
import math
import os
import sys
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

USER = "Hatake0809"
HERE = Path(__file__).resolve().parent / "orbit"
W, H = 830, 1060
SUN_X, SUN_Y, RX, RY = 415, 400, 338, 150
COLORS = ["#ff8a4a", "#5b9dff", "#b678ff", "#ff6f9d", "#46c4f0", "#a9a3bd"]
QUERY = """query($login: String!, $id: ID!) { user(login: $login) { createdAt
  contributionsCollection { contributionCalendar { totalContributions
    weeks { contributionDays { date contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) { nodes { name
    languages(first: 20) { edges { size node { name } } }
    defaultBranchRef { target { ... on Commit { history(author: {id: $id}) { totalCount } } } } } } } }"""


def ask(query, **variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    return answer["data"]["user"]


def collect():
    user_id = ask("query($login: String!) { user(login: $login) { id } }", login=USER)["id"]
    user = ask(QUERY, login=USER, id=user_id)
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [(date.fromisoformat(d["date"]), d["contributionCount"]) for w in calendar["weeks"] for d in w["contributionDays"]]
    commits, sizes, count = 0, Counter(), 0
    for repo in user["repositories"]["nodes"]:
        if repo["defaultBranchRef"]:
            commits += repo["defaultBranchRef"]["target"]["history"]["totalCount"]
        if repo["name"] == USER:
            continue
        count += 1
        sizes.update({e["node"]["name"]: e["size"] for e in repo["languages"]["edges"]})
    total = sum(sizes.values()) or 1
    top = [(name, size / total) for name, size in sizes.most_common(5)]
    rest = 1 - sum(share for _, share in top)
    return {"days": days, "contributions": calendar["totalContributions"], "commits": commits, "repos": count,
            "since": user["createdAt"][:4], "languages": top + ([("Other", rest)] if rest > 0.0005 else [])}


def data_uri(name, kind):
    return f"data:{kind};base64," + base64.b64encode((HERE / name).read_bytes()).decode()


def text(x, y, value, css, extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{css}"{extra}>{escape(str(value))}</text>'


def place(day, today, grow=0):
    """One lap is one year. Today sits at the front, closest to the viewer."""
    angle = math.radians(90 - 360 * (today - day).days / 365)
    return SUN_X + (RX + grow) * math.cos(angle), SUN_Y + (RY + grow * 0.85) * math.sin(angle), math.sin(angle)


def draw(data):
    days = data["days"][-365:]
    today = days[-1][0]
    active = [d for d in days if d[1]]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub stats">',
           f'<style>@font-face{{font-family:U;font-weight:200 600;src:url({data_uri("unbounded-latin.woff2", "font/woff2")})}}'
           f'@font-face{{font-family:G;font-weight:200 600;src:url({data_uri("geologica-latin.woff2", "font/woff2")})}}'
           'text{fill:#fff;font-family:G,"Segoe UI",sans-serif}.t{font:300 34px U,"Segoe UI",sans-serif;letter-spacing:-1px}'
           '.p{font-size:18px;fill:#d9ceef}.m{font-size:17px;fill:#c3b4e2;text-anchor:middle}.n{font:300 42px U,"Segoe UI",sans-serif;letter-spacing:-1.5px;text-anchor:middle}'
           '.l{font-size:18px;font-weight:500;text-anchor:middle}.c{text-anchor:middle}'
           '.f{animation:f 5s ease-in-out infinite}@keyframes f{50%{opacity:.6}}@media(prefers-reduced-motion:reduce){.f{animation:none}}</style><defs>',
           '<linearGradient id="b" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#ffd9a8"/><stop offset="1" stop-color="#ff9a4d" stop-opacity=".15"/></linearGradient>'
           '<radialGradient id="g"><stop stop-color="#fff"/><stop offset=".22" stop-color="#ffd9a0"/><stop offset=".5" stop-color="#ff8a3c" stop-opacity=".45"/><stop offset="1" stop-color="#ff6a2c" stop-opacity="0"/></radialGradient>'
           '<radialGradient id="v"><stop stop-color="#fff"/><stop offset=".25" stop-color="#d3b0ff"/><stop offset="1" stop-color="#8a4bff" stop-opacity="0"/></radialGradient>'
           '<clipPath id="k"><circle cx="100" cy="100" r="99"/></clipPath>'
           f'<image id="o" width="200" height="200" clip-path="url(#k)" href="{data_uri("moon.webp", "image/webp")}"/>']
    for i, color in enumerate(COLORS):
        r, g, b = (int(color[j:j + 2], 16) / 255 * 1.35 for j in (1, 3, 5))
        out.append(f'<filter id="c{i}" color-interpolation-filters="sRGB"><feColorMatrix values="{r:.2f} 0 0 0 .02 {g:.2f} 0 0 0 .01 {b:.2f} 0 0 0 .05 0 0 0 1 0"/></filter>')
    out += ["</defs>", f'<image width="{W}" height="{H}" href="{data_uri("space.webp", "image/webp")}"/>',
            text(44, 78, "A year in orbit", "t"),
            text(44, 112, "One lap around the sun is one year. Every flare is a day I shipped something.", "p"),
            f'<ellipse cx="{SUN_X}" cy="{SUN_Y}" rx="{RX}" ry="{RY}" fill="none" stroke="#b98bff" stroke-opacity=".35"/>']
    for day, amount in days:
        x, y, near = place(day, today)
        if not amount:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1.5 + 0.6 * near:.2f}" fill="#cdb8f5" opacity="{0.62 + 0.3 * near:.2f}"/>')
        if day.day == 1 and 14 < (today - day).days < 352:
            mx, my, _ = place(day, today, 32 if near > 0 else -30)
            out.append(text(mx, my + 6, day.strftime("%b"), "m"))
    for i, (day, amount) in enumerate(sorted(active, key=lambda d: place(d[0], today)[1])):
        x, y, near = place(day, today)
        size = 1 + 0.18 * near
        top = y - (22 + 20 * math.sqrt(min(amount, 16))) * size
        glow = (9 + 3 * math.sqrt(min(amount, 16))) * size
        out.append(f'<g class="f" style="animation-delay:-{i * 0.7 % 5:.1f}s"><title>{day}: {amount}</title>'
                   f'<path d="M{x - 2.2:.1f} {y:.1f}L{x - .7:.1f} {top:.1f}h1.4L{x + 2.2:.1f} {y:.1f}z" fill="url(#b)"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{7 * size:.1f}" fill="url(#g)"/><circle cx="{x:.1f}" cy="{top:.1f}" r="{glow:.1f}" fill="url(#g)"/></g>')
    path = f"M{SUN_X} {SUN_Y + RY}A{RX} {RY} 0 0 1 {SUN_X} {SUN_Y - RY}A{RX} {RY} 0 0 1 {SUN_X} {SUN_Y + RY}"
    out += [f'<circle r="9" fill="url(#v)"><animateMotion dur="60s" repeatCount="indefinite" path="{path}"/></circle>',
            f'<circle cx="{SUN_X}" cy="{SUN_Y + RY}" r="6" fill="none" stroke="#fff" stroke-width="1.6"/>', text(SUN_X, SUN_Y + RY + 36, "Today", "l")]
    facts = [(data["commits"], "public commits"), (data["contributions"], "contributions, last year"),
             (data["repos"], "public repositories"), (data["since"], "on GitHub since")]
    for i, (value, label) in enumerate(facts):
        x = 118 + i * 198
        out += [text(x, 682, value, "n"), text(x, 713, label, "m")]
    out.append(text(44, 806, "Languages", "t"))
    out.append(text(272, 806, "by code size, public repositories", "p"))
    radii = [max(9, 118 * math.sqrt(share)) for _, share in data["languages"]]
    slots = [max(2 * r, 88) for r in radii]
    gap = (W - 88 - sum(slots)) / max(1, len(slots) - 1)
    if gap < 8:
        scale = (W - 88 - 8 * (len(slots) - 1)) / sum(slots)
        radii, slots, gap = [r * scale for r in radii], [s * scale for s in slots], 8
    x = 44.0
    for i, ((name, share), r, slot) in enumerate(zip(data["languages"], radii, slots)):
        cx = x + slot / 2
        out += [f'<g transform="translate({cx - r:.1f} {906 - r:.1f}) scale({r / 100:.4f})" filter="url(#c{i})"><use href="#o"/></g>',
                text(cx, 1010, name, "l"), text(cx, 1034, f"{share:.0%}" if share >= 0.01 else "<1%", "m")]
        x += slot + gap
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    data = collect()
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "orbit-stats.svg")
    target.write_text(draw(data), encoding="utf-8", newline="\n")
    print({k: v for k, v in data.items() if k != "days"}, f"{target.stat().st_size // 1024} KB")
