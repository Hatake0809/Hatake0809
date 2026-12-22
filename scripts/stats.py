"""Draws assets/stats.svg and assets/stats-narrow.svg from public GitHub data."""
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path

USER = "Hatake0809"
API = "https://api.github.com"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = 'font-family="Segoe UI,Helvetica,Arial,sans-serif"'
COLORS = ["#ff9a4d", "#ffd166", "#c5b5ff", "#7cc4ee", "#f09ab5", "#92929e"]


def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(API + path, headers=headers), timeout=30) as r:
        return json.load(r)


def text(x, y, size, value, color="#fff", weight=400):
    return f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" fill="{color}">{value}</text>'


def collect():
    repos = [r for r in get(f"/users/{USER}/repos?type=owner&per_page=100") if not r["fork"] and r["name"] != USER]
    sizes = Counter()
    for repo in repos:
        langs = get(f"/repos/{USER}/{repo['name']}/languages")
        # Flutter generates C++, CMake and Swift files; only the Dart code is hand-written.
        sizes.update({"Dart": langs["Dart"]} if "Dart" in langs else langs)
    total = sum(sizes.values())
    top = [(name, size / total) for name, size in sizes.most_common(5)]
    rest = 1 - sum(share for _, share in top)
    return len(repos), top + ([("Other", rest)] if rest > 0.0005 else [])


def draw(count, shares, since, narrow):
    width, height = (420, 340) if narrow else (850, 190)
    pad = 24 if narrow else 36
    left = pad if narrow else 330
    bar, bar_y = width - left - pad, 184 if narrow else 66
    second = 220 if narrow else 180
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub stats">',
           f'<rect width="{width}" height="{height}" rx="12" fill="#2b2b33"/>',
           text(pad, 82, 44, count, weight=700), text(pad, 110, 15, "public repositories", "#c9c9d1"),
           text(second, 82, 44, since, weight=700), text(second, 110, 15, "on GitHub since", "#c9c9d1"),
           text(left, bar_y - 18, 15, "Languages by code size", "#c9c9d1"),
           f'<clipPath id="r"><rect x="{left}" y="{bar_y}" width="{bar}" height="16" rx="8"/></clipPath><g clip-path="url(#r)">']
    x = left
    for (_, share), color in zip(shares, COLORS):
        out.append(f'<rect x="{x:.1f}" y="{bar_y}" width="{share * bar + 0.5:.1f}" height="16" fill="{color}"/>')
        x += share * bar
    out.append("</g>")
    columns = 2 if narrow else 3
    for i, ((name, share), color) in enumerate(zip(shares, COLORS)):
        cx, cy = left + (i % columns) * (bar // columns), bar_y + 50 + (i // columns) * 34
        out += [f'<circle cx="{cx + 6}" cy="{cy - 5}" r="6" fill="{color}"/>', text(cx + 20, cy, 15, f"{name} {share:.1%}")]
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    count, shares = collect()
    since = get(f"/users/{USER}")["created_at"][:4]
    ASSETS.mkdir(exist_ok=True)
    for name, narrow in (("stats.svg", False), ("stats-narrow.svg", True)):
        (ASSETS / name).write_text(draw(count, shares, since, narrow), encoding="utf-8", newline="\n")
    print(count, since, shares)
