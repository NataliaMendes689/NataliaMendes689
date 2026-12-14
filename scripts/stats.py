"""Renders the profile stat cards (streak, totals, top languages) as static SVGs.

Reads public data from the GitHub GraphQL API with the token in GITHUB_TOKEN and
writes streak.svg, stats.svg and langs.svg into the output directory given as argv[1].
Only the standard library is used so the workflow needs no dependencies.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

USER = "NataliaMendes689"
BG, BORDER, TITLE, ACCENT, TEXT, MUTED = "#0f0d1a", "#2a2540", "#b794f6", "#6ee7b7", "#e6e1f5", "#8f88a8"
PALETTE = ["#b794f6", "#6ee7b7", "#7aa2f7", "#f0abfc", "#fbbf24", "#5eead4", "#c4b5fd", "#94a3b8"]
FONT = "font-family='Segoe UI, Ubuntu, Helvetica, sans-serif'"


def graphql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def contribution_history(created):
    """Per-year contribution totals and every calendar day since the account was created, oldest first."""
    years, days, start = [], [], dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
    today = dt.datetime.now(dt.timezone.utc)
    while start < today:
        end = min(start + dt.timedelta(days=365), today)
        data = graphql(
            "query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){"
            "totalCommitContributions totalPullRequestContributions totalIssueContributions "
            "contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}",
            u=USER, f=start.isoformat(), t=end.isoformat(),
        )["user"]["contributionsCollection"]
        for week in data["contributionCalendar"]["weeks"]:
            days += [(d["date"], d["contributionCount"]) for d in week["contributionDays"]]
        years.append(data)
        start = end
    return years, sorted(set(days))


def streaks(days):
    """Longest and current streaks; today without contributions does not break the current one."""
    longest = best_start = best_end = run = 0
    run_start = None
    for date, count in days:
        if count:
            run_start = run_start or date
            run += 1
            if run > longest:
                longest, best_start, best_end = run, run_start, date
        else:
            run, run_start = 0, None
    current = 0
    for i, (_, count) in enumerate(reversed(days)):
        if count:
            current += 1
        elif i:
            break
    return longest, best_start, best_end, current


def fmt(date):
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    d = dt.date.fromisoformat(date)
    return f"{months[d.month - 1]} {d.day}, {d.year}"


def card(width, height, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}' {FONT}>"
            f"<rect x='0.5' y='0.5' rx='6' width='{width - 1}' height='{height - 1}' fill='{BG}' stroke='{BORDER}'/>{body}</svg>")


def streak_svg(total, first_day, longest, best_start, best_end, current, today, width=495):
    c1, c2, c3 = width / 6, width / 2, 5 * width / 6
    def column(x, value, label, sub, color):
        return (f"<text x='{x}' y='92' text-anchor='middle' fill='{color}' font-size='28' font-weight='700'>{value}</text>"
                f"<text x='{x}' y='124' text-anchor='middle' fill='{color}' font-size='14'>{label}</text>"
                f"<text x='{x}' y='150' text-anchor='middle' fill='{MUTED}' font-size='12'>{sub}</text>")
    ring = (f"<circle cx='{c2:.0f}' cy='72' r='40' fill='none' stroke='{TITLE}' stroke-width='5'/>"
            f"<text x='{c2:.0f}' y='83' text-anchor='middle' fill='{ACCENT}' font-size='28' font-weight='700'>{current}</text>"
            f"<text x='{c2:.0f}' y='138' text-anchor='middle' fill='{ACCENT}' font-size='14' font-weight='700'>Current Streak</text>"
            f"<text x='{c2:.0f}' y='160' text-anchor='middle' fill='{MUTED}' font-size='12'>{fmt(today)}</text>")
    best = f"{fmt(best_start)} - {fmt(best_end)}" if longest else "-"
    lines = f"<line x1='{width/3:.0f}' y1='30' x2='{width/3:.0f}' y2='165' stroke='{BORDER}'/><line x1='{2*width/3:.0f}' y1='30' x2='{2*width/3:.0f}' y2='165' stroke='{BORDER}'/>"
    return card(width, 195, column(c1, total, "Total Contributions", f"{fmt(first_day)} - Present", TITLE)
                + ring + column(c3, longest, "Longest Streak", best, TITLE).replace(f"font-size='12'>{best}", f"font-size='10.5'>{best}") + lines)


def stats_svg(rows, repos):
    body = f"<text x='25' y='35' fill='{TITLE}' font-size='18' font-weight='600'>Natalia Mendes' GitHub Stats</text>"
    for i, (label, value) in enumerate(rows):
        y = 75 + i * 25
        body += (f"<text x='25' y='{y}' fill='{TEXT}' font-size='14' font-weight='600'>{escape(label)}:</text>"
                 f"<text x='230' y='{y}' fill='{TEXT}' font-size='14' font-weight='600'>{value}</text>")
    body += (f"<circle cx='395' cy='112' r='40' fill='none' stroke='{BORDER}' stroke-width='6'/>"
             f"<circle cx='395' cy='112' r='40' fill='none' stroke='{TITLE}' stroke-width='6' stroke-dasharray='180 252' transform='rotate(-90 395 112)'/>"
             f"<text x='395' y='118' text-anchor='middle' fill='{TEXT}' font-size='20' font-weight='700'>{repos}</text>"
             f"<text x='395' y='172' text-anchor='middle' fill='{MUTED}' font-size='12'>public repos</text>")
    return card(495, 195, body)


def langs_svg(langs):
    """Donut of language share; colours come from the banner palette, not GitHub's linguist colours."""
    import math
    total = sum(size for _, size, _ in langs) or 1
    body = f"<text x='25' y='35' fill='{TITLE}' font-size='18' font-weight='600'>Most Used Languages</text>"
    cx, cy, r, sw = 82, 115, 46, 16
    circ, offset = 2 * math.pi * r, 0.0
    for i, (name, size, _) in enumerate(langs):
        seg = circ * size / total
        body += (f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='{PALETTE[i % len(PALETTE)]}' stroke-width='{sw}' "
                 f"stroke-dasharray='{max(seg - 2, 0.1):.2f} {circ:.2f}' stroke-dashoffset='{-offset:.2f}' transform='rotate(-90 {cx} {cy})'/>")
        offset += seg
    for i, (name, size, _) in enumerate(langs):
        y = 66 + i * 16
        body += (f"<circle cx='165' cy='{y - 4}' r='4.5' fill='{PALETTE[i % len(PALETTE)]}'/>"
                 f"<text x='176' y='{y}' fill='{TEXT}' font-size='12'>{escape(name)}</text>"
                 f"<text x='280' y='{y}' text-anchor='end' fill='{MUTED}' font-size='11'>{100 * size / total:.1f}%</text>")
    return card(300, 195, body)


