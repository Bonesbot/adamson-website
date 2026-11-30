"""St. Armands Circle walking map as a 4 x 9 in rack card (two-sided).

Same content and data as build_stac_handout.py, re-laid for the rack-card footprint that print
counters stock. Reuses that script's map drawing, numbering and asset rendering (it is executed
with a narrower map box), then lays out its own page: 4.25 x 9.25 in with 0.125 in bleed, text
inside a 0.25 in safe margin. Live text in Playfair Display / Montserrat / Inter.

Usage (from repo root):
    python3 scripts/handout/build_stac_rackcard.py scripts/handout/data/stac_osm_vec.json <out_dir>
"""
import os, sys, re, math, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_stac_handout.py")).read()
core = src[:src.index("# ---------------- page (5.75 x 8.75")]
for a, b in [
    ("S = 0.80 ", "S = 0.60 "),
    ("MW, MH = 356, 262", "MW, MH = 252, 244"),
    ("return (MW / 2 - 4 + sx * S, MH / 2 - 19 + sy * S)", "return (MW / 2 - 2 + sx * S, MH / 2 - 10 + sy * S)"),
    ("if d < 13.5:", "if d < 11.6:"), ("push = (13.5 - d) / 2", "push = (11.6 - d) / 2"),
    ('r="8.6" fill="none"', 'r="7.3" fill="none"'), ('r="6.2" fill=', 'r="5.3" fill='),
    ("{y + 2.5:.1f}", "{y + 2.1:.1f}"), ("{6.8 if p[\"_n\"] < 10 else 6.1}", "{5.9 if p[\"_n\"] < 10 else 5.3}"),
    ("nx, ny, na = 24, MH - 24, 127", "nx, ny, na = 20, MH - 20, 127"),
]:
    assert a in core, a
    core = core.replace(a, b)
g = {"__file__": os.path.join(HERE, "build_stac_handout.py"), "__name__": "handout_core"}
exec(compile(core, "build_stac_handout.py", "exec"), g)
OUT, Q, pins, PICKS, FONT_CSS = g["OUT"], g["Q"], g["pins"], g["PICKS"], g["FONT_CSS"]
NAVY, GOLD, CREAM, INK, MW, MH = g["NAVY"], g["GOLD"], g["CREAM"], g["INK"], g["MW"], g["MH"]

BLEED, SAFE = 9, 18
PAD = BLEED + SAFE
PW, PH = 4.25, 9.25          # inches incl. bleed

def legend():
    cols = ["", ""]; half = math.ceil(len(pins) / 2)
    for i, p in enumerate(pins):
        star = ' <span class="star">★</span>' if p["name"] in PICKS else ""
        tag = ' <span class="sweet">sweets</span>' if p["_sweet"] else ""
        cols[0 if i < half else 1] += f'<div class="row"><span class="n" style="background:{Q[p["_q"]]["ink"]}">{p["_n"]}</span><span class="nm">{p["_short"]}{star}{tag}</span></div>'
    return f'<div class="col">{cols[0]}</div><div class="col">{cols[1]}</div>'

