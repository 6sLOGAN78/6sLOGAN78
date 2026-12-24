"""SVG cards for the profile README. Pure functions: data in, SVG text out.

GitHub shows these through <img>, so there are no scripts, links or web fonts;
CSS animation does run. Pixel lettering is drawn as paths from FONT."""
import hashlib
import math
from html import escape

BG, EDGE, INK, MUTED, DIM = "#070b18", "#263257", "#f1f5ff", "#93a0c0", "#1b2442"
BLUE, GREEN = "#7aa2ff", "#3fb950"
W = 1000

# 5x7 bitmap glyphs, one 5-bit row per byte.
FONT = {
    ch: bytes.fromhex(rows)
    for ch, rows in {
        "A": "0e11111f111111", "B": "1e11111e11111e", "C": "0e11101010110e", "D": "1e11111111111e",
        "E": "1f10101e10101f", "F": "1f10101e101010", "G": "0e11101711110f", "H": "1111111f111111",
        "I": "0e04040404040e", "J": "0702020202120c", "K": "11121418141211", "L": "1010101010101f",
        "M": "111b1515111111", "N": "11191513111111", "O": "0e11111111110e", "P": "1e11111e101010",
        "Q": "0e11111115120d", "R": "1e11111e141211", "S": "0f10100e01011e", "T": "1f040404040404",
        "U": "1111111111110e", "V": "11111111110a04", "W": "1111111515150a", "X": "11110a040a1111",
        "Y": "11110a04040404", "Z": "1f01020408101f", "0": "0e11131519110e", "1": "040c040404040e",
        "2": "0e11010204081f", "3": "1f02040201110e", "4": "02060a121f0202", "5": "1f101e0101110e",
        "6": "0608101e11110e", "7": "1f010204080808", "8": "0e11110e11110e", "9": "0e11110f01020c",
        ".": "00000000000c0c", ">": "08040201020408", "/": "01010204081010", "-": "0000001f000000",
    }.items()
}

STYLE = """
  text { font-family: ui-monospace, 'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace; }
  .spin { transform-box: fill-box; transform-origin: center; animation: spin 60s linear infinite; }
  .blink { animation: blink 1.2s steps(2) infinite; }
  .glow { animation: glow 4s ease-in-out infinite; }
  .rise { animation: rise 3.5s ease-in-out infinite; }
  .flow { animation: flow 2.5s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes blink { 50% { opacity: 0; } }
  @keyframes glow { 50% { opacity: .35; } }
  @keyframes rise { 0% { opacity: 0; transform: translateY(6px); } 50% { opacity: 1; } 100% { opacity: 0; transform: translateY(-10px); } }
  @keyframes flow { to { stroke-dashoffset: -28; } }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
"""


def clean(value):
    return escape("".join(c for c in str(value) if c.isprintable()))


def clip(value, limit):
    value = str(value)
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def wrap(value, width, lines):
    out, words = [""], value.split()
    for word in words:
        if out[-1] and len(out[-1]) + 1 + len(word) > width:
            out.append("")
        out[-1] = f"{out[-1]} {word}".strip()
    if len(out) > lines:
        out = out[:lines]
        out[-1] = clip(out[-1] + " ……", min(width, len(out[-1]) + 1))
    return out


def text(x, y, value, size=14, fill=INK, anchor="start", extra=""):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{clean(value)}</text>'


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>'


def pixels(x, y, value, px, fill, extra=""):
    d = []
    for i, ch in enumerate(value.upper()):
        for row, bits in enumerate(FONT.get(ch, bytes(7))):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    d.append(f"M{x + (i * 6 + col) * px:g} {y + row * px:g}h{px}v{px}h-{px}z")
    return f'<path d="{"".join(d)}" fill="{fill}" shape-rendering="crispEdges" {extra}/>'


def svg(height, title, body, width=W, defs="", bg=BG):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">\n'
        f"<title>{clean(title)}</title>\n<style>{STYLE}</style>\n"
        f'<defs><clipPath id="card"><rect width="{width}" height="{height}" rx="20"/></clipPath>{defs}</defs>\n'
        f'<g clip-path="url(#card)">{rect(0, 0, width, height, bg)}\n{body}\n</g>\n'
        f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="19.5" fill="none" stroke="{EDGE}" stroke-width="1.5"/>\n</svg>\n'
    )


def heading(kicker, title):
    return (
        text(40, 48, kicker, 13, MUTED, extra='letter-spacing="3"')
        + text(40, 86, title, 27)
        + f'<path d="M40 112H960" stroke="{EDGE}" stroke-dasharray="9 14"/>'
    )