def nest(svg, x, y):
    """Places a standalone card inside the overview by turning its root <svg> into a positioned child."""
    return svg.replace("<svg ", f"<svg x='{x}' y='{y}' ", 1)


def main(out):
    profile = graphql(
        "query($u:String!){user(login:$u){createdAt repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){"
        "totalCount nodes{stargazerCount languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}"
        "contributionsCollection{totalRepositoriesWithContributedCommits}}}", u=USER)["user"]
    years, days = contribution_history(profile["createdAt"])
    longest, best_start, best_end, current = streaks(days)
    first_day = next((d for d, c in days if c), days[0][0])
    sizes = {}
    for repo in profile["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            prev = sizes.get(name, (0, edge["node"]["color"] or MUTED))
            sizes[name] = (prev[0] + edge["size"], prev[1])
    langs = sorted(((n, s, c) for n, (s, c) in sizes.items()), key=lambda t: -t[1])[:8]
    rows = [
        ("Total Stars Earned", sum(r["stargazerCount"] for r in profile["repositories"]["nodes"])),
        ("Total Commits", sum(y["totalCommitContributions"] for y in years)),
        ("Total PRs", sum(y["totalPullRequestContributions"] for y in years)),
        ("Total Issues", sum(y["totalIssueContributions"] for y in years)),
        ("Contributed to (last year)", profile["contributionsCollection"]["totalRepositoriesWithContributedCommits"]),
    ]
    os.makedirs(out, exist_ok=True)
    files = {
        "streak.svg": streak_svg(sum(c for _, c in days), first_day, longest, best_start, best_end, current, days[-1][0]),
        "stats.svg": stats_svg(rows, profile["repositories"]["totalCount"]),
        "langs.svg": langs_svg(langs),
    }
    # One combined image keeps the three cards aligned on a single grid: stats + languages on top, streak spanning below.
    streak_wide = streak_svg(sum(c for _, c in days), first_day, longest, best_start, best_end, current, days[-1][0], width=805)
    files["overview.svg"] = (f"<svg xmlns='http://www.w3.org/2000/svg' width='805' height='400' viewBox='0 0 805 400'>"
                             f"{nest(files['stats.svg'], 0, 0)}{nest(files['langs.svg'], 505, 0)}{nest(streak_wide, 0, 205)}</svg>")
    for name, svg in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(svg)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output")
