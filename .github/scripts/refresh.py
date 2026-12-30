import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
README = ROOT / "README.md"
BADGES = ASSETS / "badges.json"

USER_AGENT = {"User-Agent": "yogitaranwa-profile-badges"}
GITHUB_HOSTS = ("https://api.github.com/", "https://github.com/", "https://raw.githubusercontent.com/")
GH_LOGIN = "yogitaranwa"
CF_HANDLE = "Yogitakumari"

VISITORS_BASE = 775
VISITOR_COUNTER = (
    "https://visitor-badge.laobi.icu/badge?page_id=yogitaranwa.yogitaranwa&query_only=true"
)

CLOC_URL = "https://raw.githubusercontent.com/AlDanial/cloc/v2.12/cloc"
CLOC_EXCLUDE_DIRS = ",".join(
    [
        "vendor", "node_modules", ".venv", "venv", "env", "dist", "build",
        ".next", ".nuxt", "coverage", "__pycache__", "third_party",
        "site-packages", "Pods", ".git", ".idea", ".vscode", ".gradle",
        ".dart_tool",
    ]
)
CLOC_NOT_MATCH = (
    r"(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Pipfile\.lock"
    r"|Cargo\.lock|composer\.lock|Gemfile\.lock|.*\.min\.js|.*\.min\.css)"
)
CLOC_EXCLUDE_LANGS = "JSON,YAML,Markdown,CSV,Text,XML,TOML,INI,SVG"
CLONE_TIMEOUT = 600
COUNT_TIMEOUT = 900

TOP_LANGUAGE_SOURCE = (
    "https://github-profile-summary-cards.vercel.app/api/cards/most-commit-language"
    "?username={user}&theme={theme}"
)
TOP_LANGUAGE_THEMES = {"light": "github", "dark": "github_dark"}
TOP_LANGUAGE_PALETTE = {
    "light": ("#fffdf9", "#e7ddcc", "#382919", "#62584c"),
    "dark": ("#171a20", "#363d49", "#e7ecf3", "#aeb9c9"),
}
SVG_NS = "http://www.w3.org/2000/svg"

CARD_WIDTH = 795
CARD_HEIGHT = 316
CARD_PLOT_LEFT = 74.0
CARD_PLOT_RIGHT = 556.0
CARD_BASELINE = 254.0
CARD_PX_PER_POINT = 0.081
CARD_TOP_LIMIT = 86.0
CARD_GRIDLINES = (1600, 1900)
CARD_TAGS = "greedy, dynamic programming and data structures"
CARD_MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
RANK_NAMES = (
    (2400, "Grandmaster"),
    (2300, "International Master"),
    (2100, "Master"),
    (1900, "Candidate Master"),
    (1600, "Expert"),
    (1400, "Specialist"),
    (1200, "Pupil"),
    (0, "Newcomer"),
)
CARD_PALETTE = {
    "light": {
        "bg": "#fffdf9", "border": "#e7ddcc", "title": "#382919", "sub": "#62584c",
        "grid": "#e0d5c2", "gridlabel": "#9a8b74", "axis": "#e7ddcc", "xlabel": "#9a8b74",
        "line": "#382919", "dot": "#fffdf9", "peak": "#a87c2a", "now": "#2f7a5a", "legend": "#62584c",
    },
    "dark": {
        "bg": "#171a20", "border": "#363d49", "title": "#e7ecf3", "sub": "#aeb9c9",
        "grid": "#2c333d", "gridlabel": "#7d8797", "axis": "#363d49", "xlabel": "#7d8797",
        "line": "#e7ecf3", "dot": "#171a20", "peak": "#e0b063", "now": "#63c39a", "legend": "#aeb9c9",
    },
}