BADGES = {"Python": "PY", "TypeScript": "TS", "JavaScript": "JS", "Jupyter Notebook": "JU", "C++": "C+", "Kotlin": "KT", "Rust": "RS", "Java": "JV"}


def visible(color):
    """Lift language colors too dark for the navy background (C is #555555)."""
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    if 0.299 * r + 0.587 * g + 0.114 * b < 95:
        r, g, b = (round(c + (255 - c) * 0.4) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def badge(cx, cy, lang, color, size=30):
    label = BADGES.get(lang, lang[:2].upper())
    return (
        rect(cx - size / 2, cy - size / 2, size, size, color, 'fill-opacity=".22" rx="6" stroke="%s"' % color)
        + text(cx, cy + size * 0.16, label, round(size * 0.44), color, "middle", 'font-weight="700"')
    )


def hero(d):
    defs = (
        f'<pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="{DIM}" stroke-opacity=".55"/></pattern>'
        f'<pattern id="weave" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#33405f"/><path d="M0 1h4M1 3.5h4" stroke="{INK}" stroke-width="1.5"/></pattern>'
        '<radialGradient id="halo"><stop stop-color="#1c4a80" stop-opacity=".6"/><stop offset="1" stop-color="#1c4a80" stop-opacity="0"/></radialGradient>'
    )
    body = [rect(0, 0, W, 580, "url(#grid)")]
    body.append(text(40, 46, "AI/ML SYSTEMS / BACKEND INFRASTRUCTURE", 13, MUTED, extra='letter-spacing="3"'))
    body.append(text(960, 46, "@" + d["login"], 13, MUTED, "end"))
    body.append(text(42, 126, "HELLO, WORLD. I'M", 15, BLUE, extra='letter-spacing="5"'))
    for i, word in enumerate(d["name"].split()[:2]):
        y = 212 + i * 88
        bold = 'font-weight="700" letter-spacing="2"'
        for off in (5, 4, 3, 2, 1):
            body.append(text(42 + off, y + off, word, 88, "#1b2a52", extra=bold))
        body.append(text(42, y, word, 88, "url(#weave)", extra=bold + f' stroke="{INK}" stroke-width="1"'))
    body.append(text(42, 370, " / ".join(name for name, _, _ in d["languages"][:4]), 18))
    body.append(text(42, 400, "ML systems · low-latency backends · robotics", 14, MUTED))

    cx, cy = 770, 252
    body.append(f'<circle cx="{cx}" cy="{cy}" r="190" fill="url(#halo)"/><circle cx="{cx}" cy="{cy}" r="190" fill="none" stroke="{DIM}"/>')
    body.append(f'<circle class="spin" cx="{cx}" cy="{cy}" r="181" fill="none" stroke="{BLUE}" stroke-opacity=".7" stroke-width="1.5" stroke-dasharray="110 79.5"/>')
    grid = d["avatar"]["ascii"]
    # Fit the subject, not the whole avatar, to the ring.
    rows = [i for i, row in enumerate(grid) if any(row)] or [0]
    cols = [c for row in grid for c, color in enumerate(row) if color] or [0]
    cell = 270 / max(rows[-1] - rows[0] + 1, max(cols) - min(cols) + 1)
    left, top = cx - cell * (min(cols) + max(cols) + 1) / 2, cy - cell * (rows[0] + rows[-1] + 1) / 2
    glyphs = []
    for r, row in enumerate(grid):
        for c, color in enumerate(row):
            if color:
                lum = sum(int(color[i : i + 2], 16) for i in (1, 3, 5)) / 765
                x, y = left + c * cell, top + (r + 0.85) * cell
                glyphs.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}">{"@" if lum > .75 else "#" if lum > .5 else "+" if lum > .25 else ":"}</text>')
    body.append(f'<g font-size="{cell * 1.25:.1f}" font-weight="700">{"".join(glyphs)}</g>')

    body.append(f'<path d="M40 468H960" stroke="{EDGE}"/>')
    stats = [("REPOSITORIES", d["repos"]), ("STARS", d["stars"]), ("CONTRIBUTIONS", d["contributions"]), ("FOLLOWERS", d["followers"])]
    for i, (label, value) in enumerate(stats):
        x = 42 + i * 236
        body.append(text(x, 502, label, 12, MUTED, extra='letter-spacing="2"') + text(x, 542, f"{value:,}", 31))
        body.append(f'<circle class="glow" cx="{x + 190}" cy="498" r="3.5" fill="{BLUE}"/>')
    return svg(580, f"{d['name']}: {d['contributions']:,} contributions in the last year", "".join(body), defs=defs)


