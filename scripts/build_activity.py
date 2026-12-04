#!/usr/bin/env python3
"""Build the activity card (dark & light): contribution figures + the last year's calendar.

Data comes from the contribution calendar, the same numbers as the profile page
(private contributions included while "Include private contributions on my profile"
is on). With a token (STATS_TOKEN or GITHUB_TOKEN) it uses the GraphQL API; without
one, or if the API fails, it reads the public calendar pages.

    python3 scripts/build_activity.py --user anhdenday --out dist

The workflow .github/workflows/profile-cards.yml runs this and publishes dist/ to the
`output` branch.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

from brand import MONO, SANS, THEMES, W, esc, fetch, svg

API = "https://api.github.com"


# ---- data --------------------------------------------------------------------------

def graphql(token, query, variables):
    req = urllib.request.Request(
        f"{API}/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "anhdenday-profile-build"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read().decode())
    if out.get("errors"):
        raise RuntimeError(f"GraphQL: {out['errors']}")
    return out["data"]


def days_from_graphql(user, token, now):
    created = graphql(token, "query($l:String!){user(login:$l){createdAt}}", {"l": user})["user"]["createdAt"]
    fields = []
    for year in range(int(created[:4]), now.year + 1):
        end = f"{year}-12-31T23:59:59Z" if year < now.year else now.strftime("%Y-%m-%dT%H:%M:%SZ")
        fields.append(
            f'y{year}: contributionsCollection(from: "{year}-01-01T00:00:00Z", to: "{end}") '
            "{ contributionCalendar { weeks { contributionDays { date contributionCount } } } }"
        )
    data = graphql(token, "query($l:String!){user(login:$l){" + " ".join(fields) + "}}", {"l": user})["user"]
    days = {}
    for coll in data.values():
        for week in coll["contributionCalendar"]["weeks"]:
            for day in week["contributionDays"]:
                days[day["date"]] = day["contributionCount"]
    return created[:10], days


def days_from_html(user, now):
    created = json.loads(fetch(f"{API}/users/{user}"))["created_at"]
    days = {}
    for year in range(int(created[:4]), now.year + 1):
        html = fetch(f"https://github.com/users/{user}/contributions?from={year}-01-01&to={year}-12-31")
        cell_ids = re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"', html)
        tips = dict(re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html))
        if not cell_ids:
            raise RuntimeError(f"calendar markup not recognised for {year}")
        for date, cell in cell_ids:
            m = re.match(r"([\d,]+) contributions?", tips.get(cell, ""))
            days[date] = int(m.group(1).replace(",", "")) if m else 0
    return created[:10], days


def load(user, now, source):
    token = os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if source in ("auto", "graphql") and token:
        try:
            created, days = days_from_graphql(user, token, now)
            return created, days, "graphql"
        except Exception as e:  # fall back to the public pages
            if source == "graphql":
                raise
            print(f"::warning::GraphQL failed, reading the public calendar instead: {e}", file=sys.stderr)
    created, days = days_from_html(user, now)
    return created, days, "html"


# ---- figures -----------------------------------------------------------------------

def figures(days, created, today):
    parsed = {dt.date.fromisoformat(k): v for k, v in days.items() if k <= today.isoformat()}
    year_start = today - dt.timedelta(days=364)
    window = {d: parsed.get(d, 0) for d in (year_start + dt.timedelta(days=i) for i in range(365))}

    # Longest run of consecutive days with contributions; a missing date breaks the run.
    longest, run, run_start, prev, best = 0, 0, None, None, (None, None)
    for d in sorted(k for k, v in parsed.items() if v > 0):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        run_start = d if run == 1 else run_start
        if run > longest:
            longest, best = run, (run_start, d)
        prev = d

    return {
        "last_year": sum(window.values()),
        "total": sum(parsed.values()),
        "active": sum(1 for v in window.values() if v > 0),
        "longest": longest,
        "longest_range": best,
        "since": created[:4],
        "window": window,
        "year_start": year_start,
    }


def levels(window):
    """GitHub-style levels: quartiles of the non-zero days in the window."""
    nonzero = sorted(v for v in window.values() if v > 0)
    if not nonzero:
        return lambda v: 0
    q = [nonzero[min(len(nonzero) - 1, int(len(nonzero) * p))] for p in (0.25, 0.5, 0.75)]
    return lambda v: 0 if v <= 0 else 1 if v <= q[0] else 2 if v <= q[1] else 3 if v <= q[2] else 4


# ---- card --------------------------------------------------------------------------

def fmt_date(d):
    return f"{d:%b} {d.day}, {d.year}"


def build_card(theme, f, today):
    t = THEMES[theme]
    pad, H = 24, 286
    out = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>']

    # Hero figure: the one number the card leads with.
    out.append(
        f'<text x="{pad - 2}" y="72" font-family="{SANS}" font-size="48" font-weight="700" letter-spacing="-1.2" fill="{t["text"]}">{f["last_year"]:,}</text>'
        f'<text x="{pad}" y="98" font-family="{SANS}" font-size="13" fill="{t["muted"]}">contributions in the last year</text>'
    )
    start, end = f["longest_range"]
    tiles = [
        (f'{f["total"]:,}', f'total since {f["since"]}'),
        (f'{f["active"]}', "active days in 12 months"),
        (f'{f["longest"]} days', "longest streak"),
    ]
    tile_w, x0 = 180, W - pad - 3 * 180
    for k, (value, label) in enumerate(tiles):
        x = x0 + k * tile_w + 20
        out.append(
            f'<line x1="{x - 20 + 0.5}" y1="40" x2="{x - 20 + 0.5}" y2="98" stroke="{t["border"]}"/>'
            f'<text x="{x}" y="66" font-family="{SANS}" font-size="24" font-weight="600" fill="{t["text"]}">{esc(value)}</text>'
            f'<text x="{x}" y="90" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">{esc(label)}</text>'
        )

    # Calendar: one column per week (Sunday first), cells only for days in the window.
    cell, step, gx, gy = 12, 15, pad + 30, 142
    level = levels(f["window"])
    first_sunday = f["year_start"] - dt.timedelta(days=(f["year_start"].weekday() + 1) % 7)
    cells, months, last_label_x = [], [], -100
    for d, v in f["window"].items():
        col, row = (d - first_sunday).days // 7, (d.weekday() + 1) % 7
        x, y = gx + col * step, gy + row * step
        cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{t["heat"][level(v)]}"/>')
        if d.day <= 7 and row == 0 and x - last_label_x >= 36:
            months.append(f'<text x="{x}" y="{gy - 9}" font-family="{SANS}" font-size="11" fill="{t["muted"]}">{d:%b}</text>')
            last_label_x = x
    weekdays = "".join(
        f'<text x="{pad}" y="{gy + r * step + 10}" font-family="{MONO}" font-size="10" fill="{t["subtle"]}">{name}</text>'
        for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    out += months + cells + [weekdays]

    # Footer: provenance on the left, scale legend on the right.
    fy = gy + 7 * step + 25
    out.append(
        f'<text x="{pad}" y="{fy}" font-family="{SANS}" font-size="11.5" fill="{t["subtle"]}">'
        f'Includes contributions to private repositories  ·  Updated {fmt_date(today)}</text>'
    )
    lx = W - pad - 5 * step - 34
    out.append(f'<text x="{lx - 8}" y="{fy}" text-anchor="end" font-family="{SANS}" font-size="11" fill="{t["muted"]}">Less</text>')
    for i in range(5):
        out.append(f'<rect x="{lx + i * step}" y="{fy - 10}" width="{cell}" height="{cell}" rx="2.5" fill="{t["heat"][i]}"/>')
    out.append(f'<text x="{lx + 5 * step + 5}" y="{fy}" font-family="{SANS}" font-size="11" fill="{t["muted"]}">More</text>')

    title = (
        f'Activity: {f["last_year"]:,} contributions in the last year, {f["total"]:,} in total since {f["since"]}, '
        f'{f["active"]} active days in the last 12 months, longest streak {f["longest"]} days'
        + (f" ({fmt_date(start)} to {fmt_date(end)})" if start else "")
        + f". Updated {fmt_date(today)}."
    )
    return svg(W, H, title, "\n".join(out))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "anhdenday"))
    p.add_argument("--out", default="dist")
    p.add_argument("--source", choices=("auto", "graphql", "html"), default="auto")
    args = p.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    created, days, source = load(args.user, now, args.source)
    f = figures(days, created, now.date())
    if f["total"] == 0:
        sys.exit("No contributions found: refusing to publish an empty card.")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (out / f"activity-{theme}.svg").write_text(build_card(theme, f, now.date()))
    print(
        f"[{source}] last year {f['last_year']:,} · total {f['total']:,} since {f['since']} · "
        f"active {f['active']} · longest {f['longest']} -> {out}/activity-{{dark,light}}.svg"
    )


if __name__ == "__main__":
    main()