GITHUB_ICON = (
    "PHN2ZyBmaWxsPSJ3aGl0ZSIgcm9sZT0iaW1nIiB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PHRpdGxlPkdpdEh1YjwvdGl0bGU+PHBhdGggZD0iTTEyIC4yOTdjLTYuNjMgMC0xMiA1LjM3My0xMiAxMiAwIDUuMzAzIDMuNDM4IDkuOCA4LjIwNSAxMS4zODUuNi4xMTMuODItLjI1OC44Mi0uNTc3IDAtLjI4NS0uMDEtMS4wNC0uMDE1LTIuMDQtMy4zMzguNzI0LTQuMDQyLTEuNjEtNC4wNDItMS42MUM0LjQyMiAxOC4wNyAzLjYzMyAxNy43IDMuNjMzIDE3LjdjLTEuMDg3LS43NDQuMDg0LS43MjkuMDg0LS43MjkgMS4yMDUuMDg0IDEuODM4IDEuMjM2IDEuODM4IDEuMjM2IDEuMDcgMS44MzUgMi44MDkgMS4zMDUgMy40OTUuOTk4LjEwOC0uNzc2LjQxNy0xLjMwNS43Ni0xLjYwNS0yLjY2NS0uMy01LjQ2Ni0xLjMzMi01LjQ2Ni01LjkzIDAtMS4zMS40NjUtMi4zOCAxLjIzNS0zLjIyLS4xMzUtLjMwMy0uNTQtMS41MjMuMTA1LTMuMTc2IDAgMCAxLjAwNS0uMzIyIDMuMyAxLjIzLjk2LS4yNjcgMS45OC0uMzk5IDMtLjQwNSAxLjAyLjAwNiAyLjA0LjEzOCAzIC40MDUgMi4yOC0xLjU1MiAzLjI4NS0xLjIzIDMuMjg1LTEuMjMuNjQ1IDEuNjUzLjI0IDIuODczLjEyIDMuMTc2Ljc2NS44NCAxLjIzIDEuOTEgMS4yMyAzLjIyIDAgNC42MS0yLjgwNSA1LjYyNS01LjQ3NSA1LjkyLjQyLjM2LjgxIDEuMDk2LjgxIDIuMjIgMCAxLjYwNi0uMDE1IDIuODk2LS4wMTUgMy4yODYgMCAuMzE1LjIxLjY5LjgyNS41N0MyMC41NjUgMjIuMDkyIDI0IDE3LjU5MiAyNCAxMi4yOTdjMC02LjYyNy01LjM3My0xMi0xMi0xMiIvPjwvc3ZnPg=="
)
CODEFORCES_ICON = (
    "PHN2ZyBmaWxsPSJ3aGl0ZSIgcm9sZT0iaW1nIiB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PHRpdGxlPkNvZGVmb3JjZXM8L3RpdGxlPjxwYXRoIGQ9Ik00LjUgNy41QzUuMzI4IDcuNSA2IDguMTcyIDYgOXYxMC41YzAgLjgyOC0uNjcyIDEuNS0xLjUgMS41aC0zQy42NzMgMjEgMCAyMC4zMjggMCAxOS41VjljMC0uODI4LjY3My0xLjUgMS41LTEuNWgzem05LTQuNWMuODI4IDAgMS41LjY3MiAxLjUgMS41djE1YzAgLjgyOC0uNjcyIDEuNS0xLjUgMS41aC0zYy0uODI3IDAtMS41LS42NzItMS41LTEuNXYtMTVjMC0uODI4LjY3My0xLjUgMS41LTEuNWgzem05IDcuNWMuODI4IDAgMS41LjY3MiAxLjUgMS41djcuNWMwIC44MjgtLjY3MiAxLjUtMS41IDEuNWgtM2MtLjgyOCAwLTEuNS0uNjcyLTEuNS0xLjVWMTJjMC0uODI4LjY3Mi0xLjUgMS41LTEuNWgzeiIvPjwvc3ZnPg=="
)

BADGE_SPECS = (
    ("badge-contributions.svg", "Contributions", "contributions", "#10b981", GITHUB_ICON, 73.0),
    ("badge-lines.svg", "Lines of Code", "lines_coded", "#a87c2a", GITHUB_ICON, 75.0),
    ("badge-cf-rating.svg", "CF Rating", "codeforces_peak", "#9b3fa8", CODEFORCES_ICON, 53.0),
    ("badge-cf-solved.svg", "CF Solved", "codeforces_solved", "#1f8acb", CODEFORCES_ICON, 55.0),
    ("badge-visitors.svg", "Visitors", "visitors", "#10b981", None, 41.0),
)
BADGE_DIGIT_WIDTH = 7.0
BADGE_ONE_WIDTH = 6.0
BADGE_COMMA_WIDTH = 3.0
REMOTE_BADGE = re.compile(r'https://img\.shields\.io/[^"]*')