def studio(d):
    """Pixel room at night, on an 8px grid. Monitor = latest commits, books = languages, trophies = stars."""
    b = []
    for x in range(0, W, 80):
        b.append(rect(x, 0, 40, 400, "#121936"))
    b.append(rect(0, 400, W, 120, "#2a2233") + rect(0, 400, W, 8, "#453449"))
    for i, y in enumerate((432, 460, 488)):
        for x in range(-60 + i * 70, W, 210):
            b.append(rect(x, y, 190, 3, "#1f1929"))
    # window
    b.append(rect(40, 56, 232, 184, "#05070f"))
    for x in (48, 160):
        for y in (64, 152):
            b.append(rect(x, y, 104, 80, "#0f2350"))
    for i, (x, y) in enumerate([(64, 88), (104, 76), (128, 112), (72, 176), (120, 208), (184, 200), (232, 168), (176, 80), (248, 216)]):
        b.append(rect(x, y, 4, 4, "#dbe6ff", f'class="glow" style="animation-delay:-{i * .7:.1f}s"'))
    b.append(rect(208, 80, 32, 40, "#f5e6b0") + rect(200, 88, 48, 24, "#f5e6b0") + rect(216, 88, 8, 8, "#d8c88f") + rect(228, 102, 6, 6, "#d8c88f"))
    b.append(rect(32, 240, 248, 12, "#6a4a3a"))
    # name sign
    name = d["name"].upper()
    px = min(5, 380 // (len(name) * 6))
    width = (len(name) * 6 - 1) * px
    sx = 500 - width / 2
    b.append(rect(sx - 22, 34, width + 44, 7 * px + 32, "#05070f") + rect(sx - 16, 40, width + 32, 7 * px + 20, "#f3ead6") + pixels(sx, 50, name, px, "#1a1f33"))
    # clock
    b.append('<circle cx="870" cy="76" r="34" fill="#05070f"/><circle cx="870" cy="76" r="28" fill="#f3ead6"/><path d="M852 68L870 76L888 62" stroke="#1a1f33" stroke-width="5" fill="none"/>')
    # lamp
    b.append('<path d="M322 184H368L416 336H274Z" fill="#f5c84b" opacity=".10"/>')
    b.append(rect(341, 176, 8, 156, "#4b5570") + rect(318, 160, 54, 24, "#f5c84b") + rect(325, 328, 40, 8, "#4b5570"))
    # monitor
    b.append(rect(384, 124, 296, 192, "#3b4766") + rect(392, 132, 280, 172, "#040a1c"))
    b.append(text(402, 152, "$ git log --oneline", 12, "#cdd8f5"))
    for i, (repo, message) in enumerate(d["commits"][:7]):
        b.append(text(402, 172 + i * 18, clip(f"{repo}: {message}", 36), 11.5, "#7ee787"))
    b.append(rect(402, 290, 8, 9, "#7ee787", 'class="blink"'))
    b.append(rect(512, 316, 40, 12, "#2c3650") + rect(472, 328, 120, 8, "#2c3650"))
    # desk, mug, chair
    b.append(rect(290, 336, 440, 22, "#6a4a3a") + rect(310, 358, 14, 50, "#513629") + rect(696, 358, 14, 50, "#513629"))
    b.append(rect(690, 308, 28, 28, "#dfe6f7") + rect(718, 314, 8, 14, "#dfe6f7"))
    for i in range(3):
        b.append(rect(692 + i * 9, 290, 4, 12, "#93a0c0", f'class="rise" style="animation-delay:-{i}s"'))
    b.append(rect(466, 368, 88, 12, "#26304d") + rect(504, 380, 12, 28, "#26304d") + rect(482, 404, 56, 8, "#26304d"))
    # shelves
    b.append(rect(764, 212, 200, 12, "#6a4a3a") + rect(764, 296, 200, 12, "#6a4a3a"))
    for i, (_, color, _) in enumerate(d["languages"][:6]):
        h = 48 + (i * 7) % 16
        b.append(rect(772 + i * 28, 212 - h, 22, h, color) + rect(772 + i * 28, 212 - h + 8, 22, 5, "#070b18", 'opacity=".45"'))
    for i in range(min(d["stars"], 6)):
        x = 776 + i * 30
        b.append(rect(x, 268, 20, 12, "#f5c84b") + rect(x + 7, 280, 6, 8, "#d9a92f") + rect(x + 2, 288, 16, 8, "#d9a92f"))
    # plant
    b.append(rect(176, 288, 8, 72, "#2f9e4f") + rect(184, 296, 32, 12, "#3fb950") + rect(144, 308, 32, 12, "#3fb950") + rect(184, 326, 28, 12, "#3fb950") + rect(136, 338, 40, 12, "#2f9e4f"))
    b.append(rect(148, 356, 64, 10, "#7d4a35") + rect(154, 366, 52, 42, "#9c5b3f"))
    # cat
    b.append(rect(792, 392, 32, 10, "#d08b45") + rect(816, 380, 72, 28, "#eba65a") + rect(872, 364, 32, 32, "#eba65a") + rect(872, 356, 8, 8, "#eba65a") + rect(896, 356, 8, 8, "#eba65a"))
    b.append(rect(828, 388, 36, 4, "#d08b45") + rect(880, 380, 6, 3, "#5a3a1f") + rect(892, 380, 6, 3, "#5a3a1f"))
    b.append(pixels(916, 332, "Z", 3, MUTED, 'class="rise"') + pixels(940, 314, "Z", 2, MUTED, 'class="rise" style="animation-delay:-1.7s"'))
    return svg(520, f"Pixel-art desk at night. The monitor shows {d['name']}'s latest public commits", "".join(b), bg="#0f1530")


def stats(d):
    k = d["commits_year"]
    values = [(f"{k / 1000:.1f}K" if k >= 1000 else str(k), "COMMITS"), (str(d["prs"]), "PULL REQS"), (f"{d['streak']}D", "STREAK"), (f"{d['best_streak']}D", "BEST STREAK")]
    body = []
    for i, (value, label) in enumerate(values):
        x = 40 + i * 240
        body.append(pixels(x, 28, value, 6, INK) + pixels(x, 86, label, 2.5, GREEN))
    return svg(126, f"{k:,} commits in the last year, {d['prs']} pull requests, {d['streak']} day streak, best {d['best_streak']} days", "".join(body))


def motion(d):
    b = [heading("CURRENTLY BUILDING", "Ideas taking shape")]
    for i, repo in enumerate(d["active"][:3]):
        x = 46 + i * 312
        b.append(text(x, 164, f"0{i + 1}", 38, BLUE) + f'<path d="M{x} 188H{x + 270}" stroke="{EDGE}"/>')
        b.append(text(x, 224, clip(repo["name"], 24), 18))
        b.append(text(x, 250, f"{repo['lang']} · pushed {repo['pushed']:%d %b %Y}", 13, MUTED))
    return svg(284, "Currently building: " + ", ".join(r["name"] for r in d["active"][:3]), "".join(b))


def spectrum(d):
    b = [heading("TECHNOLOGY SPECTRUM", "The tools behind the work")]
    for i, (name, color, share) in enumerate(d["languages"][:8]):
        x, y = 46 + i % 4 * 234, 154 + i // 4 * 128
        color = visible(color)
        b.append(badge(x + 16, y, name, color, 32) + text(x, y + 44, name, 17) + text(x, y + 66, f"{share:.1f}% weighted share", 12, MUTED))
        b.append(rect(x, y + 78, 190, 4, DIM, 'rx="2"') + rect(x, y + 78, max(4, 190 * share / 100), 4, color, 'rx="2"'))
    rows = math.ceil(min(len(d["languages"]), 8) / 4)
    return svg(136 + rows * 128, "Languages: " + ", ".join(f"{n} {s:.1f}%" for n, _, s in d["languages"][:8]), "".join(b))


def constellation(d):
    spots = [(500, 240, 58), (190, 200, 34), (800, 190, 34), (330, 380, 34), (670, 380, 34), (880, 370, 34)]
    nodes = list(zip(d["featured"], spots))
    cx, cy, _ = spots[0]
    b = [heading("PROJECT CONSTELLATION", "A universe of work")]
    for i in range(46):  # fixed starfield
        h = hashlib.md5(f"star{i}".encode()).digest()
        b.append(f'<circle cx="{40 + h[0] * 3.6:.0f}" cy="{130 + h[1] * 1.3:.0f}" r="{.8 + h[2] / 255:.1f}" fill="{MUTED}" opacity=".35"/>')
    for _, (x, y, _) in nodes[1:]:
        b.append(f'<path class="flow" d="M{cx} {cy}Q{(cx + x) / 2} {max(cy, y)} {x} {y}" fill="none" stroke="{BLUE}" stroke-opacity=".5" stroke-dasharray="5 9"/>')
    for repo, (x, y, r) in nodes:
        color = visible(repo["color"])
        b.append(f'<circle class="spin" cx="{x}" cy="{y}" r="{r + 11}" fill="none" stroke="{color}" stroke-opacity=".5" stroke-dasharray="22 12"/>')
        b.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{BG}"/><circle cx="{x}" cy="{y}" r="{r}" fill="{color}" fill-opacity=".2" stroke="{color}" stroke-width="1.5"/>')
        b.append(badge(x, y, repo["lang"], color, 40 if r > 40 else 28))
        b.append(text(x, y + r + 32, clip(repo["name"], 20), 17, anchor="middle") + text(x, y + r + 52, repo["lang"], 12, MUTED, "middle"))
    return svg(500, "Selected projects: " + ", ".join(r["name"] for r, _ in nodes), "".join(b))


def project(repo):
    color = visible(repo["color"])
    seed = hashlib.sha256(repo["name"].encode()).digest()
    b = [rect(20, 32, 128, 128, color, 'fill-opacity=".2" rx="10"')]
    for r in range(10):  # mirrored 10x10 sprite, unique per repo name
        for c in range(5):
            v = seed[(r * 5 + c) % 32] ^ seed[(r * 7 + c * 3) % 32]
            if v > 110:
                for col in (c, 9 - c):
                    b.append(rect(29 + col * 11, 41 + r * 11, 11, 11, color, "" if v > 170 else 'opacity=".5"'))
    b.append(text(170, 50, clip(repo["name"], 26), 18, extra='font-weight="700"'))
    for i, line in enumerate(wrap(repo["about"], 40, 4)):
        b.append(text(170, 76 + i * 19, line, 12.5, MUTED))
    b.append(pixels(170, 158, f"> {repo['created']:%b %Y}", 2, GREEN))
    b.append(f'<circle cx="{476 - len(repo["lang"]) * 7.8 - 12:.0f}" cy="166" r="5" fill="{color}"/>' + text(476, 170, repo["lang"], 12.5, MUTED, "end"))
    return svg(192, f"{repo['name']}: {repo['about']}", "".join(b), width=496)


def timeline(d):
    b = [heading("PROJECT LAUNCH SEQUENCE", "Where the work went next")]
    repos, y = d["launches"], 264
    step = 800 / max(1, len(repos) - 1)
    b.append(f'<path class="flow" d="M60 {y}H940" stroke="{BLUE}" stroke-opacity=".6" stroke-width="2" stroke-dasharray="8 6"/>')
    for i, repo in enumerate(repos):
        x, color = 100 + i * step, visible(repo["color"])
        b.append(f'<circle cx="{x}" cy="{y}" r="27" fill="{BG}"/><circle class="spin" cx="{x}" cy="{y}" r="27" fill="{color}" fill-opacity=".15" stroke="{color}" stroke-width="2" stroke-dasharray="20 8.3"/>')
        b.append(badge(x, y, repo["lang"], color, 26))
        top = y - 82 if i % 2 == 0 else y + 56
        b.append(text(x, top, f"{repo['created']:%b %Y}", 12, MUTED, "middle") + text(x, top + 22, clip(repo["name"], 26), 15, anchor="middle") + text(x, top + 41, repo["lang"], 12, color, "middle"))
    return svg(400, "Newest projects: " + ", ".join(r["name"] for r in repos), "".join(b))


def energy(d):
    b = [heading("CONTRIBUTION ENERGY", "Every day leaves a trace")]
    peak = max((n for week in d["weeks"] for _, n in week), default=0) or 1
    for w, week in enumerate(d["weeks"]):
        for weekday, n in week:
            level = math.sqrt(n / peak)
            fill, r, op = (BLUE, 2.6 + 6 * level, 0.4 + 0.6 * level) if n else (MUTED, 1.6, 0.3)
            b.append(f'<circle cx="{50 + w * 17.3:.1f}" cy="{152 + weekday * 27}" r="{r:.1f}" fill="{fill}" opacity="{op:.2f}"/>')
    b.append(f'<path d="M46 346H126" stroke="{BLUE}" stroke-width="2"/>')
    b.append(text(46, 378, f"{d['contributions']:,} contributions · {d['active_days']} active days · bigger stars mark busier days", 14, MUTED))
    return svg(408, f"{d['contributions']:,} contributions over {d['active_days']} active days in the last year", "".join(b))