CSS = f"""
@page {{ size: {PW}in {PH}in; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; font-family: Inter, sans-serif; color:{INK}; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width:{PW}in; height:{PH}in; padding:{PAD}pt; background:{CREAM}; position:relative; overflow:hidden; page-break-after: always; }}
.page:last-child {{ page-break-after: auto; }}
.kicker {{ font-family: Montserrat; font-weight:700; font-size:6.4pt; color:{GOLD}; text-transform:uppercase; margin:0 0 3pt; }}
h1 {{ font-family:'Playfair Display', serif; font-weight:600; font-size:22pt; margin:0; color:{NAVY}; line-height:1; }}
.sub {{ font-size:7.4pt; color:#55656F; margin:4pt 0 6pt; line-height:1.3; }}
.map {{ display:block; width:{MW}pt; height:{MH}pt; border-radius:9pt; }}
.qlegend {{ display:flex; gap:7pt; margin:4pt 0 3pt; font-family:Montserrat; font-weight:600; font-size:6.2pt; text-transform:uppercase; color:#55656F; align-items:center; }}
.qlegend i {{ display:inline-block; width:7pt; height:7pt; border-radius:2pt; margin-right:2.5pt; vertical-align:-1pt; }}
.qlegend .hint {{ margin-left:auto; text-transform:none; font-family:Inter; font-weight:400; }}
.legend {{ display:flex; gap:8pt; }}
.col {{ flex:1; min-width:0; }}
.row {{ display:grid; grid-template-columns:12pt 1fr; column-gap:4pt; align-items:center; font-size:7.4pt; line-height:1.1; padding:1.15pt 0; border-bottom:.4pt solid #E6DFD0; }}
.n {{ color:#fff; font-family:Montserrat; font-weight:700; font-size:6.2pt; width:11.5pt; height:11.5pt; border-radius:50%; display:inline-grid; place-items:center; }}
.nm {{ font-weight:600; color:{NAVY}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.star {{ color:{GOLD}; }}
.sweet {{ font-size:5.2pt; color:#9A4458; font-weight:600; text-transform:uppercase; margin-left:2pt; }}
.promo {{ margin-top:6pt; background:#fff; border:1pt solid {GOLD}; border-radius:9pt; padding:6pt 9pt; display:flex; gap:9pt; align-items:center; }}
.promo .phone {{ width:34pt; height:auto; flex:none; }}
.promo .qr {{ width:60pt; height:60pt; flex:none; }}
.promo .t {{ font-family:Montserrat; font-weight:700; font-size:6.6pt; color:{NAVY}; text-transform:uppercase; margin:0 0 3pt; line-height:1.2; }}
.promo .d {{ font-size:6.6pt; line-height:1.32; color:#55656F; margin:0; }}
.promo .u {{ font-family:Montserrat; font-weight:700; font-size:6.8pt; color:{NAVY}; margin:3pt 0 0; }}
.foot {{ position:absolute; left:{PAD}pt; right:{PAD}pt; bottom:{PAD}pt; font-size:5.4pt; color:#8E9AA3; line-height:1.3; }}
/* back */
h2 {{ font-family:'Playfair Display', serif; font-weight:600; font-size:14.5pt; color:{NAVY}; margin:0 0 4pt; line-height:1.1; }}
.intro {{ display:flex; gap:8pt; align-items:center; margin-bottom:6pt; }}
.intro p {{ font-size:7.2pt; line-height:1.36; color:#3B4A55; margin:0; }}
.intro img {{ width:52pt; height:52pt; flex:none; }}
.tw {{ display:flex; gap:7pt; background:#fff; border:1pt solid #E4DCCB; border-radius:8pt; overflow:hidden; margin-bottom:4pt; }}
.tw .ph {{ width:74pt; flex:none; background-size:cover; background-position:center; min-height:40pt; }}
.tw .b {{ padding:4pt 6pt 4pt 0; min-width:0; }}
.tw .p {{ font-family:Montserrat; font-weight:700; font-size:7.3pt; color:{NAVY}; line-height:1.15; }}
.tw .a {{ font-size:6.4pt; color:#55656F; line-height:1.28; margin-top:1pt; }}
.tw .pr {{ font-family:Montserrat; font-weight:700; font-size:6.4pt; color:{GOLD}; margin-top:1.5pt; }}
.tw .pr span {{ color:#8E9AA3; font-weight:600; }}
.credit {{ font-size:5.2pt; color:#9AA5AD; margin:0 0 5pt; line-height:1.25; }}
.band {{ background:{NAVY}; color:#fff; border-radius:9pt; padding:7pt 10pt; margin-bottom:5pt; }}
.band .top {{ display:flex; justify-content:space-between; align-items:baseline; gap:8pt; }}
.band .big {{ font-family:'Playfair Display', serif; font-size:11.5pt; line-height:1.1; }}
.band .num {{ font-family:Montserrat; font-weight:700; font-size:11pt; color:{GOLD}; white-space:nowrap; }}
.band .s {{ font-size:6.5pt; color:#C8D3DB; margin-top:3pt; line-height:1.3; }}
.card {{ background:#fff; border:1pt solid #E4DCCB; border-radius:9pt; padding:6pt 9pt; margin-bottom:5pt; }}
.card h3 {{ font-family:Montserrat; font-weight:700; font-size:7pt; text-transform:uppercase; color:{GOLD}; margin:0 0 2pt; }}
.card p {{ font-size:6.8pt; line-height:1.34; margin:0; color:#3B4A55; }}
.life {{ display:flex; gap:8pt; align-items:center; }}
.life ul {{ margin:2pt 0 0; padding:0; list-style:none; }}
.life li {{ font-size:6.9pt; line-height:1.32; color:{NAVY}; font-weight:600; white-space:nowrap; }}
.life li span {{ color:{GOLD}; margin-right:3pt; }}
.life .q {{ margin-left:auto; text-align:center; flex:none; }}
.life .q img {{ width:50pt; height:50pt; display:block; }}
.life .q small {{ font-family:Montserrat; font-weight:700; font-size:5.6pt; color:{NAVY}; }}
table.mkt {{ border-collapse:collapse; width:100%; font-size:6.6pt; }}
table.mkt th {{ font-family:Montserrat; font-weight:700; font-size:5.4pt; text-transform:uppercase; color:#55656F; text-align:right; padding:0 0 2pt; border-bottom:.6pt solid {GOLD}; }}
table.mkt th:first-child, table.mkt td:first-child {{ text-align:left; }}
table.mkt td {{ padding:1.5pt 0; border-bottom:.4pt solid #EDE7DA; text-align:right; font-variant-numeric:tabular-nums; }}
table.mkt td:first-child {{ font-weight:600; color:{NAVY}; }}
table.mkt tr.g td {{ font-family:Montserrat; font-weight:700; font-size:5.4pt; text-transform:uppercase; color:#8E9AA3; padding:3pt 0 .5pt; border-bottom:none; text-align:left; }}
.card p.mfoot {{ font-size:5.3pt; color:#8E9AA3; margin:3pt 0 0; line-height:1.3; }}
.contact {{ position:absolute; left:{PAD}pt; right:{PAD}pt; bottom:{PAD}pt; display:flex; align-items:center; gap:8pt; border-top:1pt solid {GOLD}; padding-top:5pt; }}
.contact img {{ height:24pt; }}
.contact .nm2 {{ font-family:'Playfair Display', serif; font-size:10.5pt; color:{NAVY}; line-height:1.05; }}
.contact .r {{ font-size:6pt; color:#55656F; line-height:1.35; }}
.contact .ph2 {{ margin-left:auto; text-align:right; font-family:Montserrat; font-weight:700; font-size:8.6pt; color:{NAVY}; white-space:nowrap; }}
.contact .ph2 small {{ display:block; font-family:Inter; font-weight:400; font-size:5.8pt; color:#55656F; }}
"""

