"""Render Musa's GitHub profile from local inputs. See BUILD.md."""
import argparse
import base64
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from html import escape
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data/contributions.json'
STATIC = os.getenv('STATIC') == '1'
OUT = ROOT / 'preview' if STATIC else ROOT
DAY = timedelta(days=1)
WINDOW = 364
SITE = 'https://musa.localplayer.dev/'
GITHUB = 'https://github.com/Musa2609'
BIO = 'CS student in Delhi exploring algorithms, design and open source.'
TILES = [('01', 'Engineering', SITE + '#tech'), ('02', 'Design', SITE + '#design'),
         ('03', 'LeetCode', 'https://leetcode.com/u/musa2609/')]
# Public repositories from the portfolio's engineering index, in site order.
PROJECTS = [
    ('itantra', 'iTantra-', 'iTantra', 'PYTHON / ENCODEC / GGWAVE', 'Sending speech between devices using sound instead of a network.'),
    ('qure', 'Qure', 'Qure', 'QUANTUM / FASTAPI / REACT', 'Comparing quantum and classical models for early risk screening.'),
    ('calcount', 'CalCount-', 'CalCount', 'EXPO / SUPABASE / AI', 'A local-first food diary that can log a meal from a photo.'),
    ('delhi-doors', 'Delhi-Door', 'Delhi Doors', 'THREE.JS / EXPRESS / SQLITE', 'A 3D glass storefront with a lead pipeline behind the scenes.'),
    ('beware', 'beware2', 'Beware', 'REACT / SECURITY / DATA', 'Tracing a privacy risk score back to the signals that shaped it.'),
]


def validate(raw, end=None):
    days = dict(sorted((date.fromisoformat(k), v) for k, v in raw.items()))
    if len(days) != WINDOW or any(type(v) is not int or v < 0 for v in days.values()):
        raise ValueError('Expected 364 daily, nonnegative integer counts')
    end = end or max(days)
    if set(days) != {end - i * DAY for i in range(WINDOW)}:
        raise ValueError('Missing or out-of-range contribution dates')
    return days


def refresh():
    end = datetime.now(UTC).date() - DAY
    start = end - (WINDOW - 1) * DAY
    query = '''query($from:DateTime!, $to:DateTime!) { user(login:"Musa2609") {
        contributionsCollection(from:$from,to:$to) { contributionCalendar {
        weeks { contributionDays { date contributionCount } } } } } }'''
    payload = {'query': query, 'variables': {'from': f'{start}T00:00:00Z', 'to': f'{end}T23:59:59Z'}}
    req = Request('https://api.github.com/graphql', json.dumps(payload).encode(),
                  headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
                           'Content-Type': 'application/json', 'User-Agent': 'Musa2609-profile'})
    with urlopen(req, timeout=45) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError(result['errors'])
    weeks = result['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    raw = {d['date']: d['contributionCount'] for w in weeks for d in w['contributionDays']
           if str(start) <= d['date'] <= str(end)}
    validate(raw, end)
    tmp = DATA.with_suffix('.tmp')
    tmp.write_text(json.dumps(raw, sort_keys=True, indent=2) + '\n', encoding='utf-8', newline='\n')
    tmp.replace(DATA)


def encoded(path):
    return base64.b64encode(path.read_bytes()).decode('ascii')


def fonts():
    css = ''
    with TemporaryDirectory() as tmp:
        for family, file, weight in [('Space', 'SpaceGrotesk.woff2', '300 700'), ('VCR', 'VCR.woff', '400')]:
            dest = Path(tmp) / (family + '.woff')
            # fontTools.subset is the pyftsubset CLI entry point.
            subprocess.run([sys.executable, '-m', 'fontTools.subset', str(ROOT / 'assets/fonts' / file),
                            '--flavor=woff', '--unicodes=U+0020-007E', '--no-recalc-timestamp',
                            '--canonical-order', '--output-file=' + str(dest)], check=True)
            css += f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/woff;base64,{encoded(dest)}) format('woff')}}\n"
    return css


def text(x, y, s, size, *, mono=False, color='#fff', weight=400, anchor='start'):
    family = 'VCR,monospace' if mono else 'Space,Helvetica,Arial,sans-serif'
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>')


