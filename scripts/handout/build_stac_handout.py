"""St. Armands Circle walking-map handout (5.5 x 8.5 in, two-sided) for floor time.

Front: a real plan of the Circle drawn from OpenStreetMap footprints/roads (ODbL), rotated so
John Ringling Blvd toward Lido Beach points up (matches the view from the CB office window),
quadrants tinted in the lamppost banner colours, every restaurant/sweet shop from SRQmap's
St. Armands layer numbered, Ryan's picks starred, and a QR to adamsonfl.com/circle.
Back: listing slots, text line, sign-up, contact strip.

Built to be re-edited in Adobe Express / Canva: live text in Playfair Display, Montserrat and
Inter (all in both apps' font libraries), with only the map, the phone mockup and the QR
flattened to 300-dpi PNGs. Page is 5.75 x 8.75 in (5.5 x 8.5 trim + 0.125 in bleed) with
all text inside a 0.25 in safe margin.

Usage (from repo root):
    python3 scripts/handout/build_stac_handout.py scripts/handout/data/stac_osm_vec.json <out_dir>
Produces <out_dir>/stac_handout_bleed.pdf, stac_handout_trim.pdf and assets/*.png.
"""
import json, math, sys, os, re, subprocess
import segno

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VEC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
vec = json.load(open(VEC))
pins = [p for p in json.load(open(f"{ROOT}/src/data/srqmap-pins.json")) if p.get("place") == "stac" and p.get("group") == "dining"]

# ---------------- geometry ----------------
C = (27.3184, -82.5775)                       # map centre (park)
THETA = math.radians(127)                     # rotate so bearing 233 (John Ringling -> Lido) is up
S = 0.80                                      # pt per metre
MW, MH = 356, 262                             # map box (pt)
def m(lat, lng):                              # lat/lng -> metres east/north of centre
    return ((lng - C[1]) * math.cos(math.radians(C[0])) * 111320, (lat - C[0]) * 111320)
def scr(lat, lng):                            # -> map-box px (origin top-left)
    x, y = m(lat, lng)
    sx = x * math.cos(THETA) + y * math.sin(THETA)
    sy = x * math.sin(THETA) - y * math.cos(THETA)
    return (MW / 2 - 4 + sx * S, MH / 2 - 19 + sy * S)
def bearing(lat, lng):
    x, y = m(lat, lng); return (math.degrees(math.atan2(x, y)) + 360) % 360
def poly(pts): return " ".join(f"{x:.1f},{y:.1f}" for x, y in (scr(*p) for p in pts))
def centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

# quadrants are the sectors between the two boulevards (John Ringling ~60/240, Presidents ~345/165)
def quadrant(b):
    if 345 <= b or b < 60: return "GOLD"
    if 60 <= b < 148: return "AQUA"      # S. Blvd of the Presidents runs at ~150; 22 S (even side) is Purple, 15 S (odd) Aqua
    if 148 <= b < 240: return "PURPLE"
    return "PINK"
Q = {  # banner colours, pulled toward the brand's soft coastal palette
    "GOLD":   dict(fill="#D9B968", ink="#8A6A1E", label="Gold"),
    "PINK":   dict(fill="#E39AAA", ink="#9A4458", label="Pink"),
    "AQUA":   dict(fill="#7CC4C4", ink="#1E6E6E", label="Aqua"),
    "PURPLE": dict(fill="#A896C6", ink="#55407A", label="Purple"),
}
NAVY, GOLD, CREAM, SAND, INK = "#0A2A40", "#C9A961", "#F8F4EB", "#EBE2D0", "#1F2E38"
WATER, PARK, ROAD, ROADLINE, HOUSE = "#CFE1E8", "#CDE0C5", "#FFFFFF", "#D8CFBE", "#E6DCC8"

# ---------------- restaurants (numbered, grouped by quadrant) ----------------
PICKS = {"Columbia Restaurant", "Venezia Italian Restaurant", "Blu Kouzina", "Green Zebra (St Armands)"}
SHORT = {"Nonno Umberto Italian Seafood & Steakhouse": "Nonno Umberto", "River Street Sweets": "River Street", "Settimi's Gelato": "Settimi's", "Cha Cha Coconuts": "Cha Cha Coconuts", "15 South by Napulè": "15 South", "Columbia Restaurant": "Columbia", "Tommy Bahama Restaurant & Bar": "Tommy Bahama",
         "Big Olaf Creamery (St. Armands)": "Big Olaf", "Kilwins Chocolates & Ice Cream": "Kilwins",
         "Green Zebra (St Armands)": "Green Zebra", "Pinchers (opening late 2026)": "Pinchers · late 2026",
         "Ephesus Mediterranean Delights": "Ephesus", "I Love Candy & Ice Cream": "I Love Candy",
         "Cafe on St Armands": "Café on St. Armands", "Venezia Italian Restaurant": "Venezia", "Lynches Pub & Grub": "Lynches Pub"}