front = f"""
<div class="page">
  <p class="kicker">A walking map · Lido Key, Sarasota</p><h1>St. Armands Circle</h1>
  <p class="sub">Where to eat on the Circle, numbered counter-clockwise. Lido Beach is up (a 5-minute walk), as you see it from our door.</p>
  <img class="map" src="assets/map-st-armands-circle.png" alt="Map of St. Armands Circle">
  <div class="qlegend"><span><i style="background:{Q['GOLD']['fill']}"></i>Gold</span><span><i style="background:{Q['PINK']['fill']}"></i>Pink</span><span><i style="background:{Q['AQUA']['fill']}"></i>Aqua</span><span><i style="background:{Q['PURPLE']['fill']}"></i>Purple</span><span class="hint"><span style="color:{GOLD}">★</span> Ryan's picks</span></div>
  <div class="legend">{legend()}</div>
  <div class="promo"><img class="phone" src="assets/phone-srqmap-circle.png" alt=""><div><p class="t">The live map, on your phone</p><p class="d">Every spot here with Ryan's take, hours and directions, plus beaches, golf and this week's events.</p><p class="u">adamsonfl.com/circle</p></div><img class="qr" src="assets/qr-adamsonfl-circle.png" alt="QR code"></div>
  <div class="foot">Map data © OpenStreetMap contributors (ODbL). Directory checked Oct 2026; the Circle changes, call ahead.</div>
</div>"""

def tower(img, pos, status, name, blurb, price):
    return (f'<div class="tw"><div class="ph" style="background-image:url(\'assets/{img}\');background-position:{pos}"></div><div class="b">'
            f'<div class="p">{name}</div><div class="a">{blurb}</div><div class="pr">{price} <span>· {status}</span></div></div></div>')

