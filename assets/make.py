"""Generate retro-desktop SVGs for the GitHub profile README (light + dark)."""
import sys, os

OUT = sys.argv[1]

THEMES = {
    "light": dict(bg="#fffcf6", fg="#1c1631", accent="#5a48e0", sky="#9cc3ff",
                  sun="#ff9a2e", dusk="#9b7be6", rose="#ff7a6b", panel="#fffcf6", ground="#1c1631", gn=13),
    "dark": dict(bg="#100d1e", fg="#ece7f7", accent="#a898ff", sky="#26387a",
                 sun="#ffb057", dusk="#5a44a8", rose="#ff7e6b", panel="#171329", ground="#a898ff", gn=7),
}

MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# 4x4 Bayer matrix -> pattern with n of 16 cells lit
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither(pid, n, color, px=3):
    cells = "".join(
        f'<rect x="{x*px}" y="{y*px}" width="{px}" height="{px}"/>'
        for y in range(4) for x in range(4) if BAYER[y][x] < n)
    s = 4 * px
    return (f'<pattern id="{pid}" width="{s}" height="{s}" patternUnits="userSpaceOnUse">'
            f'<g fill="{color}">{cells}</g></pattern>')


# 5x7 pixel glyphs
G = {
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "t": ["01000", "01000", "11110", "01000", "01000", "01001", "00110"],
    "h": ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    " ": ["000"] * 7,
}


def pixel_text(text, x, y, px, color):
    out, cx = [], x
    for ch in text:
        g = G[ch]
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    out.append(f'<rect x="{cx+c*px}" y="{y+r*px}" width="{px}" height="{px}"/>')
        cx += (len(g[0]) + 1) * px
    return f'<g fill="{color}">{"".join(out)}</g>', cx - x - px


def stepped(points, step=6):
    """Quantize a hill outline to a pixel grid for the 1-bit look."""
    return " ".join(f"{round(x/step)*step},{round(y/step)*step}" for x, y in points)


def window(x, y, w, h, title, t, body, shadow=8, bar=30):
    stripes = "".join(
        f'<line x1="{x+38}" y1="{y+9+i*4}" x2="{x+w-12}" y2="{y+9+i*4}"/>' for i in range(4))
    tw = len(title) * 9.6 + 24
    return f'''
  <rect x="{x+shadow}" y="{y+shadow}" width="{w}" height="{h}" fill="{t['fg']}"/>
  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{t['panel']}" stroke="{t['fg']}" stroke-width="3"/>
  <g stroke="{t['fg']}" stroke-width="1.5">{stripes}</g>
  <rect x="{x+12}" y="{y+8}" width="15" height="15" fill="{t['panel']}" stroke="{t['fg']}" stroke-width="2"/>
  <rect x="{x+w/2-tw/2}" y="{y+3}" width="{tw}" height="{bar-6}" fill="{t['panel']}"/>
  <text x="{x+w/2}" y="{y+20}" text-anchor="middle" font-family="{MONO}" font-size="15" font-weight="600" fill="{t['fg']}">{title}</text>
  <line x1="{x}" y1="{y+bar}" x2="{x+w}" y2="{y+bar}" stroke="{t['fg']}" stroke-width="3"/>
  {body}'''


