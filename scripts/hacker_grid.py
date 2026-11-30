#!/usr/bin/env python3
"""
Gera um SVG animado do gráfico de contribuições do GitHub em que cada
quadradinho vira uma "letra hacker" (katakana / hex / símbolos), no estilo
Mr. Robot. Quanto mais contribuições no dia, mais forte o vermelho e o brilho.

Uso:
  GITHUB_TOKEN=... python3 scripts/hacker_grid.py <usuario> <saida.svg>
  python3 scripts/hacker_grid.py --demo <saida.svg>   # dados aleatórios p/ teste
"""
import json
import os
import random
import sys
import urllib.request
from xml.sax.saxutils import escape

GLYPHS = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモ0123456789ABCDEF$#%&@"

# nível 0..4 -> (cor, opacidade base)
LEVELS = {
    0: ("#2a0d10", 0.55),
    1: ("#7a1420", 0.85),
    2: ("#b81d2c", 0.95),
    3: ("#e61e2d", 1.0),
    4: ("#ffffff", 1.0),
}
LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{ contributionDays{ date contributionCount contributionLevel } }
      }
    }
  }
}"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [(d["date"], d["contributionCount"], LEVEL_MAP.get(d["contributionLevel"], 0))
         for d in w["contributionDays"]]
        for w in cal["weeks"]
    ]
    return weeks, cal["totalContributions"]


def demo():
    rnd = random.Random(42)
    weeks = []
    for _ in range(53):
        weeks.append([("2026-01-01", 0, rnd.choices([0, 1, 2, 3, 4], [45, 25, 15, 10, 5])[0])
                      for _ in range(7)])
    return weeks, 1337


def render(weeks, total, login):
    cell, gap = 15, 3
    left, top = 34, 46
    w = left + len(weeks) * (cell + gap) + 16
    h = top + 7 * (cell + gap) + 40
    rnd = random.Random(sum(len(wk) for wk in weeks) + total)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="Contribuições de {escape(login)} em letras hacker">',
        "<style>",
        "text{font-family:'JetBrains Mono','Fira Code','DejaVu Sans Mono','Noto Sans CJK JP',monospace}",
        ".g{font-size:13px;text-anchor:middle;dominant-baseline:central}",
        "@keyframes flick{0%,100%{opacity:var(--o)}48%{opacity:var(--o)}50%{opacity:.15}52%{opacity:var(--o)}}",
        "@keyframes boot{from{opacity:0}to{opacity:1}}",
        "@keyframes scan{from{transform:translateX(-60px)}to{transform:translateX(%dpx)}}" % (w + 60),
        "@keyframes blink{50%{opacity:0}}",
        ".c{animation:boot .25s backwards,flick 4s infinite}",
        ".hot{filter:url(#glow)}",
        ".scan{animation:scan 6s linear infinite}",
        ".cur{animation:blink 1s steps(1) infinite}",
        "</style>",
        "<defs>",
        '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
        '<feGaussianBlur stdDeviation="1.6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="#e61e2d" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#e61e2d" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#e61e2d" stop-opacity="0"/></linearGradient>',
        "</defs>",
        f'<rect width="{w}" height="{h}" rx="10" fill="#08080a" stroke="#3c0c12"/>',
        f'<text x="16" y="24" font-size="13" fill="#e61e2d">root@e-corp:~# '
        f'<tspan fill="#ebebeb">./contributions --user={escape(login)}</tspan>'
        f'<tspan class="cur" fill="#e61e2d">█</tspan></text>',
    ]

    for i, d in enumerate(["S", "M", "T", "W", "T", "F", "S"]):
        if i % 2:
            out.append(f'<text x="16" y="{top + i * (cell + gap) + cell / 2 + 1}" font-size="10" '
                       f'fill="#6b6b75" dominant-baseline="central">{d}</text>')

    for x, week in enumerate(weeks):
        for y, (date, count, lvl) in enumerate(week):
            color, op = LEVELS[lvl]
            cx = left + x * (cell + gap) + cell / 2
            cy = top + y * (cell + gap) + cell / 2
            ch = rnd.choice(GLYPHS) if lvl else rnd.choice("01·")
            delay = x * 0.035 + y * 0.01
            flick = rnd.uniform(0, 4)
            cls = "g c hot" if lvl >= 3 else "g c"
            out.append(
                f'<text class="{cls}" x="{cx}" y="{cy}" fill="{color}" '
                f'opacity="{op}" style="--o:{op};animation-delay:{delay:.2f}s,{flick:.2f}s">'
                f'<title>{date}: {count} contribuições</title>{escape(ch)}</text>'
            )

    out.append(f'<rect class="scan" x="0" y="{top - 6}" width="60" height="{7 * (cell + gap) + 8}" '
               f'fill="url(#beam)"/>')
    out.append(f'<text x="16" y="{h - 14}" font-size="12" fill="#6b6b75">[+] {total} contribuições '
               f'no último ano  ::  <tspan fill="#e61e2d">control is an illusion</tspan></text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--demo":
        weeks, total = demo()
        login, path = "kalipicpay", args[1]
    elif len(args) == 2:
        login, path = args
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("GITHUB_TOKEN não definido")
        weeks, total = fetch(login, token)
    else:
        sys.exit(__doc__)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(weeks, total, login))
    print(f"gerado {path} ({total} contribuições)")


if __name__ == "__main__":
    main()