back = f"""
<div class="page">
  <p class="kicker">From the office at 423, Gold quadrant</p>
  <h2>Curious what it costs to live a walk from here?</h2>
  <div class="intro"><p>I'm Ryan Adamson, in the Coldwell Banker window on the Circle. Three new buildings worth knowing, and the page that keeps you current on all of them: <b>adamsonfl.com/new-construction</b></p><img src="assets/qr-new-construction.png" alt="QR code"></div>
  {tower('rosewood-residences-lido-hero.jpg', 'center', 'Owners moving in now', 'Rosewood Residences Lido Key', '65 beachfront residences, a 10-minute walk from here.', 'From $6.8M')}
  {tower('ritz-carlton-residences-hero.jpg', 'center', 'Complete, closings underway', 'The Ritz-Carlton Residences, Sarasota Bay', '78 bayfront residences at The Quay.', 'From $4.1M')}
  {tower('mira-mar-terrace.jpg', '55% 40%', 'Under construction, 2029', 'Mira Mar Residences', '70 residences behind the restored 1922 Mira Mar, Palm Ave.', 'From the high $3Ms')}
  <p class="credit">Renderings courtesy of The Ronto Group, Kolter Urban and Seaward Development. Developer pricing as of Nov 2026; pricing and delivery change, scan for the current sheet.</p>
  <div class="band"><div class="top"><div class="big">Text my assistant anything about Sarasota.</div><div class="num">941-XXX-XXXX</div></div><div class="s">Prices on Longboat, which buildings allow rentals, where to eat tonight. Trained on my notes; hands you to me when it matters.</div></div>
  <div class="card"><h3>What does a condo cost here?</h3>
    <table class="mkt"><tr><th>&nbsp;</th><th>Median</th><th>$ / sq ft</th><th>Dues / mo</th><th>Supply</th></tr>
    <tr class="g"><td colspan="5">Built 2000 or later</td></tr>
    <tr><td>Beachfront</td><td>$4.25M</td><td>$1,105</td><td>$5,580</td><td>6.0 mo</td></tr>
    <tr><td>Bayfront</td><td>$2.78M</td><td>$952</td><td>$3,620</td><td>11.0 mo</td></tr>
    <tr><td>Downtown</td><td>$1.48M</td><td>$767</td><td>$1,845</td><td>6.4 mo</td></tr>
    <tr class="g"><td colspan="5">Built before 2000</td></tr>
    <tr><td>Beachfront</td><td>$1.05M</td><td>$726</td><td>$1,720</td><td>4.3 mo</td></tr>
    <tr><td>Bayfront</td><td>$725K</td><td>$489</td><td>$1,640</td><td>6.7 mo</td></tr>
    <tr><td>Downtown</td><td>$682K</td><td>$509</td><td>$1,430</td><td>7.1 mo</td></tr></table>
    <p class="mfoot">Based on information from the Stellar Multiple Listing Service for the 12 months ending Oct 22, 2026. Condo resales; Longboat Key, Lido Key and Downtown Sarasota. Medians.</p></div>
  <div class="card"><h3>Let's find your lifestyle</h3><div class="life"><div><p>Scan, then say one of these:</p><ul><li><span>›</span>"Toes in the sand."</li><li><span>›</span>"Gated golf, two bedrooms."</li><li><span>›</span>"A boat in the backyard."</li><li><span>›</span>"Walk to dinner, no car."</li></ul></div><div class="q"><img src="assets/qr-talk.png" alt="QR code"><small>adamsonfl.com/talk</small></div></div></div>
  <div class="contact"><img src="assets/adamson-group-logo.png" alt=""><div><div class="nm2">Ryan Adamson, PA</div><div class="r">Coldwell Banker Realty · 423 St. Armands Circle<br>AdamsonFL.com</div></div><div class="ph2">(941) 713-9234<small>call or text Ryan</small></div></div>
</div>"""

open(f"{OUT}/stac_rackcard.html", "w").write(f'<!doctype html><html><head><meta charset="utf-8"><title>St. Armands rack card</title><style>{FONT_CSS}\n{CSS}</style></head><body>{front}{back}</body></html>')
pw = f"""
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto('file://{OUT}/stac_rackcard.html', wait_until='networkidle'); await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(600)
        await pg.pdf(path='{OUT}/stac_rackcard_bleed.pdf', width='{PW}in', height='{PH}in', print_background=True, margin={{'top':'0','right':'0','bottom':'0','left':'0'}})
        await b.close()
asyncio.run(main())
"""
subprocess.run([sys.executable, "-c", pw], check=True, env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers")})
from pypdf import PdfReader, PdfWriter
rd = PdfReader(f"{OUT}/stac_rackcard_bleed.pdf"); wr = PdfWriter()
for pg in rd.pages:
    pg.mediabox.lower_left = (BLEED, BLEED); pg.mediabox.upper_right = (PW * 72 - BLEED, PH * 72 - BLEED); wr.add_page(pg)
wr.write(f"{OUT}/stac_rackcard_trim.pdf")
print("wrote rack card to", OUT)