def hero(t):
    W, H = 1200, 480
    defs = "".join([
        dither("sky1", 3, t["sky"]), dither("sky2", 6, t["sky"]), dither("sky3", 10, t["sky"]),
        dither("sun", 12, t["sun"]),
        dither("h1", 5, t["dusk"]), dither("h2", 9, t["dusk"]), dither("h3", t["gn"], t["ground"]),
    ])
    sky = (f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
           f'<rect y="0" width="{W}" height="90" fill="url(#sky3)"/>'
           f'<rect y="90" width="{W}" height="90" fill="url(#sky2)"/>'
           f'<rect y="180" width="{W}" height="110" fill="url(#sky1)"/>')
    sun = (f'<circle cx="960" cy="250" r="78" fill="{t["bg"]}"/>'
           f'<circle cx="960" cy="250" r="78" fill="url(#sun)"/>'
           f'<circle cx="960" cy="250" r="78" fill="none" stroke="{t["sun"]}" stroke-width="3" stroke-dasharray="6 6"/>')
    far = stepped([(0, 330), (120, 300), (260, 318), (420, 280), (600, 300), (760, 270),
                   (920, 292), (1080, 262), (1200, 284), (1200, 480), (0, 480)])
    mid = stepped([(0, 372), (160, 350), (340, 368), (520, 342), (700, 362), (880, 336),
                   (1040, 356), (1200, 340), (1200, 480), (0, 480)])
    near = stepped([(0, 420), (200, 404), (380, 416), (600, 398), (820, 414), (1000, 400),
                    (1200, 410), (1200, 480), (0, 480)])
    hills = (f'<polygon points="{far}" fill="{t["bg"]}"/><polygon points="{far}" fill="url(#h1)"/>'
             f'<polygon points="{mid}" fill="{t["bg"]}"/><polygon points="{mid}" fill="url(#h2)"/>'
             f'<polygon points="{near}" fill="{t["bg"]}"/><polygon points="{near}" fill="url(#h3)"/>')

    wx, wy, ww, wh = 64, 56, 700, 352
    name, _ = pixel_text("Ethan Potts", wx + 44, wy + 64, 8, t["fg"])
    lines = [
        ("Software engineer at SPS Commerce.", t["fg"]),
        ("I build tools that help suppliers get paid.", t["fg"]),
    ]
    txt = "".join(
        f'<text x="{wx+44}" y="{wy+164+i*26}" font-family="{MONO}" font-size="18" fill="{c}">{s}</text>'
        for i, (s, c) in enumerate(lines))
    status = [("building", "evals for agent systems"),
              ("learning", "AI engineering"),
              ("photographing", "Razorback game days")]
    st = "".join(
        f'<text x="{wx+44}" y="{wy+246+i*26}" font-family="{MONO}" font-size="16">'
        f'<tspan fill="{t["accent"]}">&gt; {k.ljust(13)}</tspan><tspan fill="{t["fg"]}" xml:space="preserve"> {v}</tspan></text>'
        for i, (k, v) in enumerate(status))
    cursor_y = wy + 246 + 2 * 26
    cursor = (f'<rect class="cur" x="{wx+44+36*9.63+3}" y="{cursor_y-14}" width="10" height="17" fill="{t["accent"]}"/>')
    body = name + txt + st + cursor

    tag_w = 214
    tag = (f'<rect x="{W-64-tag_w+5}" y="{41}" width="{tag_w}" height="38" fill="{t["fg"]}"/>'
           f'<rect x="{W-64-tag_w}" y="36" width="{tag_w}" height="38" fill="{t["panel"]}" stroke="{t["fg"]}" stroke-width="3"/>'
           f'<text x="{W-64-tag_w/2}" y="61" text-anchor="middle" font-family="{MONO}" font-size="17" font-weight="600" fill="{t["fg"]}">ethanpotts.com</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges" role="img" aria-label="Ethan Potts. Software engineer at SPS Commerce. I build tools that help suppliers get paid.">
  <style>@keyframes b{{50%{{opacity:0}}}}.cur{{animation:b 1.1s steps(1) infinite}}</style>
  <defs>{defs}</defs>
  {sky}{sun}{hills}{tag}
  {window(wx, wy, ww, wh, "about.txt", t, body)}
</svg>'''


def bar(t, label, icon):
    """A thin window title bar used as a section heading."""
    W, H = 1200, 46
    stripes = "".join(
        f'<line x1="40" y1="{12+i*5}" x2="{W-14}" y2="{12+i*5}"/>' for i in range(5))
    tw = len(label) * 11 + 64
    dots = "".join(
        f'<rect x="{W/2-tw/2+14+i*0}" y="15" width="14" height="14" fill="{t[icon]}" stroke="{t["fg"]}" stroke-width="2"/>'
        for i in range(1))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges" role="img" aria-label="{label}">
  <rect x="1.5" y="1.5" width="{W-3}" height="{H-3}" fill="{t['panel']}" stroke="{t['fg']}" stroke-width="3"/>
  <g stroke="{t['fg']}" stroke-width="1.5">{stripes}</g>
  <rect x="12" y="14" width="16" height="16" fill="{t['panel']}" stroke="{t['fg']}" stroke-width="2"/>
  <rect x="{W/2-tw/2}" y="5" width="{tw}" height="{H-10}" fill="{t['panel']}"/>
  {dots}
  <text x="{W/2+12}" y="29" text-anchor="middle" font-family="{MONO}" font-size="18" font-weight="600" fill="{t['fg']}">{label}</text>
</svg>'''


def cert(t):
    """Compact retro 'certificate' window for the MEGA Developer certificate."""
    W, H = 560, 196
    defs = dither("seal", 10, t["sun"], px=2)
    x, y, w, h = 3, 3, W - 14, H - 14
    tx = x + 150
    chips, cx = [], tx
    for m in ["Core", "Agents", "Product", "Takeoff"]:
        cw = len(m) * 8 + 16
        chips.append(f'<rect x="{cx}" y="{y+132}" width="{cw}" height="22" fill="{t["panel"]}" stroke="{t["accent"]}" stroke-width="2"/>'
                     f'<text x="{cx+cw/2}" y="{y+147.5}" text-anchor="middle" font-family="{MONO}" font-size="12.5" fill="{t["accent"]}">{m}</text>')
        cx += cw + 7
    sx, sy = x + 76, y + 108
    body = f'''
  <circle cx="{sx}" cy="{sy}" r="50" fill="url(#seal)"/>
  <circle cx="{sx}" cy="{sy}" r="50" fill="none" stroke="{t['fg']}" stroke-width="3"/>
  <circle cx="{sx}" cy="{sy}" r="33" fill="{t['panel']}" stroke="{t['fg']}" stroke-width="2.5"/>
  <text x="{sx}" y="{sy+1}" text-anchor="middle" font-family="{MONO}" font-size="16" font-weight="700" fill="{t['fg']}">20/20</text>
  <text x="{sx}" y="{sy+16}" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{t['fg']}">solved</text>
  <text x="{tx}" y="{y+70}" font-family="{MONO}" font-size="24" font-weight="700" fill="{t['fg']}">MEGA Developer</text>
  <text x="{tx}" y="{y+94}" font-family="{MONO}" font-size="13.5" fill="{t['fg']}">Building with AI agents · Nov 20, 2026</text>
  <text x="{tx}" y="{y+116}" font-family="{MONO}" font-size="12.5" fill="{t['accent']}">&gt; 20/20 challenges · 12/12 skill cards</text>
  {"".join(chips)}'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges" role="img" aria-label="MEGA Developer certificate, completed November 20, 2026. 20 of 20 challenges solved.">
  <defs>{defs}</defs>
  {window(x, y, w, h, "certificate.pdf", t, body, shadow=8, bar=30)}
</svg>'''


for name, t in THEMES.items():
    with open(os.path.join(OUT, f"hero-{name}.svg"), "w") as f:
        f.write(hero(t))
    for slug, label, icon in [("agents", "agents.log", "accent"),
                              ("projects", "projects.app", "sun"),
                              ("stack", "toolbox", "dusk"),
                              ("contact", "contact.vcf", "rose")]:
        with open(os.path.join(OUT, f"bar-{slug}-{name}.svg"), "w") as f:
            f.write(bar(t, label, icon))
print("ok")