def addr_short(a):
    a = a.split(",")[0]
    return (a.replace("St Armands Cir", "St. Armands Cir").replace("John Ringling Blvd", "J. Ringling Blvd")
             .replace("Blvd of the Presidents", "Blvd of Presidents").replace("N Washington Dr", "N. Washington Dr"))
for p in pins:
    p["_q"] = quadrant(bearing(p["lat"], p["lng"]))
    p["_short"] = SHORT.get(p["name"], p["name"])
    p["_sweet"] = bool(re.search(r"ice cream|gelato|chocolate|candy|praline|coffee", p.get("food_style", ""), re.I))
# numbering: #1 Tommy Bahama, then counter-clockwise around the Circle (decreasing bearing)
_tb = next(p for p in pins if p["name"].startswith("Tommy Bahama"))
_b0 = bearing(_tb["lat"], _tb["lng"]) + 0.01
# walk order: ring addresses by angle around the Circle; each side street is inserted where it
# meets the ring and read outbound, the way you would walk it
def _street(p):
    a = p["address"].split(",")[0]; num = re.match(r"(\d+)", a); num = int(num.group(1)) if num else 0
    if "St Armands Cir" in a: return None                                   # on the ring
    side = "even" if num % 2 == 0 else "odd"                                 # which side of the street
    if "John Ringling" in a: return ("JRB-SW" if num < 400 else "JRB-E-" + side)
    return re.sub(r"^\d+\w*\s+", "", a) + "-" + side
_grp = {}
for p in pins:
    st = _street(p); p["_ang"] = (_b0 - bearing(p["lat"], p["lng"])) % 360; p["_r"] = math.hypot(*m(p["lat"], p["lng"]))
    if st: _grp.setdefault(st, []).append(p)
for st, members in _grp.items():
    near = min(members, key=lambda q: q["_r"])
    for q in members: q["_anchor"] = near["_ang"]
pins.sort(key=lambda p: (p.get("_anchor", p["_ang"]), p["_r"] if "_anchor" in p else 0))
for i, p in enumerate(pins, 1): p["_n"] = i

# ---------------- SVG map ----------------
svg = []
svg.append(f'<rect width="{MW}" height="{MH}" fill="{CREAM}"/>')
for w in vec["water"]:
    if len(w["pts"]) > 3 and w["pts"][0] == w["pts"][-1]: svg.append(f'<polygon points="{poly(w["pts"])}" fill="{WATER}"/>')
for w in vec["parks"]:
    if len(w["pts"]) > 3: svg.append(f'<polygon points="{poly(w["pts"])}" fill="{PARK}"/>')
for w in vec["parking"]:
    if len(w["pts"]) > 3:
        svg.append(f'<polygon points="{poly(w["pts"])}" fill="#E8E4DB" stroke="{ROADLINE}" stroke-width=".6"/>')
        cx, cy = scr(*centroid(w["pts"]))
        if 10 < cx < MW - 10 and 10 < cy < MH - 10:
            svg.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" font-family="Montserrat" font-weight="700" font-size="8" fill="#6B7A86" text-anchor="middle">P</text>')
# buildings: commercial ring tinted by quadrant, houses as soft sand
for b in vec["buildings"]:
    if len(b["pts"]) < 4: continue
    la, lo = centroid(b["pts"]); r = math.hypot(*m(la, lo))
    kind = b["tags"].get("building", "yes")
    if kind in ("house", "residential", "apartments", "garage", "shed") or (kind == "yes" and r > 215):
        svg.append(f'<polygon points="{poly(b["pts"])}" fill="{HOUSE}"/>')
    elif kind == "parking":
        svg.append(f'<polygon points="{poly(b["pts"])}" fill="#DDD8CE" stroke="{ROADLINE}" stroke-width=".6"/>')
        cx, cy = scr(la, lo)
        svg.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" font-family="Montserrat" font-weight="700" font-size="8" fill="#6B7A86" text-anchor="middle">P</text>')
    elif r < 215:
        q = Q[quadrant(bearing(la, lo))]
        svg.append(f'<polygon points="{poly(b["pts"])}" fill="{q["fill"]}" fill-opacity=".55" stroke="{q["ink"]}" stroke-opacity=".35" stroke-width=".5"/>')
    else:
        svg.append(f'<polygon points="{poly(b["pts"])}" fill="#E1D8C6"/>')
# roads: casing then fill
def road_w(t):
    h = t.get("highway", "")
    if h in ("primary", "secondary", "tertiary", "primary_link", "secondary_link"): return 11
    if h in ("residential", "unclassified", "living_street"): return 6
    if h == "service": return 2.5
    return 0
road_lines = []
for r in vec["roads"]:
    w = road_w(r["tags"])
    if not w: continue
    road_lines.append((w, poly(r["pts"]), r["tags"]))
for w, pts, t in road_lines:
    svg.append(f'<polyline points="{pts}" fill="none" stroke="{ROADLINE}" stroke-width="{w + 1.4}" stroke-linecap="round" stroke-linejoin="round"/>')