def label(x, y, s, **kw):
    return text(x, y, s, 13, mono=True, **kw)


def rect(x, y, w, h, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'


def image(path, x, y, w, h, mime='jpeg'):
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
            f'xlink:href="data:image/{mime};base64,{encoded(path)}"/>')


def hero():
    # A record viewed through the registration marks of the portfolio's CRT.
    art = ''.join(f'<circle cx="795" cy="131" r="{r}" fill="none" stroke="#535353"/>'
                  for r in range(39, 157, 5))
    art += '<circle cx="795" cy="131" r="37" fill="#eee"/><circle cx="795" cy="131" r="5"/>'
    portrait = ROOT / 'assets/portrait.jpg'
    if portrait.exists():
        art += image(portrait, 709, 45, 172, 172)
    art += '<path d="M702 62V38h24m138 0h24v24m0 138v24h-24m-138 0h-24v-24" fill="none" stroke="#fff" stroke-width="2"/>'
    return (art + rect(32, 32, 10, 10, '#fff') + label(52, 42, 'MUSA2609  /  PROFILE INDEX')
            + text(28, 147, 'Musa Khan', 95, weight=600)
            + text(33, 191, BIO, 19) + label(33, 249, 'NEW DELHI, IN   /   DESIGN + ENGINEERING', color='#aaa'))


def arrow(x, y, color):
    return f'<path transform="translate({x} {y})" d="M0 16L16 0M1 0h15v15" fill="none" stroke="{color}" stroke-width="2"/>'


def activity(days):
    months = Counter()
    for d, n in days.items():
        months[d.replace(day=1)] += n
    streak = 0
    for n in reversed(days.values()):
        if not n:
            break
        streak += 1
    peak = max(days, key=days.get)  # first date wins ties
    active = sum(n > 0 for n in days.values())
    best = f'{peak:%d %b %Y} / {days[peak]}' if active else 'None'
    body = label(32, 34, 'TELEMETRY  /  01') + text(32, 90, 'Monthly contributions', 42, weight=550)
    body += label(928, 34, f'{min(days)}  /  {max(days)}', color='#bbb', anchor='end')
    step = 896 / len(months)
    for i, (m, n) in enumerate(months.items()):
        x = 32 + step * i
        height = 94 * n / max(1, max(months.values()))
        body += rect(x + 5, 235 - height, step - 10, height, '#fff')
        body += text(x + step/2, 225 - height, n, 15, mono=True, anchor='middle')
        body += text(x + step/2, 258, m.strftime('%b').upper(), 14, mono=True, color='#bbb', anchor='middle')
    body += rect(32, 235, 896, 1, '#777') + rect(32, 281, 896, 1, '#444')
    for x, heading, value in [(32, 'CURRENT STREAK', f'{streak} days'), (299, 'ACTIVE DAYS', active), (568, 'BUSIEST DAY / COUNT', best)]:
        body += label(x, 313, heading, color='#bbb') + text(x, 353, value, 30, weight=550)
    return body, f'Monthly contributions: {streak}-day streak, {active} active days. Busiest day: {best}.'