def headers_for(url):
    headers = dict(USER_AGENT)
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(GITHUB_HOSTS):
        headers["Authorization"] = f"Bearer {token}"
    return headers


def get_json(url, timeout=45):
    request = urllib.request.Request(url, headers=headers_for(url))
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def get_text(url, timeout=45):
    request = urllib.request.Request(url, headers=headers_for(url))
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


def load_badges():
    return json.loads(BADGES.read_text()) if BADGES.is_file() else {}


def save_badges(data):
    BADGES.write_text(json.dumps({key: data[key] for key in sorted(data)}, indent=2) + "\n")


def number(data, key):
    value = data.get(key)
    if isinstance(value, bool) or value is None:
        raise RuntimeError(f"assets/badges.json has no usable {key}")
    text = str(value).strip()
    if not text or any(character not in "0123456789," for character in text):
        raise RuntimeError(f"assets/badges.json {key} is not a plain number: {value!r}")
    return int(text.replace(",", ""))


def calendar_total(year):
    url = f"https://github.com/users/{GH_LOGIN}/contributions?from={year}-01-01&to={year}-12-31"
    try:
        html = get_text(url)
    except urllib.error.HTTPError as error:
        if error.code not in (401, 403):
            raise
        request = urllib.request.Request(url, headers=USER_AGENT)
        with urllib.request.urlopen(request, timeout=45) as response:
            html = response.read().decode("utf-8", "replace")
    match = re.search(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s*contribution', html)
    if not match:
        raise RuntimeError(f"no contribution total for {year}")
    return int(match.group(1).replace(",", ""))


def stage_contributions(data):
    created = get_json(f"https://api.github.com/users/{GH_LOGIN}")["created_at"]
    years = {}
    for year in range(int(created[:4]), datetime.now(timezone.utc).year + 1):
        years[year] = calendar_total(year)
    print(f"contributions by year: {years}")
    return {"contributions": sum(years.values())}


def visitor_counter():
    svg = get_text(VISITOR_COUNTER)
    texts = [text.strip() for text in re.findall(r"<text[^>]*>([^<]*)</text>", svg)]
    numbers = [text.replace(",", "") for text in texts if re.fullmatch(r"[\d,]+", text)]
    if not numbers:
        raise RuntimeError("no counter value in the visitor badge svg")
    return int(numbers[-1])


def stage_visitors(data):
    live = visitor_counter()
    computed = VISITORS_BASE + live
    try:
        previous = int(data["visitors"])
    except Exception:
        previous = 0
    kept = max(previous, computed)
    print(f"visitor counter reads {live}, base {VISITORS_BASE} gives {computed}, keeping {kept}")
    return {"visitors": kept}


def github_api(url):
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "yogitaranwa-lines-coded"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response), response.headers.get("Link", "")


def public_repos():
    repos, page = [], 1
    while True:
        batch, link = github_api(
            f"https://api.github.com/users/{GH_LOGIN}/repos?per_page=100&type=owner&page={page}"
        )
        repos.extend(batch)
        if 'rel="next"' not in link:
            break
        page += 1
    keep = [repo for repo in repos if not repo.get("fork") and not repo.get("private")]
    forks = [repo["name"] for repo in repos if repo.get("fork")]
    return keep, forks


def cloc_command():
    found = shutil.which("cloc")
    if found:
        return [found]
    script = Path(tempfile.gettempdir()) / "cloc-2.12"
    if not script.is_file():
        request = urllib.request.Request(CLOC_URL, headers={"User-Agent": "yogitaranwa-lines-coded"})
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=120) as response:
            script.write_bytes(response.read())
    return ["perl", str(script)]