for w, pts, t in road_lines:
    svg.append(f'<polyline points="{pts}" fill="none" stroke="{ROAD}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
# road-name labels along the longest in-box segment of each named street
def label_roads():
    best = {}
    for r in vec["roads"]:
        n = r["tags"].get("name")
        if not n or road_w(r["tags"]) < 6: continue
        pts = [scr(*p) for p in r["pts"]]
        for a, b in zip(pts, pts[1:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if not (22 < mx < MW - 22 and 22 < my < MH - 22): continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L > best.get(n, (0,))[0]: best[n] = (L, mx, my, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
    out = []
    for n, (L, mx, my, ang) in best.items():
        if L < 38: continue
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        short = (n.replace("Boulevard", "Blvd").replace("Drive", "Dr").replace("North ", "N. ").replace("South ", "S. ")
                  .replace("Benjamin Franklin", "Ben Franklin"))
        big = road_w({"highway": "primary"}) and n in ("John Ringling Boulevard", "Boulevard of the Presidents", "South Boulevard of the Presidents", "North Boulevard of the Presidents")
        out.append(f'<text transform="translate({mx:.1f},{my:.1f}) rotate({ang:.1f})" font-family="Inter" font-size="{6.2 if big else 5.4}" font-weight="{600 if big else 500}" fill="#6E7F8C" text-anchor="middle" dy="2" letter-spacing=".04em">{short.upper()}</text>')
    return out
svg += label_roads()
# restaurant markers (nudged apart where storefronts are shoulder to shoulder)
MK = [[*scr(p["lat"], p["lng"])] for p in pins]
for _ in range(60):
    for i in range(len(MK)):
        for j in range(i + 1, len(MK)):
            dx, dy = MK[j][0] - MK[i][0], MK[j][1] - MK[i][1]; d = math.hypot(dx, dy) or .01
            if d < 13.5:
                push = (13.5 - d) / 2; ux, uy = dx / d, dy / d
                MK[i][0] -= ux * push; MK[i][1] -= uy * push; MK[j][0] += ux * push; MK[j][1] += uy * push
for p, (x, y) in zip(pins, MK):
    q = Q[p["_q"]]; star = p["name"] in PICKS
    if star: svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8.6" fill="none" stroke="{GOLD}" stroke-width="1.6"/>')
    svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.2" fill="{q["ink"]}" stroke="#fff" stroke-width="1.3"/>')
    svg.append(f'<text x="{x:.1f}" y="{y + 2.5:.1f}" font-family="Montserrat" font-weight="700" font-size="{6.8 if p["_n"] < 10 else 6.1}" fill="#fff" text-anchor="middle">{p["_n"]}</text>')
# compass (soft)
nx, ny, na = 24, MH - 24, 127
svg.append(f'<g transform="translate({nx},{ny})"><circle r="12" fill="#fff" fill-opacity=".8" stroke="{ROADLINE}" stroke-width=".8"/>'
           f'<g transform="rotate({na})"><polygon points="0,-9 3,0 -3,0" fill="#6E7F8C"/><polygon points="0,9 3,0 -3,0" fill="#CFC9BC"/>'
           f'<text y="-11.5" font-family="Montserrat" font-weight="700" font-size="5.5" fill="#6E7F8C" text-anchor="middle">N</text></g></g>')
MAP_SVG = f'<svg viewBox="0 0 {MW} {MH}" width="{MW}" height="{MH}" xmlns="http://www.w3.org/2000/svg">{"".join(svg)}</svg>'

# ---------------- flattened assets (300 dpi PNG) ----------------
ASSETS = f"{OUT}/assets"; os.makedirs(ASSETS, exist_ok=True)
import shutil as _sh
FONT_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
if os.path.exists(f"{OUT}/fonts"): _sh.rmtree(f"{OUT}/fonts")
_sh.copytree(FONT_SRC, f"{OUT}/fonts")
FONT_CSS = open(f"{FONT_SRC}/fonts.css").read()
open(f"{OUT}/_map.html", "w").write(f'<!doctype html><html><head><meta charset="utf-8"><style>{FONT_CSS} body{{margin:0;background:{CREAM}}}svg{{display:block}}</style></head><body>{MAP_SVG}</body></html>')
QR_URL = "https://adamsonfl.com/circle"
segno.make(QR_URL, error="m").save(f"{ASSETS}/qr-adamsonfl-circle.png", scale=24, border=2, dark=NAVY, light="#FFFFFF")
NC_URL = "https://adamsonfl.com/new-construction/?utm_source=handout&utm_medium=print&utm_campaign=stac-map"
segno.make(NC_URL, error="m").save(f"{ASSETS}/qr-new-construction.png", scale=24, border=2, dark=NAVY, light="#FFFFFF")
TALK_URL = "https://adamsonfl.com/talk"
segno.make(TALK_URL, error="m").save(f"{ASSETS}/qr-talk.png", scale=24, border=2, dark=NAVY, light="#FFFFFF")
_sl = json.load(open(f"{ROOT}/src/data/st-armands-lido-stats.json")); _lb = json.load(open(f"{ROOT}/src/data/longboat-key-stats.json"))
MOS_SL = _sl["marketBalance"]["monthsOfSupplyCondo"]; MOS_LB = _lb["marketBalance"]["monthsOfSupplyCondo"]
PPSF_SL = _sl["metrics"]["avgPricePerSqFt"]; PPSF_LB = _lb["metrics"]["avgPricePerSqFt"]
CASH_LB, CASH_SL = 79, 78   # trailing-12-month closed sales paid cash, 34228 / 34236 (Supabase raw_listings, 2026-10-22)
for _img in ("mira-mar-terrace.jpg", "ritz-carlton-residences-hero.jpg", "rosewood-residences-lido-hero.jpg"):
    _sh.copy(f"{ROOT}/public/images/new-construction/{_img}", f"{ASSETS}/{_img}")

PHONE_W, PHONE_H = 390, 844
render = f"""
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # map @ 300 dpi (pt -> px is 300/72)
        pg = await b.new_page(viewport={{'width': {MW}, 'height': {MH}}}, device_scale_factor=300/72)
        await pg.goto('file://{OUT}/_map.html', wait_until='networkidle'); await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(500)
        await pg.screenshot(path='{ASSETS}/map-st-armands-circle.png', clip={{'x':0,'y':0,'width':{MW},'height':{MH}}})
        # live /circle page as a phone screen
        ctx = await b.new_context(viewport={{'width': {PHONE_W}, 'height': {PHONE_H}}}, device_scale_factor=3, is_mobile=True, has_touch=True,
                                  user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        pg2 = await ctx.new_page()
        await pg2.goto('https://adamsonfl.com/circle', wait_until='networkidle'); await pg2.wait_for_timeout(2500)
        await pg2.screenshot(path='{ASSETS}/_screen.png')
        await b.close()
asyncio.run(main())
"""
subprocess.run([sys.executable, "-c", render], check=True, env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers")})

# phone frame around the screenshot
from PIL import Image, ImageDraw
scr_img = Image.open(f"{ASSETS}/_screen.png").convert("RGBA")
sw, sh = scr_img.size                                   # 1170 x 2532
bez = 54; r_outer = 190; r_inner = 150
W, H = sw + 2 * bez, sh + 2 * bez
frame = Image.new("RGBA", (W + 80, H + 80), (0, 0, 0, 0))
d = ImageDraw.Draw(frame)
# soft shadow
for i, a in ((36, 18), (28, 26), (20, 34)):
    d.rounded_rectangle((40 - i // 2, 40 + 18 - i // 2, 40 + W + i // 2, 40 + 18 + H + i // 2), r_outer + i, fill=(10, 42, 64, a))
d.rounded_rectangle((40, 40, 40 + W, 40 + H), r_outer, fill=(16, 24, 32, 255))
d.rounded_rectangle((40 + 6, 40 + 6, 40 + W - 6, 40 + H - 6), r_outer - 6, outline=(70, 80, 90, 255), width=3)
mask = Image.new("L", (sw, sh), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), r_inner, fill=255)
frame.paste(scr_img, (40 + bez, 40 + bez), mask)
# dynamic island
d.rounded_rectangle((40 + W // 2 - 190, 40 + bez + 30, 40 + W // 2 + 190, 40 + bez + 30 + 100), 50, fill=(16, 24, 32, 255))
frame.save(f"{ASSETS}/phone-srqmap-circle.png")
os.remove(f"{ASSETS}/_screen.png")
import shutil; shutil.copy(f"{ROOT}/public/images/logos/adamson-group-black.png", f"{ASSETS}/adamson-group-logo.png")

# ---------------- legend ----------------
def legend_html():
    cols = ["", ""]; half = math.ceil(len(pins) / 2)
    for i, p in enumerate(pins):
        q = Q[p["_q"]]
        star = ' <span class="star">★</span>' if p["name"] in PICKS else ""
        tag = ' <span class="sweet">sweets</span>' if p["_sweet"] else ""
        cols[0 if i < half else 1] += (f'<div class="row"><span class="n" style="background:{q["ink"]}">{p["_n"]}</span>'
                                      f'<span class="nm">{p["_short"]}{star}{tag}</span></div>')
    return f'<div class="col">{cols[0]}</div><div class="col">{cols[1]}</div>'

# ---------------- page (5.75 x 8.75 with bleed; safe area 0.25 in inside trim) ----------------
BLEED, SAFE = 9, 18           # pt
PAD = BLEED + SAFE            # 27pt from page edge to content
CSS = f"""
@page {{ size: 5.75in 8.75in; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; font-family: Inter, sans-serif; color:{INK}; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width:5.75in; height:8.75in; padding:{PAD}pt {PAD}pt {PAD - 2}pt; background:{CREAM}; position:relative; overflow:hidden; page-break-after: always; }}
.page:last-child {{ page-break-after: auto; }}
h1 {{ font-family:'Playfair Display', serif; font-weight:600; font-size:23pt; margin:0; color:{NAVY}; line-height:1; }}
.kicker {{ font-family: Montserrat, sans-serif; font-weight:700; font-size:6.8pt; color:{GOLD}; text-transform:uppercase; margin:0 0 4pt; }}
.sub {{ font-size:8.2pt; color:#55656F; margin:4pt 0 0; }}
.head {{ display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:6pt; }}
.est {{ font-family:'Playfair Display', serif; font-style:italic; font-size:8pt; color:#7A6A45; text-align:right; line-height:1.25; }}
.map {{ display:block; width:360pt; height:{round(360 * MH / MW)}pt; border-radius:10pt; }}
.qlegend {{ display:flex; gap:9pt; margin:5pt 0 5pt; font-family:Montserrat, sans-serif; font-weight:600; font-size:6.8pt; text-transform:uppercase; color:#55656F; align-items:center; }}
.qlegend i {{ display:inline-block; width:8pt; height:8pt; border-radius:2pt; margin-right:3pt; vertical-align:-1pt; }}
.qlegend .hint {{ margin-left:auto; text-transform:none; font-family:Inter; font-weight:400; font-size:6.8pt; }}
.bottom {{ display:flex; gap:9pt; align-items:stretch; }}
.legend {{ flex:1; display:flex; gap:7pt; }}
.col {{ flex:1; min-width:0; }}
.row {{ display:grid; grid-template-columns:13pt 1fr; column-gap:4pt; align-items:center; font-size:7.6pt; line-height:1.1; padding:2.1pt 0; border-bottom:.4pt solid #E6DFD0; }}
.n {{ color:#fff; font-family:Montserrat; font-weight:700; font-size:6.6pt; width:12pt; height:12pt; border-radius:50%; display:inline-grid; place-items:center; align-self:center; }}
.nm {{ font-weight:600; color:{NAVY}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.ad {{ grid-column:2; font-size:5.2pt; color:#7B8993; margin-top:-1pt; }}
.star {{ color:{GOLD}; }}
.sweet {{ font-size:5.6pt; color:#9A4458; font-weight:600; text-transform:uppercase; margin-left:2pt; }}
.promo {{ width:124pt; flex:none; background:#fff; border:1pt solid {GOLD}; border-radius:9pt; padding:7pt 7pt 6pt; display:flex; flex-direction:column; align-items:center; }}
.promo .t {{ font-family:Montserrat; font-weight:700; font-size:6.4pt; color:{NAVY}; text-transform:uppercase; margin:0 0 5pt; text-align:center; }}
.promo .pair {{ display:flex; gap:6pt; align-items:flex-end; }}
.promo .phone {{ width:46pt; height:auto; display:block; }}
.promo .qrbox {{ display:flex; flex-direction:column; align-items:center; gap:3pt; }}
.promo .qr {{ width:62pt; height:62pt; display:block; }}
.promo .scan {{ font-family:Montserrat; font-weight:700; font-size:6.2pt; text-align:center; line-height:1.2; color:{NAVY}; text-transform:uppercase; }}
.promo .d {{ font-size:6.6pt; line-height:1.32; color:#55656F; margin:5pt 0 0; text-align:center; }}
.promo .u {{ font-family:Montserrat; font-weight:700; font-size:7pt; color:{NAVY}; margin-top:3pt; }}
.foot {{ position:absolute; left:{PAD}pt; right:{PAD}pt; bottom:{PAD}pt; display:flex; justify-content:space-between; gap:12pt; font-size:5.8pt; color:#8E9AA3; }}
/* back */
.life {{ display:flex; flex-direction:column; gap:5pt; align-items:stretch; }}
.life ul {{ margin:4pt 0 0; padding:0; list-style:none; }}
.life li {{ font-size:6.9pt; line-height:1.3; white-space:nowrap; color:{NAVY}; font-weight:600; }}
.life li span {{ color:{GOLD}; margin-right:4pt; }}
.life .qrc {{ flex:none; text-align:center; display:flex; align-items:center; gap:7pt; justify-content:flex-start; }}
.life .qrc img {{ width:56pt; height:56pt; display:block; margin:0; }}
.life .qrc small {{ font-family:Montserrat; font-weight:700; font-size:6.2pt; color:{NAVY}; display:block; line-height:1.3; text-align:left; }}
.nums {{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:6pt; margin-top:4pt; }}
.nums.four {{ grid-template-columns:1fr 1fr; gap:4pt; margin-top:2pt; }}
.card .kick {{ font-family:'Playfair Display', serif; font-style:italic; font-size:7.2pt; color:{NAVY}; margin:-3pt 0 1pt; }}
.stat b i {{ font-style:normal; font-family:Inter; font-weight:400; font-size:7pt; color:#8E9AA3; }}
.stat {{ text-align:center; background:{CREAM}; border-radius:7pt; padding:3pt 3pt; }}
.stat b {{ display:block; font-family:Montserrat; font-weight:700; font-size:9.2pt; color:{NAVY}; line-height:1; white-space:nowrap; }}
.stat small {{ display:block; font-size:5.8pt; color:#55656F; margin-top:1.5pt; line-height:1.2; }}
.card.wide {{ margin-bottom:4pt; padding:5pt 9pt; }}
.inl {{ font-size:6.8pt; line-height:1.4; margin:0; color:#3B4A55; }}
.inl + .inl {{ margin-top:2.5pt; }}
.inl .h {{ font-family:Montserrat; font-weight:700; font-size:6.6pt; text-transform:uppercase; color:{GOLD}; margin-right:4pt; }}
.cols {{ display:grid; grid-template-columns:1fr 1fr; gap:10pt; }}
.events {{ background:#fff; border:1pt solid #E4DCCB; border-radius:9pt; padding:3.5pt 9pt; margin-bottom:4pt; font-size:6.5pt; line-height:1.4; color:#3B4A55; }}
.events b {{ color:{NAVY}; }}
.events .h {{ font-family:Montserrat; font-weight:700; font-size:7pt; color:{GOLD}; text-transform:uppercase; margin-right:6pt; }}
.back h2 {{ font-family:'Playfair Display', serif; font-weight:600; font-size:15.5pt; color:{NAVY}; margin:0 0 2pt; line-height:1.1; }}
.lead {{ font-size:7.6pt; line-height:1.38; color:#3B4A55; margin:0 0 6pt; }}
.slots {{ display:grid; grid-template-columns:repeat(3,1fr); gap:7pt; margin-bottom:4pt; }}
.slot {{ background:#fff; border:1pt solid #E4DCCB; border-radius:8pt; overflow:hidden; }}
.slot .ph {{ height:30pt; background-size:cover; background-position:center; }}
.slot .st {{ display:inline-block; font-family:Montserrat; font-weight:700; font-size:5pt; text-transform:uppercase; color:#fff; background:{NAVY}; border-radius:999pt; padding:2pt 5pt; margin:5pt 0 0 5pt; }}
.nc-head {{ display:flex; align-items:center; gap:9pt; margin:0 0 4pt; }}
.nc-head img {{ width:50pt; height:50pt; flex:none; }}
.nc-head .u {{ font-family:Montserrat; font-weight:700; font-size:6.4pt; color:{NAVY}; }}
.credit {{ font-size:5.4pt; color:#9AA5AD; margin:-3pt 0 4pt; }}
.slot .b {{ padding:4pt 6pt 5pt; }}
.slot .p {{ font-family:Montserrat; font-weight:700; font-size:7.6pt; color:{NAVY}; line-height:1.15; }}
.slot .a {{ font-size:6.5pt; color:#55656F; margin-top:2pt; line-height:1.3; }}
.slot .pr {{ font-family:Montserrat; font-weight:700; font-size:7pt; color:{GOLD}; margin-top:3pt; }}
.slot .f {{ font-size:6pt; color:#7B8993; margin-top:2pt; }}
.band {{ background:{NAVY}; color:#fff; border-radius:10pt; padding:6pt 12pt; margin-bottom:4pt; display:flex; align-items:center; gap:12pt; }}
.band .big {{ font-family:'Playfair Display', serif; font-size:13pt; line-height:1.12; }}
.band .num {{ font-family:Montserrat; font-weight:700; font-size:15pt; color:{GOLD}; white-space:nowrap; }}
.band .s {{ font-size:6.8pt; color:#C8D3DB; margin-top:3pt; }}
.two {{ display:grid; grid-template-columns:1fr 1fr; gap:7pt; margin-bottom:4pt; }}
.two.mk {{ grid-template-columns:140pt 1fr; }}
table.mkt {{ border-collapse:collapse; width:100%; font-size:6.7pt; margin-top:0; }}
table.mkt th {{ font-family:Montserrat; font-weight:700; font-size:5.6pt; text-transform:uppercase; color:#55656F; text-align:right; padding:0 0 2pt; border-bottom:.6pt solid {GOLD}; }}
table.mkt th:first-child, table.mkt td:first-child {{ text-align:left; }}
table.mkt td {{ padding:1.5pt 0; border-bottom:.4pt solid #EDE7DA; text-align:right; font-variant-numeric:tabular-nums; }}
table.mkt td:first-child {{ font-weight:600; color:{NAVY}; }}
table.mkt tr.g td {{ font-family:Montserrat; font-weight:700; font-size:5.6pt; text-transform:uppercase; color:#8E9AA3; padding:3pt 0 .5pt; border-bottom:none; text-align:left; }}
.mfoot {{ font-size:5.9pt; color:#55656F; margin:3pt 0 0; line-height:1.3; }}
.card {{ background:#fff; border:1pt solid #E4DCCB; border-radius:9pt; padding:6pt 9pt; }}
.card h3 {{ font-family:Montserrat; font-weight:700; font-size:7.4pt; text-transform:uppercase; color:{GOLD}; margin:0 0 4pt; }}
.card p {{ font-size:7pt; line-height:1.34; margin:0; color:#3B4A55; }}
.line {{ border-bottom:.7pt solid #B9C2C9; height:9pt; margin-top:4pt; }}
.contact {{ display:flex; align-items:center; gap:10pt; border-top:1pt solid {GOLD}; padding-top:4pt; }}
.contact img {{ height:26pt; }}
.contact .nm2 {{ font-family:'Playfair Display', serif; font-size:11.5pt; color:{NAVY}; line-height:1.05; }}
.contact .r {{ font-size:7pt; color:#55656F; line-height:1.4; }}
.contact .ph2 {{ margin-left:auto; text-align:right; font-family:Montserrat; font-weight:700; font-size:10pt; color:{NAVY}; }}
.contact .ph2 small {{ display:block; font-family:Inter; font-weight:400; font-size:6.6pt; color:#55656F; }}
"""

front = f"""
<div class="page">
  <div class="head">
    <div><p class="kicker">A walking map · Lido Key, Sarasota</p><h1>St. Armands Circle</h1>
      <p class="sub">Where to eat on the Circle, numbered counter-clockwise · Lido Beach is up, as you see it from our door</p></div>
    <div class="est">est. 1926<br>by John Ringling</div>
  </div>
  <img class="map" src="assets/map-st-armands-circle.png" alt="Map of St. Armands Circle">
  <div class="qlegend">
    <span><i style="background:{Q['GOLD']['fill']}"></i>Gold</span><span><i style="background:{Q['PINK']['fill']}"></i>Pink</span>
    <span><i style="background:{Q['AQUA']['fill']}"></i>Aqua</span><span><i style="background:{Q['PURPLE']['fill']}"></i>Purple</span>
    <span class="hint">Colours match the lamppost banners &nbsp;·&nbsp; <span style="color:{GOLD}">★</span> Ryan's picks</span>
  </div>
  <div class="bottom">
    <div class="legend">{legend_html()}</div>
    <div class="promo"><p class="t">The live map, on your phone</p>
      <div class="pair"><img class="phone" src="assets/phone-srqmap-circle.png" alt=""><div class="qrbox"><img class="qr" src="assets/qr-adamsonfl-circle.png" alt="QR code"><span class="scan">Scan for Ryan's notes on every spot</span></div></div>
      <p class="d">Every spot here with Ryan's take, hours and directions, plus beaches, golf and this week's events.</p><p class="u">adamsonfl.com/circle</p></div>
  </div>
  <div class="foot"><span>Map data © OpenStreetMap contributors (ODbL). Directory checked Oct 2026; the Circle changes, call ahead.</span><span>Ryan Adamson, PA · Coldwell Banker Realty · (941) 713-9234</span></div>
</div>"""

back = f"""
<div class="page back">
  <p class="kicker">From the office at 423, Gold quadrant</p>
  <h2>Curious what it costs to live a walk from here?</h2>
  <div class="nc-head"><p class="lead" style="margin:0">I'm Ryan Adamson, in the Coldwell Banker window on the Circle. Three new buildings worth knowing, and the page that keeps you current on all of them: <b>adamsonfl.com/new-construction</b></p><img src="assets/qr-new-construction.png" alt="QR code"></div>
  <div class="slots">
    <div class="slot"><div class="ph" style="background-image:url('assets/rosewood-residences-lido-hero.jpg')"><span class="st">Owners moving in now</span></div><div class="b"><div class="p">Rosewood Residences Lido Key</div><div class="a">65 beachfront residences, a 10-minute walk from here.</div><div class="pr">From $6.8M</div></div></div>
    <div class="slot"><div class="ph" style="background-image:url('assets/ritz-carlton-residences-hero.jpg')"><span class="st">Complete, closings underway</span></div><div class="b"><div class="p">The Ritz-Carlton Residences, Sarasota Bay</div><div class="a">78 bayfront residences at The Quay, full Ritz-Carlton service.</div><div class="pr">From $4.1M</div></div></div>
    <div class="slot"><div class="ph" style="background-image:url('assets/mira-mar-terrace.jpg');background-position:55% 40%"><span class="st">Under construction, 2029</span></div><div class="b"><div class="p">Mira Mar Residences</div><div class="a">70 residences behind the restored 1922 Mira Mar on Palm Ave.</div><div class="pr">From the high $3Ms</div></div></div>
  </div>
  <p class="credit">Renderings courtesy of The Ronto Group, Kolter Urban and Seaward Development. Pricing and delivery change; scan for the current sheet.</p>
  <div class="band"><div><div class="big" style="font-size:12.5pt">Text my assistant anything about Sarasota.</div><div class="s">Prices on Longboat, which buildings allow rentals, where to eat tonight, what insurance really costs. Trained on my notes; hands you to me when it matters.</div></div><div class="num">941-XXX-XXXX</div></div>
  <div class="two mk">
    <div class="card"><h3>Let's find your lifestyle</h3><div class="life"><div><p style="margin-bottom:2pt">Scan, then say one of these:</p><ul><li><span>›</span>"Toes in the sand."</li><li><span>›</span>"Gated golf, two bedrooms."</li><li><span>›</span>"A boat in the backyard."</li><li><span>›</span>"Walk to dinner, no car."</li></ul></div><div class="qrc"><img src="assets/qr-talk.png" alt="QR code"><small>Scan to start<br>adamsonfl.com/talk</small></div></div></div>
    <div class="card"><h3>What does a condo cost here?</h3><p class="kick">Resale medians, rolling 12 months.</p>
      <table class="mkt"><tr><th>&nbsp;</th><th>Median</th><th>$ / sq ft</th><th>Dues / mo</th><th>Supply</th></tr>
      <tr class="g"><td colspan="5">Built 2000 or later</td></tr>
      <tr><td>Beachfront</td><td>$4.25M</td><td>$1,105</td><td>$5,580</td><td>6.0 mo</td></tr>
      <tr><td>Bayfront</td><td>$2.78M</td><td>$952</td><td>$3,620</td><td>11.0 mo</td></tr>
      <tr><td>Downtown</td><td>$1.48M</td><td>$767</td><td>$1,845</td><td>6.4 mo</td></tr>
      <tr class="g"><td colspan="5">Built before 2000</td></tr>
      <tr><td>Beachfront</td><td>$1.05M</td><td>$726</td><td>$1,720</td><td>4.3 mo</td></tr>
      <tr><td>Bayfront</td><td>$725K</td><td>$489</td><td>$1,640</td><td>6.7 mo</td></tr>
      <tr><td>Downtown</td><td>$682K</td><td>$509</td><td>$1,430</td><td>7.1 mo</td></tr>
      </table>
      <p class="mfoot">Beachfront goes under contract in ~2 months, modern bayfront in ~6: that is where the negotiating room is.<br><span style="color:#8E9AA3">Longboat, Lido &amp; Downtown SRQ · rolling 12 months, Stellar MLS · Oct 2026</span></p></div>
  </div>
  <div class="card wide"><p class="inl"><span class="h">Getting around</span> <b>Lido Beach</b> is 5 minutes up John Ringling Blvd (right on Ben Franklin for quieter North Lido) · the <b>Bay Runner trolley</b> is free and links Lido Beach, the Circle and downtown · <b>Parking:</b> 1,600+ city spaces in the Fillmore lot and N. Adams garage.</p>
  <p class="inl"><span class="h">If you only eat here once</span> <b>Columbia</b> for the 1905 salad and sangria · <b>Venezia</b> for pizza and people-watching · <b>Blu Kouzina</b> for octopus and meze · <b>Green Zebra</b> for breakfast before the beach.</p></div>
  <div class="events"><span class="h">2026–27 season</span><b>Oct 31</b> Fright Night · <b>Nov 7</b> Ferraris on the Circle · <b>Nov 14–15</b> Art Festival · <b>Dec 5</b> Holiday Night of Lights · <b>Dec</b> Porsches in the Park · <b>Jan</b> Century of Cars · <b>Jan 30–31</b> Art Festival · <b>May</b> Corvettes · <b>May 29–30</b> Fine Art Festival · <b>June</b> Craft Festival <span style="color:#8E9AA3">(2027 dates TBA)</span></div>
  <div class="contact"><img src="assets/adamson-group-logo.png" alt=""><div><div class="nm2">Ryan Adamson, PA</div><div class="r">Adamson Group · Coldwell Banker Realty<br>423 St. Armands Circle, Sarasota, FL 34236 · AdamsonFL.com</div></div><div class="ph2">(941) 713-9234<small>call or text Ryan directly</small></div></div>
</div>"""

html = f"""<!doctype html><html><head><meta charset="utf-8"><title>St. Armands Circle handout</title>
<style>{FONT_CSS}
{CSS}</style></head><body>{front}{back}</body></html>"""
open(f"{OUT}/stac_handout.html", "w").write(html)

pw = f"""
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto('file://{OUT}/stac_handout.html', wait_until='networkidle'); await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(600)
        await pg.pdf(path='{OUT}/stac_handout_bleed.pdf', width='5.75in', height='8.75in', print_background=True, margin={{'top':'0','right':'0','bottom':'0','left':'0'}})
        await b.close()
asyncio.run(main())
"""
subprocess.run([sys.executable, "-c", pw], check=True, env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers")})
# trim version: crop the bleed off
try:
    from pypdf import PdfReader, PdfWriter
    rd = PdfReader(f"{OUT}/stac_handout_bleed.pdf"); wr = PdfWriter()
    for pg in rd.pages:
        pg.mediabox.lower_left = (BLEED, BLEED); pg.mediabox.upper_right = (414 - BLEED, 630 - BLEED); wr.add_page(pg)
    wr.write(f"{OUT}/stac_handout_trim.pdf")
except Exception as e:
    print("trim pdf skipped:", e)
os.remove(f"{OUT}/_map.html")
print("wrote", OUT, "|", len(pins), "restaurants")
