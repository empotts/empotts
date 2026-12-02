"""Draw contribution stats as a retro window (light + dark).

Usage: GH_TOKEN=... python3 assets/stats.py assets [login]
Runs daily from .github/workflows/stats.yml.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

from make import MONO, THEMES, dither, window

OUT = sys.argv[1]
LOGIN = sys.argv[2] if len(sys.argv) > 2 else "empotts"
FIRST_YEAR = 2024


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]


def fetch():
    cal = gql("""query($login:String!){user(login:$login){contributionsCollection{
        contributionYears
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",
              login=LOGIN)["user"]["contributionsCollection"]
    years = {}
    for y in sorted(y for y in cal["contributionYears"] if y >= FIRST_YEAR):
        c = gql("""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
            contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions}}}}""",
                login=LOGIN, **{"from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"})
        years[y] = c["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    days = [(d["date"], d["contributionCount"])
            for w in cal["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return cal["contributionCalendar"]["totalContributions"], cal["contributionCalendar"]["weeks"], days, years


def streaks(days):
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today not done yet; don't break the streak
        i -= 1
    while i >= 0 and counts[i]:
        cur += 1
        i -= 1
    return cur, longest


def busiest_weekday(days):
    tot = [0] * 7
    for d, c in days:
        tot[dt.date.fromisoformat(d).weekday()] += c
    return ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"][tot.index(max(tot))]


def render(t, total, weeks, days, years):
    W, H = 1200, 400
    x0, y0, ww, wh = 3, 3, W - 14, H - 14
    cur, longest = streaks(days)
    best_day = max(days, key=lambda d: d[1])
    stats = [(f"{total:,}", "contributions, last 12 months"),
             (f"{cur}d", "current streak"),
             (f"{longest}d", "longest streak"),
             (busiest_weekday(days), f"busiest day · best: {best_day[1]} on {dt.date.fromisoformat(best_day[0]).strftime('%b %-d')}")]
    tiles, sx = [], x0 + 32
    for big, small in stats:
        tiles.append(f'<text x="{sx}" y="{y0+80}" font-family="{MONO}" font-size="30" font-weight="700" fill="{t["fg"]}">{big}</text>'
                     f'<text x="{sx}" y="{y0+102}" font-family="{MONO}" font-size="13" fill="{t["accent"]}">{small}</text>')
        sx += 280 if big != stats[-1][0] else 0

    # weekly bars, last 12 months
    cx, cy, cw, ch = x0 + 32, y0 + 140, 780, 190
    wk = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    peak = max(wk) or 1
    bw = cw / len(wk)
    bars, labels, last_month = [], [], None
    for i, (w, n) in enumerate(zip(weeks, wk)):
        h = 0 if n == 0 else max(6, round(n / peak * ch / 3) * 3)
        bx = cx + i * bw
        if h:
            bars.append(f'<rect x="{bx:.1f}" y="{cy+ch-h}" width="{bw-3:.1f}" height="{h}" fill="url(#bar)"/>'
                        f'<rect x="{bx:.1f}" y="{cy+ch-h}" width="{bw-3:.1f}" height="3" fill="{t["fg"]}"/>')
        m = w["contributionDays"][0]["date"][:7]
        if m != last_month and i < len(weeks) - 2:
            if last_month is not None:
                labels.append(f'<text x="{bx:.1f}" y="{cy+ch+20}" font-family="{MONO}" font-size="12" fill="{t["fg"]}">'
                              f'{dt.date.fromisoformat(m + "-01").strftime("%b")}</text>')
            last_month = m
    axis = (f'<line x1="{cx}" y1="{cy+ch+1.5}" x2="{cx+cw}" y2="{cy+ch+1.5}" stroke="{t["fg"]}" stroke-width="3"/>'
            f'<text x="{cx}" y="{cy-8}" font-family="{MONO}" font-size="13" fill="{t["fg"]}">contributions per week · peak {peak}</text>')

    # all-time yearly totals
    px, pw = cx + cw + 40, x0 + ww - (cx + cw + 40) - 28
    ys = sorted(years.items())[-7:]
    ymax = max(v for _, v in ys) or 1
    rows = [f'<text x="{px}" y="{cy-8}" font-family="{MONO}" font-size="13" fill="{t["fg"]}">by year · {sum(years.values()):,} since {FIRST_YEAR}</text>']
    rh = min(28, (ch + 10) // max(len(ys), 1))
    for i, (y, v) in enumerate(ys):
        ry = cy + 6 + i * rh
        bl = max(3, round(v / ymax * (pw - 110) / 3) * 3)
        rows.append(f'<text x="{px}" y="{ry+13}" font-family="{MONO}" font-size="13" fill="{t["fg"]}">{y}</text>'
                    f'<rect x="{px+46}" y="{ry+2}" width="{bl}" height="14" fill="url(#yr)"/>'
                    f'<rect x="{px+46+bl-3}" y="{ry+2}" width="3" height="14" fill="{t["fg"]}"/>'
                    f'<text x="{px+54+bl}" y="{ry+13}" font-family="{MONO}" font-size="12" fill="{t["accent"]}">{v:,}</text>')

    stamp = (f'<text x="{x0+ww-24}" y="{y0+wh-14}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{t["fg"]}" opacity=".6">'
             f'updated {dt.date.today().isoformat()}</text>')
    body = "".join(tiles) + axis + "".join(bars) + "".join(labels) + "".join(rows) + stamp
    defs = dither("bar", 9, t["accent"]) + dither("yr", 10, t["sun"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges" role="img" aria-label="GitHub stats: {total} contributions in the last 12 months, current streak {cur} days, longest streak {longest} days.">
  <defs>{defs}</defs>
  {window(x0, y0, ww, wh, f"stats.exe — {LOGIN}", t, body)}
</svg>'''


if __name__ == "__main__":
    data = fetch()
    for name, t in THEMES.items():
        with open(os.path.join(OUT, f"stats-{name}.svg"), "w") as f:
            f.write(render(t, *data))
    print("ok", data[0], data[3])