def count_repo(path, cloc):
    result = subprocess.run(
        cloc
        + [
            "--json",
            "--quiet",
            f"--exclude-dir={CLOC_EXCLUDE_DIRS}",
            f"--not-match-f={CLOC_NOT_MATCH}",
            "--exclude-ext=ipynb",
            f"--exclude-lang={CLOC_EXCLUDE_LANGS}",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=COUNT_TIMEOUT,
    )
    if result.returncode != 0:
        raise RuntimeError(f"cloc exited {result.returncode}: {result.stderr.strip()[:200]}")
    try:
        payload = json.loads(result.stdout)
    except Exception as error:
        raise RuntimeError(f"could not read cloc output: {error}") from error
    return int(payload.get("SUM", {}).get("code", 0))


def stage_lines(data):
    repos, forks = public_repos()
    if not repos:
        raise RuntimeError("the GitHub API returned no public repos")

    cloc = cloc_command()
    total = 0
    counted = {}
    work = Path(tempfile.mkdtemp(prefix="lines-"))
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
    try:
        for repo in sorted(repos, key=lambda item: item["name"]):
            name = repo["name"]
            destination = work / name
            try:
                clone = subprocess.run(
                    [
                        "git", "clone", "--depth", "1", "--single-branch", "--no-tags",
                        "-q", repo["clone_url"], str(destination),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=CLONE_TIMEOUT,
                    env=env,
                )
                if clone.returncode != 0:
                    raise RuntimeError(f"clone failed: {clone.stderr.strip()[:200]}")
                lines = count_repo(destination, cloc)
            finally:
                shutil.rmtree(destination, ignore_errors=True)
            counted[name] = lines
            total += lines
            print(f"  {name:24s} {lines:>9,}")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print(f"total code lines: {total:,} across {len(counted)} public repos")
    if forks:
        print(f"not counted, forks: {', '.join(forks)}")
    return {"lines_coded": f"{total:,}"}


def fetch_top_language(theme):
    url = TOP_LANGUAGE_SOURCE.format(user=GH_LOGIN, theme=theme)
    request = urllib.request.Request(url, headers={"User-Agent": "yogitaranwa-profile-card"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read().decode("utf-8")


def parse_top_language(svg):
    labels = {}
    for index, text in re.findall(
        r'<text[^>]*class="gpsc-item"[^>]*--gpsc-i: (\d+);[^>]*font-size: 14px;[^>]*>([^<]+)</text>',
        svg,
    ):
        labels[int(index)] = text.strip()

    colours = {}
    for index, colour in re.findall(
        r'<rect[^>]*class="gpsc-item"[^>]*--gpsc-i: (\d+);[^>]*fill="(#[0-9A-Fa-f]{6})"',
        svg,
    ):
        colours[int(index)] = colour

    arcs = {}
    for index, path in re.findall(r'<g class="arc" style="--gpsc-i: (\d+);"><path d="([^"]+)"', svg):
        match = re.match(r"M([^,]+),([^A]+)A60,60,0,([01]),1,([^,]+),([^L]+)L", path)
        if not match:
            raise RuntimeError(f"unexpected arc geometry for index {index}: {path[:60]}")
        arcs[int(index)] = match.groups()

    expected = [0, 1, 2, 3, 4]
    if sorted(labels) != expected or sorted(colours) != expected or sorted(arcs) != expected:
        raise RuntimeError(
            f"expected five legend rows, got labels={sorted(labels)} colours={sorted(colours)} arcs={sorted(arcs)}"
        )

    shares, geometry = [], []
    for index in range(5):
        start_x, start_y, large, end_x, end_y = arcs[index]
        from_x, from_y, to_x, to_y = map(float, (start_x, start_y, end_x, end_y))
        sweep = (math.atan2(to_y, to_x) - math.atan2(from_y, from_x)) % (2 * math.pi)
        if (sweep > math.pi) != (large == "1"):
            raise RuntimeError(f"arc {index} sweep {sweep:.4f} disagrees with its large-arc flag {large}")
        shares.append(sweep / (2 * math.pi) * 100)
        geometry.append((start_x, start_y, end_x, end_y, large))

    if abs(sum(shares) - 100) > 0.05:
        raise RuntimeError(f"shares sum to {sum(shares):.3f}, not 100")

    names = [labels[index] for index in range(5)]
    if len(set(names)) != 5 or not all(names):
        raise RuntimeError(f"labels are not five distinct names: {names}")

    return names, [colours[index] for index in range(5)], shares, geometry


def top_language_card(names, colours, shares, geometry, theme):
    background, edge, ink, muted = TOP_LANGUAGE_PALETTE[theme]
    width, height = 488, 190
    first_row, step = 66, 25
    out = (
        f'<svg xmlns="{SVG_NS}" role="img" aria-label="Top languages by commit" '
        f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'font-family="system-ui, -apple-system, Segoe UI, sans-serif">'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="15" fill="{background}" stroke="{edge}"/>'
        f'<text x="25" y="32" fill="{ink}" font-size="18" font-weight="700">Top languages by commit</text>'
    )
    for index, (name, colour, share) in enumerate(zip(names, colours, shares)):
        y = first_row + index * step
        out += (
            f'<rect x="26" y="{y - 10}" width="11" height="11" rx="2" fill="{colour}"/>'
            f'<text x="46" y="{y}" font-size="14" fill="{ink}">{name}</text>'
            f'<text x="259" y="{y}" text-anchor="end" font-size="13" font-weight="650" fill="{ink}">{share:.1f}%</text>'
        )
    donut_y = first_row + step * 2
    out += f'<g transform="translate(385 {donut_y})">'
    for (start_x, start_y, end_x, end_y, large), colour in zip(geometry, colours):
        inner = 0.64
        x_from, y_from, x_to, y_to = float(start_x), float(start_y), float(end_x), float(end_y)
        out += (
            f'<path d="M{x_from},{y_from}A60,60,0,{large},1,{x_to},{y_to}'
            f'L{x_to * inner},{y_to * inner}A38.4,38.4,0,{large},0,{x_from * inner},{y_from * inner}Z" '
            f'fill="{colour}" stroke="{background}" stroke-width="1.75"/>'
        )
    return out + "</g></svg>"


def stage_top_languages(data):
    parsed, rendered = {}, {}
    for theme, source_theme in TOP_LANGUAGE_THEMES.items():
        names, colours, shares, geometry = parse_top_language(fetch_top_language(source_theme))
        parsed[theme] = (names, shares)
        rendered[theme] = top_language_card(names, colours, shares, geometry, theme)

    light_names, light_shares = parsed["light"]
    dark_names, dark_shares = parsed["dark"]
    if light_names != dark_names or [round(share, 1) for share in light_shares] != [
        round(share, 1) for share in dark_shares
    ]:
        raise RuntimeError("the two themes disagree about the languages or the shares")

    alt = "Top languages by commit: " + "; ".join(
        f"{name} {share:.1f}%" for name, share in zip(light_names, light_shares)
    ) + "."

    text = README.read_text()
    pattern = re.compile(r'(<img src="assets/top-languages-(?:light|dark)\.svg[^"]*"[^>]*alt=")[^"]*(")')
    matches = pattern.findall(text)
    if len(matches) != 2:
        raise RuntimeError(f"expected the light and dark top-languages img tags, found {len(matches)}")
    new_text = pattern.sub(lambda match: match.group(1) + alt + match.group(2), text)

    for theme, svg in rendered.items():
        (ASSETS / f"top-languages-{theme}.svg").write_text(svg)
    if new_text != text:
        README.write_text(new_text)

    print("languages and shares:", ", ".join(f"{name} {share:.1f}%" for name, share in zip(light_names, light_shares)))
    return {}


CODEFORCES_PROSE = re.compile(r"(?m)^([ \t]*-[ \t]*\*\*Codeforces:\*\*[ \t]*)([^\n]*?)\.[ \t]*$")
CODEFORCES_ALT = re.compile(r'alt="\d+ [A-Za-z ]+; [\d,]+ problems solved\."')


def title_rank(name):
    return " ".join(word.capitalize() for word in str(name).split())


def rank_name(rating):
    for floor, name in RANK_NAMES:
        if rating >= floor:
            return name
    return RANK_NAMES[-1][1]


def codeforces_data():
    info = get_json(f"https://codeforces.com/api/user.info?handles={CF_HANDLE}")
    if info.get("status") != "OK" or not info.get("result"):
        raise RuntimeError(f"user.info returned {info.get('status')!r}")
    user = info["result"][0]

    history = get_json(f"https://codeforces.com/api/user.rating?handle={CF_HANDLE}")
    if history.get("status") != "OK":
        raise RuntimeError(f"user.rating returned {history.get('status')!r}")
    contests = history["result"]
    if not contests:
        raise RuntimeError("user.rating returned no contests")

    status = get_json(
        f"https://codeforces.com/api/user.status?handle={CF_HANDLE}&from=1&count=10000"
    )
    if status.get("status") != "OK":
        raise RuntimeError(f"user.status returned {status.get('status')!r}")
    solved = {
        (row["problem"].get("contestId"), row["problem"]["index"])
        for row in status["result"]
        if row.get("verdict") == "OK"
    }

    points = [
        (int(row["ratingUpdateTimeSeconds"]), int(row["newRating"]))
        for row in sorted(contests, key=lambda row: row["ratingUpdateTimeSeconds"])
    ]
    peak = max(int(user.get("maxRating") or 0), max(rating for _, rating in points))
    current = points[-1][1]
    if peak <= 0 or current <= 0:
        raise RuntimeError(f"no rating to draw yet (peak={peak}, current={current})")

    return {
        "peak": peak,
        "current": current,
        "peak_rank": title_rank(user.get("maxRank")) or rank_name(peak),
        "now_rank": title_rank(user.get("rank")) or rank_name(current),
        "solved": len(solved),
        "points": points,
    }


def card_text(value):
    return f"{value:.1f}"


def rating_card(data, theme):
    palette = CARD_PALETTE[theme]
    times = [stamp for stamp, _ in data["points"]]
    ratings = [rating for _, rating in data["points"]]
    first_time, last_time = times[0], times[-1]
    span = max(last_time - first_time, 1)

    scale = CARD_PX_PER_POINT
    if CARD_BASELINE - data["peak"] * scale < CARD_TOP_LIMIT:
        scale = (CARD_BASELINE - CARD_TOP_LIMIT) / data["peak"]

    def y_for(rating):
        return CARD_BASELINE - rating * scale

    def x_for(stamp):
        return CARD_PLOT_LEFT + (stamp - first_time) / span * (CARD_PLOT_RIGHT - CARD_PLOT_LEFT)

    xs = [x_for(stamp) for stamp in times]
    ys = [y_for(rating) for rating in ratings]

    aria = (
        f"Codeforces rating history: peak {data['peak']} ({data['peak_rank']}), "
        f"now {data['current']} ({data['now_rank']}), {data['solved']} problems solved"
    )
    out = [
        f'<svg xmlns="{SVG_NS}" role="img" aria-label="{aria}" viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" '
        f'width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
        'font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
        f'<rect x=".5" y=".5" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" rx="15" '
        f'fill="{palette["bg"]}" stroke="{palette["border"]}"/>',
        f'<text x="28" y="36" fill="{palette["title"]}" font-size="18" font-weight="700">Codeforces rating</text>',
        f'<text x="28" y="58" font-size="12" fill="{palette["sub"]}">'
        f'{data["solved"]} problems solved  ·  strongest in {CARD_TAGS}</text>',
    ]

    for threshold in CARD_GRIDLINES:
        y = y_for(threshold)
        if CARD_TOP_LIMIT <= y <= CARD_BASELINE:
            out.append(
                f'<line x1="74" y1="{card_text(y)}" x2="556" y2="{card_text(y)}" '
                f'stroke="{palette["grid"]}" stroke-width="1" stroke-dasharray="3 4"/>'
            )
            out.append(
                f'<text x="82" y="{card_text(y - 7)}" font-size="10.5" letter-spacing="1.2" '
                f'fill="{palette["gridlabel"]}">{threshold} · {rank_name(threshold).upper()}</text>'
            )

    out.append(f'<line x1="74" y1="254" x2="556" y2="254" stroke="{palette["axis"]}" stroke-width="1"/>')

    first_date = datetime.fromtimestamp(first_time, timezone.utc)
    last_date = datetime.fromtimestamp(last_time, timezone.utc)
    out.append(
        f'<text x="74" y="274" font-size="10.5" letter-spacing="1.1" fill="{palette["xlabel"]}">'
        f'{CARD_MONTHS[first_date.month - 1]} {first_date.year}</text>'
    )
    out.append(
        f'<text x="556" y="274" text-anchor="end" font-size="10.5" letter-spacing="1.1" '
        f'fill="{palette["xlabel"]}">{CARD_MONTHS[last_date.month - 1]} {last_date.year}</text>'
    )

    points = " L".join(f"{card_text(x)} {card_text(y)}" for x, y in zip(xs, ys))
    out.append(
        f'<path d="M{points} L{card_text(xs[-1])} 254.0 L{card_text(xs[0])} 254.0 Z" '
        f'fill="{palette["line"]}" opacity="0.045"/>'
    )
    out.append(
        f'<path d="M{points}" fill="none" stroke="{palette["line"]}" stroke-width="2" '
        'stroke-linejoin="round" stroke-linecap="round"/>'
    )

    for x, y in zip(xs, ys):
        out.append(
            f'<circle cx="{card_text(x)}" cy="{card_text(y)}" r="2.6" fill="{palette["dot"]}" '
            f'stroke="{palette["line"]}" stroke-width="1.4"/>'
        )

    peak_at = max(range(len(ratings)), key=lambda index: ratings[index])
    now_at = len(ratings) - 1
    if peak_at == now_at:
        out.append(
            f'<circle cx="{card_text(xs[now_at])}" cy="{card_text(ys[now_at])}" r="4.6" fill="{palette["peak"]}"/>'
        )
        out.append(
            f'<circle cx="{card_text(xs[now_at])}" cy="{card_text(ys[now_at])}" r="2.4" fill="{palette["now"]}"/>'
        )
    else:
        out.append(
            f'<circle cx="{card_text(xs[peak_at])}" cy="{card_text(ys[peak_at])}" r="4.2" fill="{palette["peak"]}"/>'
        )
        out.append(
            f'<circle cx="{card_text(xs[now_at])}" cy="{card_text(ys[now_at])}" r="4.2" fill="{palette["now"]}"/>'
        )

    out.append(f'<circle cx="580" cy="118" r="4" fill="{palette["peak"]}"/>')
    out.append(
        f'<text x="593" y="123" font-size="14" font-weight="700" fill="{palette["peak"]}">{data["peak"]}</text>'
    )
    out.append(
        f'<text x="593" y="140" font-size="10" letter-spacing="0.9" fill="{palette["legend"]}">'
        f'PEAK · {data["peak_rank"].upper()}</text>'
    )
    out.append(f'<circle cx="580" cy="182" r="4" fill="{palette["now"]}"/>')
    out.append(
        f'<text x="593" y="187" font-size="14" font-weight="700" fill="{palette["now"]}">{data["current"]}</text>'
    )
    out.append(
        f'<text x="593" y="204" font-size="10" letter-spacing="0.9" fill="{palette["legend"]}">'
        f'NOW · {data["now_rank"].upper()}</text>'
    )
    out.append("</svg>")
    return "".join(out)


def stage_codeforces(data):
    fetched = codeforces_data()

    bullet = f"{fetched['peak_rank']}, **{fetched['peak']}**"
    text, found = CODEFORCES_PROSE.subn(lambda match: match.group(1) + bullet + ".", README.read_text())
    if found != 1:
        raise RuntimeError(f"expected one Codeforces bullet in README.md, found {found}")

    alt = f'alt="{fetched["peak"]} {fetched["peak_rank"]}; {fetched["solved"]} problems solved."'
    text, found = CODEFORCES_ALT.subn(alt, text)
    if found < 1:
        raise RuntimeError("no Codeforces card alt text found in README.md")

    cards = {theme: rating_card(fetched, theme) for theme in CARD_PALETTE}

    README.write_text(text)
    for theme, svg in cards.items():
        (ASSETS / f"cf-rating-{theme}.svg").write_text(svg)

    print(
        f"codeforces: peak {fetched['peak']} ({fetched['peak_rank']}), now {fetched['current']} "
        f"({fetched['now_rank']}), {fetched['solved']} solved, {len(fetched['points'])} contests"
    )
    return {
        "codeforces_peak": fetched["peak"],
        "codeforces_rating": fetched["current"],
        "codeforces_solved": fetched["solved"],
    }


def badge_value_width(value):
    return sum(
        BADGE_ONE_WIDTH if character == "1"
        else BADGE_COMMA_WIDTH if character == ","
        else BADGE_DIGIT_WIDTH
        for character in value
    )


def badge_svg(label, value, fill, icon, label_width):
    value_width = badge_value_width(value)
    label_box = 23.0 + label_width + 4.0 if icon else label_width + 10.0
    value_box = value_width + 10.0
    total = label_box + value_box
    label_x = 23.0 + label_width / 2.0 if icon else label_box / 2.0 + 1.0
    value_x = label_box + value_box / 2.0 - 1.0

    out = [
        f'<svg xmlns="{SVG_NS}" width="{total:.0f}" height="20" role="img" '
        f'aria-label="{label}: {value}"><title>{label}: {value}</title>',
        '<g shape-rendering="crispEdges">'
        f'<rect width="{label_box:.0f}" height="20" fill="#555"/>'
        f'<rect x="{label_box:.0f}" width="{value_box:.0f}" height="20" fill="{fill}"/></g>',
        '<g fill="#fff" text-anchor="middle" '
        'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        'text-rendering="geometricPrecision" font-size="110">',
    ]
    if icon:
        out.append(
            f'<image x="5" y="3" width="14" height="14" href="data:image/svg+xml;base64,{icon}"/>'
        )
    out.append(
        f'<text x="{label_x * 10:.0f}" y="140" textLength="{label_width * 10:.0f}" '
        f'transform="scale(.1)">{label}</text>'
    )
    out.append(
        f'<text x="{value_x * 10:.0f}" y="140" textLength="{value_width * 10:.0f}" '
        f'transform="scale(.1)">{value}</text>'
    )
    out.append("</g></svg>")
    return "".join(out)


def stage_badge_strip(data):
    drawn = {}
    for filename, label, key, fill, icon, label_width in BADGE_SPECS:
        number(data, key)
        value = str(data[key]).strip()
        if not value or any(character not in "0123456789," for character in value):
            raise RuntimeError(f"assets/badges.json {key} is not a plain number: {data[key]!r}")
        drawn[filename] = badge_svg(label, value, fill, icon, label_width)

    text = README.read_text()
    new_text = text
    for filename, label, _key, _fill, _icon, _label_width in BADGE_SPECS:
        pattern = re.compile(
            r'(<img\s+src=")https://img\.shields\.io/[^"]*("\s+alt="' + re.escape(label) + r'")'
        )
        new_text = pattern.sub(lambda match: match.group(1) + "assets/" + filename + match.group(2), new_text)

    for banned in ("img.shields.io", "raw.githubusercontent.com"):
        if banned in new_text:
            raise RuntimeError(f"README.md still points at {banned}")

    for filename, svg in drawn.items():
        (ASSETS / filename).write_text(svg)
    if new_text != text:
        README.write_text(new_text)

    print("badge strip:", ", ".join(f"{label} {str(data[key]).strip()}" for _, label, key, _, _, _ in BADGE_SPECS))
    return {}


STAGES = (
    ("contributions", stage_contributions),
    ("visitors", stage_visitors),
    ("lines of code", stage_lines),
    ("top languages", stage_top_languages),
    ("codeforces", stage_codeforces),
    ("badge strip", stage_badge_strip),
)


def main():
    data = load_badges()
    failures = []
    for name, stage in STAGES:
        try:
            updates = stage(data)
        except Exception as error:
            failures.append(f"{name}: {error}")
            print(f"FAILED {name}: {error}", file=sys.stderr)
            continue
        if updates:
            data.update(updates)
        print(f"OK {name}")

    if failures:
        save_badges(data)
        print(f"{len(failures)} stage(s) failed, no stamp written", file=sys.stderr)
        return 1

    data["refreshed_on"] = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    save_badges(data)
    print("refreshed_on", data["refreshed_on"])
    print(json.dumps(data, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