def calendar(days):
    first = min(days)
    sunday = first - DAY * ((first.weekday() + 1) % 7)
    colors = ['#282828', '#626262', '#929292', '#c1c1c1', '#fff']
    body = label(32, 34, 'TELEMETRY  /  02') + text(32, 90, 'Contribution graph', 42, weight=550)
    total = sum(days.values())
    body += label(928, 34, f'{total} CONTRIBUTIONS', anchor='end')
    for d, n in days.items():
        x = 69 + 16 * ((d - sunday).days // 7)
        y = 140 + 16 * ((d.weekday() + 1) % 7)
        if d.day == 1 and (max(days) - d).days >= 10:
            body += label(x, 127, d.strftime('%b').upper(), color='#bbb')
        body += rect(x, y, 13, 13, colors[sum(n >= v for v in (1, 3, 6, 10))])
    for i, name in [(1, 'MON'), (3, 'WED'), (5, 'FRI')]:
        body += label(32, 151 + i*16, name, color='#bbb')
    body += label(32, 291, f'{first}  /  {max(days)}', color='#bbb')
    for i, value in enumerate(('0', '1+', '3+', '6+', '10+')):
        body += rect(642 + 59*i, 279, 13, 13, colors[i]) + label(662 + 59*i, 290, value)
    return body, f'{total} contributions from {first} through {max(days)}.'


def render():
    days = validate(json.loads(DATA.read_text(encoding='utf-8')))
    embedded = fonts()
    cards = OUT / 'cards'
    cards.mkdir(parents=True, exist_ok=True)
    index = 0

    def card(name, body, desc, h, *, w=960, url=None, light=False):
        nonlocal index
        delay = round(index * .27, 2)
        index += 1
        motion = sweep = ''
        if not STATIC:
            # SMIL has no motion media query. Only draw the decorative SMIL
            # layer for viewers opting into motion; all content is final-frame SVG.
            motion = ('.sweep{display:none}@media (prefers-reduced-motion:no-preference){'
                      f'.in{{animation:enter .45s {delay}s both cubic-bezier(.16,1,.3,1)}}'
                      '.sweep{display:inline}}@keyframes enter{from{opacity:.55;transform:translateY(5px)}'
                      'to{opacity:1;transform:none}}@media (prefers-reduced-motion:reduce){'
                      '.in{animation:none}.sweep{display:none}}')
            sweep = (f'<rect class="sweep" x="-100" y="1" width="90" height="2" fill="{"#000" if light else "#fff"}">'
                     f'<animate attributeName="x" from="-100" to="{w}" begin="{delay}s" dur="0.45s" fill="freeze"/></rect>')
        bg, edge = ('#fff', '#ccc') if light else ('#000', '#444')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
               f'<title>{escape(desc)}</title><style>{embedded}{motion}</style>'
               f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" fill="{bg}" stroke="{edge}"/>'
               f'<g class="in">{body}</g>{sweep}</svg>\n')
        (cards / f'{name}.svg').write_text(svg, encoding='utf-8', newline='\n')
        img = f'<img src="cards/{name}.svg" width="{"32.5%" if w < 960 else "100%"}" alt="{escape(desc, quote=True)}" />'
        return f'<a href="{escape(url, quote=True)}">{img}</a>' if url else img

    rows = [card('hero', hero(), f'Musa Khan. {BIO}', 276)]
    tiles = []
    for idx, name, url in TILES:
        color = '#000' if idx == '01' else '#fff'
        body = (label(19, 27, 'LINK / ' + idx, color=color) + arrow(267, 17, color)
                + text(17, 84, name, 35, color=color, weight=550))
        tiles.append(card(name.lower(), body, name, 105, w=300, url=url, light=idx == '01'))
    rows.append(' '.join(tiles))
    body, desc = activity(days)
    rows.append(card('months', body, desc, 381))
    for i, (slug, repo, name, stack, summary) in enumerate(PROJECTS, 1):
        body = (image(ROOT / f'assets/projects/{slug}.jpg', 696, 13, 249, 122)
                + label(32, 30, f'SELECTED WORK  /  {i:02} OF {len(PROJECTS):02}', color='#aaa')
                + text(30, 80, name, 43, weight=600) + text(32, 108, summary, 18)
                + label(32, 134, stack, color='#aaa') + arrow(660, 22, '#fff'))
        rows.append(card('repo-' + slug, body, f'{name}: {summary} View repository.', 148, url=f'{GITHUB}/{repo}'))
    body, desc = calendar(days)
    rows.append(card('calendar', body, desc, 315, url=GITHUB + '?tab=overview'))
    markup = '\n\n'.join(f'<p align="center">{r}</p>' for r in rows) + '\n'
    if not STATIC:
        (ROOT / 'README.md').write_text(markup, encoding='utf-8', newline='\n')
    preview = OUT / ('index.html' if STATIC else 'preview-animated.html')
    preview.write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                       '<title>Musa Khan | Profile preview</title><style>body{background:#0d1117;color:white;max-width:960px;'
                       'margin:24px auto;padding:0 12px}p{margin:0 0 8px}img{vertical-align:top}</style>' + markup, encoding='utf-8')
    print(f'{index} cards rendered. Preview: {preview}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--refresh', action='store_true', help='refresh the daily snapshot only (requires GITHUB_TOKEN)')
    if cli.parse_args().refresh:
        refresh()
    else:
        render()
