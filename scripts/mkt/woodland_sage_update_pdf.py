"""One-off: Dec 1, 2026 seller market update (first issued Nov 30) for 5654 Woodland Sage Dr as a 2-page Letter PDF.

Usage: python3 scripts/mkt/woodland_sage_update_pdf.py <prom.json> <criteria.json> <out.pdf>
  prom.json / criteria.json are saved responses from the active-comps function
  (subdivision=PROMENADE ESTATES, and the 34238 criteria set the owner page uses).
Addresses in the competition table link to the on-domain IDX detail page, and stay clickable in the PDF.
The dated copy (what changed, views) is hand-set below; re-check it before reusing for another date.
"""
import json, sys, html, pathlib
from playwright.sync_api import sync_playwright

prom, crit, out = sys.argv[1:4]
FONTS = pathlib.Path(__file__).resolve().parents[1] / "handout" / "fonts"
SUBJ = "A4713086"
esc = html.escape
money = lambda n: "—" if n is None else f"${round(n):,}"

rows, seen, subj = [], set(), None
for f in (prom, crit):
    d = json.load(open(f))
    asof = d["asOf"]
    for r in d["rows"]:
        if r["id"] in seen or not r.get("listPrice"): continue
        if r.get("postalCode") and not str(r["postalCode"]).startswith("34238"): continue
        seen.add(r["id"])
        if r["id"] == SUBJ: subj = r
        rows.append(r)
rows.sort(key=lambda r: r["listPrice"])
others = [r for r in rows if r["id"] != SUBJ]
below = sum(1 for r in others if r["listPrice"] < subj["listPrice"])

GAR = {SUBJ: 2}   # MLS export shows 0 garage spaces for 5654; the home has a two-car garage
def gar(r):
    g = GAR.get(r["id"], r.get("garage"))
    return g if g else None          # 0 / blank in the MLS = not reported

def tr(r):
    me = r["id"] == SUBJ
    same = "promenade estates" in (r.get("subdivision") or "").lower()
    cls = "us" if me else ("same" if same else "")
    sub = (r.get("subdivision") or "").split(" Ph ")[0].replace(" On Palmer Ranch", "").replace(" At Palmer Ranch", "")
    badge = '<span class="b us">Your home</span>' if me else ('<span class="b pend">Pending</span>' if r["status"] == "Pending" else "")
    days = str(r["dom"]) + (f' ({r["cdom"]})' if r.get("cdom") and r["cdom"] != r["dom"] else "")
    return (f'<tr class="{cls}"><td class="a"><a href="{esc(r["idxUrl"])}">{esc(r["address"])}</a>{badge}'
            f'<small>{esc(sub)}</small></td>'
            f'<td class="r">{r.get("yearBuilt") or "—"}</td><td class="r">{r["sqft"]:,}</td>'
            f'<td class="r">{r.get("beds") or "—"}</td><td class="r">{r.get("baths") or "—"}</td>'
            f'<td class="r">{gar(r) or "—"}</td><td class="r">{"Yes" if r.get("pool") else "No"}</td>'
            f'<td class="r lp">{money(r["listPrice"])}</td><td class="r">${r["pricePerSqft"]}</td><td class="r">{days}</td>'
            f'<td class="r">{money(r.get("originalListPrice"))}</td></tr>')

def stat_rows():
    import statistics as st
    cols = [("yearBuilt", lambda v: f"{round(v)}"), ("sqft", lambda v: f"{round(v):,}"), ("beds", lambda v: f"{v:.1f}".rstrip("0").rstrip(".")),
            ("baths", lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), ("garage", lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), (None, None),
            ("listPrice", money), ("pricePerSqft", lambda v: f"${round(v)}"), ("dom", lambda v: f"{round(v)}"), ("originalListPrice", money)]
    def vals(k): return [float(v) for v in ((gar(r) if k == "garage" else r.get(k)) for r in rows) if v]
    o = '<tr class="sp"><td colspan="11"></td></tr>'
    for i, (name, fn) in enumerate((("Min", min), ("Median", st.median), ("Average", st.fmean), ("Max", max))):
        o += f'<tr class="st"><td class="lab" colspan="7"><span>{name}</span></td>' + "".join(
            f'<td class="r box">{fmt(fn(vals(k)))}</td>' for k, fmt in cols[6:]) + "</tr>"
    return o

def bars(vals, labels, peak, color="#0A1F3C", w=330, h=120, note_idx=()):
    L, R, T, B = 6, w - 4, 14, h - 18
    mx = max(vals); bw = (R - L) / len(vals); o = [f'<svg viewBox="0 0 {w} {h}" width="100%">']
    o.append(f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="#d9d2c4"/>')
    for i, v in enumerate(vals):
        x = L + i * bw + bw * .14; ww = bw * .72; hh = v / mx * (B - T)
        o.append(f'<rect x="{x:.1f}" y="{B-hh:.1f}" width="{ww:.1f}" height="{max(hh,.8):.1f}" rx="1.5" fill="{"#C9A961" if v == peak else color}"/>')
        if v == peak or i in note_idx:
            o.append(f'<text x="{x+ww/2:.1f}" y="{B-hh-3:.1f}" text-anchor="middle" font-size="8" font-weight="600" fill="#1b2434">{v}</text>')
        if i % 2 == 0: o.append(f'<text x="{x+ww/2:.1f}" y="{B+10}" text-anchor="middle" font-size="7.5" fill="#5c6675">{labels[i]}</text>')
    return "".join(o) + "</svg>"

D = [str(d) for d in range(13, 30)]
LT = [163, 267, 186, 137, 117, 83, 67, 66, 57, 59, 53, 38, 43, 30, 35, 26, 24]      # ListTrac views per day, Nov 13-29
PG = [23, 17, 3, 7, 87, 58, 113, 59, 54, 17, 10, 5, 0, 2, 2, 1, 1, 4]                 # property-page visitors per day

IDX = "https://adamsonfl.com/idx/details/listing/d003/"
def lk(mls, text):
    """Property reference -> on-domain IDX detail page (photos). Active and pending listings only; closed sales are not linked."""
    return f'<a href="{IDX}{mls}">{text}</a>'

def chg(tag, cls, head, body):
    return f'<div class="chg"><div><span class="t {cls}">{tag}</span><b>{head}</b></div><p>{body}</p></div>'

face = "".join(f'@font-face{{font-family:"{fam}";font-weight:{w};src:url("{(FONTS/fn).as_uri()}")}}'
               for fam, w, fn in (("Playfair Display", 600, "PlayfairDisplay-600.ttf"), ("Inter", 400, "Inter-400.ttf"), ("Inter", 500, "Inter-500.ttf"), ("Inter", 600, "Inter-600.ttf")))
css = face + """
@page{size:8.5in 11in;margin:0}
@page land{size:11in 8.5in;margin:0}
.page.land{width:11in;height:8.5in;page:land;padding:.32in .55in .4in}
*{box-sizing:border-box}
body{margin:0;font:9.2pt/1.42 Inter,Arial,sans-serif;color:#1b2434;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:8.5in;height:11in;padding:.5in .55in .45in;position:relative;page-break-after:always;overflow:hidden;background:#fff}
.page:last-child{page-break-after:auto}
h1,h2,.v,.chg b,.les b{font-family:"Playfair Display",Georgia,serif;font-weight:600}
a{color:#0A1F3C;text-decoration:underline;text-decoration-color:#C9A961;text-underline-offset:2px}
.top{background:#0A1F3C;color:#fff;margin:-.5in -.55in 0;padding:.34in .55in .26in}
.eye{font-size:7.6pt;letter-spacing:.14em;text-transform:uppercase;color:#C9A961;font-weight:600}
h1{font-size:25pt;line-height:1.05;margin:5px 0 7px}
.top p{margin:0;color:#dfe5ee;max-width:5.6in;font-size:9.6pt}
.top .by{margin-top:9px;font-size:8.2pt;color:#B4BECD}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin-top:14px}
.tile{border:1px solid #e2dcd0;border-radius:6px;padding:9px 10px;background:#fbf9f5}
.k{font-size:6.6pt;letter-spacing:.09em;text-transform:uppercase;color:#5c6675;font-weight:600}
.v{font-size:16pt;line-height:1.15;margin-top:3px}
.tile.g .v{color:#8a6d2b}
.s{font-size:7.6pt;color:#5c6675;margin-top:3px;line-height:1.35}
h2{font-size:14.5pt;margin:10px 0 3px}
.lead{color:#5c6675;margin:0 0 9px;font-size:8.6pt;max-width:6.6in}
.cols{display:grid;grid-template-columns:1.12fr 1fr;gap:14px}
.grp{font-size:7pt;letter-spacing:.1em;text-transform:uppercase;color:#8a6d2b;font-weight:600;margin:0 0 5px}
.chg{border:1px solid #e2dcd0;border-radius:6px;padding:5px 9px;margin-bottom:4px;break-inside:avoid}
.chg b{font-size:9.6pt}.chg b a{text-decoration-thickness:1px}
.chg p{margin:2px 0 0;color:#5c6675;font-size:7.9pt;line-height:1.36}
.t{display:inline-block;font:600 6pt Inter;letter-spacing:.08em;text-transform:uppercase;border-radius:3px;padding:1.5px 5px;margin-right:6px;vertical-align:1.5px;background:#efeadf}
.t.new{background:#0A1F3C;color:#fff}.t.cut{background:#C9A961;color:#0A1F3C}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:4px}
.chart{border:1px solid #e2dcd0;border-radius:6px;padding:8px 10px 4px}
.chart .k{margin-bottom:2px}
.chart .n{font-size:7.6pt;color:#5c6675;margin:0 0 2px}
.les{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:8px}
.les div{border:1px solid #e2dcd0;border-left:3px solid #C9A961;border-radius:5px;padding:6px 10px;font-size:8.2pt;line-height:1.4}
.land .les div{font-size:7.7pt;line-height:1.34;padding:5px 9px}.land .lead{margin-bottom:6px;max-width:none}.land .foot{bottom:.26in}.land .cap{margin-top:9px}.land .les{margin-top:6px}
table{width:100%;border-collapse:collapse;font-size:8.1pt;font-variant-numeric:tabular-nums}
th{font-size:6.3pt;letter-spacing:.08em;text-transform:uppercase;color:#5c6675;text-align:left;padding:6px 5px;background:#efeadf;font-weight:600;white-space:nowrap}
td{padding:2.5px 7px;border-bottom:1px solid #e2dcd0;vertical-align:top;white-space:nowrap}
td.a{white-space:nowrap;border-left:3px solid transparent;font-weight:500}
tr.same td{background:#faf6ec}tr.same td.a{border-left-color:#C9A961}
tr.us td{background:#0A1F3C;color:#fff;font-weight:600}tr.us a{color:#fff}tr.us small{color:#B4BECD}
td small{display:inline;font-weight:400;color:#5c6675;font-size:6.6pt;margin-left:7px}
.r{text-align:right}
td.lp{font-weight:700}th.lp{color:#1b2434}
i.up{display:inline-block;width:0;height:0;border-left:3.6px solid transparent;border-right:3.6px solid transparent;border-bottom:6px solid #1b2434;margin-left:5px;vertical-align:.5px}
.watch{margin-top:10px;border:1px solid #e2dcd0;border-left:4px solid #C9A961;border-radius:6px;background:#fbf9f5;padding:8px 14px}.watch b{font-family:"Playfair Display",Georgia,serif;font-weight:600;font-size:12pt}.watch p{margin:2px 0 0;font-size:10pt;line-height:1.45}
tr.sp td{border:0;padding:4px 0;background:#fff}
tr.st td{border:0;background:#fff;padding:3.4px 7px}
tr.st td.box{border:1px solid #1b2434;font-weight:600}
tr.st td.lab{padding:0;position:relative}
tr.st td.lab span{position:absolute;right:0;top:-1px;bottom:0;width:78px;display:flex;align-items:center;justify-content:center;border:1px solid #1b2434;border-right:0;font-weight:600;background:#efeadf}
tr.st:last-child td.lab span{bottom:-1px}
.b{display:inline-block;font:600 5.8pt Inter;letter-spacing:.08em;text-transform:uppercase;border-radius:3px;padding:1.5px 5px;margin-left:6px;vertical-align:1.5px}
.b.us{background:#C9A961;color:#0A1F3C}.b.pend{background:#f3e7c4;color:#6b5416}
.cap{font-size:7.3pt;color:#5c6675;margin-top:7px;line-height:1.4}
.foot{position:absolute;left:.55in;right:.55in;bottom:.32in;font-size:6.6pt;color:#5c6675;line-height:1.4;border-top:1px solid #e2dcd0;padding-top:6px}
.foot b{color:#1b2434;font-family:"Playfair Display";font-size:8.2pt;font-weight:600}
.next{background:#0A1F3C;color:#fff;border-radius:6px;padding:11px 14px;margin-top:12px;display:grid;grid-template-columns:1fr auto;gap:16px;align-items:center}
.next b{font-family:"Playfair Display";font-size:11.5pt;font-weight:600}.next span{color:#dfe5ee;font-size:8.4pt}.next a{color:#fff}
"""
page1 = f"""
<div class="page">
 <div class="top"><div class="eye">Market update · December 1, 2026</div><h1>5654 Woodland Sage Drive</h1>
  <p>Eighteen days on the market. What has changed around us since we listed on November 13, who has been looking, and where that leaves our price.</p>
  <div class="by">Prepared for the owners of 5654 Woodland Sage · Ryan Adamson, PA, Coldwell Banker Realty · 941.713.9234</div></div>
 <div class="tiles">
  <div class="tile"><div class="k">Our list price</div><div class="v">$649,000</div><div class="s">Unchanged since we listed. $247 per sq ft on 2,631 sq ft.</div></div>
  <div class="tile"><div class="k">Days on market</div><div class="v">18</div><div class="s">Listed November 13. The six Promenade two-story listings run 6 to 146 days.</div></div>
  <div class="tile g"><div class="k">Promenade since Nov 13</div><div class="v">0 contracts</div><div class="s">Among the homes competing with 5654. Three price cuts and one new listing.</div></div>
  <div class="tile"><div class="k">Online views</div><div class="v">1,525</div><div class="s">Zillow, Realtor.com, Trulia, the MLS and broker sites, plus 442 visitors to our own property page.</div></div>
 </div>
 <h2>What changed since November 13</h2>
 <p class="lead">Every price change, new listing, contract and closing among the homes a buyer would weigh against 5654.</p>
 <div class="cols"><div><div class="grp">Promenade Estates</div>
  {chg("New","new",lk("A4710936","5685 Soft Skies Dr") + " at $660,000","Active Nov 25. 3,377 sq ft, 4 bedrooms, built 2023, lake view: $195 per sq ft. Same plan as 5715 Woodland Sage, which sold for $623,638 in August.")}
  {chg("Price cut","cut",lk("N6146289","5731 Woodland Sage Dr") + ", $635,000 to $615,000","Nov 13, the day we listed. 2,826 sq ft, 4 bedrooms, built 2022, backs to Bay St: $218 per sq ft. 39 days on the market.")}
  {chg("Price cut","cut",lk("A4708679","12704 Lateral Root Dr") + ", now $545,000","Nov 22; first asked $560,000. A smaller home: 2,045 sq ft, 4 bedrooms, 55 days.")}
  {chg("Price cut","cut",lk("A4703360","5740 Woodland Sage Dr") + ", now $515,000","Nov 20; first asked $549,000. A smaller home: 2,045 sq ft, 3 bedrooms, 75 days.")}
  {chg("Pending","",lk("A4698664","5542 Native Henna Ct") + ", asking $978,000","Under contract Nov 22 after 142 days. A three-car pool home, a different buyer from ours, and the only new contract in Promenade since we listed.")}
 </div><div><div class="grp">Palmer Ranch, similar size and price</div>
  {chg("Sold","","5924 Mariposa Ln, $770,000","Isles of Sarasota. Closed Nov 24 after 24 days at 97% of its $795,000 asking price. 2,521 sq ft, 4 bedrooms, with a pool.")}
  {chg("Price cut","cut",lk("TB8466603","4510 Murcia Blvd #16") + ", now $565,000","Prestancia. Cut again Nov 30, its second cut in two weeks; first asked $700,000, listed 305 days. An older home (built 2005) with HOA dues over $1,000 a month.")}
  {chg("No change","","No new contracts in this set","4+ bedrooms, 2,200 to 3,100 sq ft, $450,000 to $800,000: seven active (ours included), one pending from before we listed.")}
  {chg("No change","","No Promenade closings","The last sale is still 5748 Woodland Sage, the lakefront two-story, at $613,000 on October 10.")}
 </div></div>
 <h2>Who has been looking</h2>
 <div class="charts">
  <div class="chart"><div class="k">Listing views per day, all sites · 1,525 total</div><p class="n">Peaked at 267 on our second day; about 25 to 35 a day now. Zillow 598 · MLS and agent portals 272 · Realtor.com 127 · Trulia 102 · broker sites 426.</p>{bars(LT, D, 267, h=80)}</div>
  <div class="chart"><div class="k">Our property page, visitors per day · 442 total</div><p class="n">406 came from Facebook and Instagram, 371 of them November 17 to 21. 248 stayed 30 seconds or more.</p>{bars(PG, D + ['30'], 113, h=80)}</div>
 </div>
 <p class="cap" style="font-size:8.4pt;color:#1b2434"><b>Agents have seen it too.</b> Our open-house email to area agents on November 20 was opened 851 times. <b>Looking, not yet acting.</b> Four buyers have saved the listing and one tapped to call from our page. No written inquiries yet.</p>
 <div class="foot">Views: ListTrac for Stellar MLS, November 13 to December 1, 2026; the daily chart runs to November 29 because Zillow, Realtor.com and Trulia report a day or two late. Property page: adamsonfl.com analytics, November 13 to 30, counting people and excluding robots. November dates on both charts.</div>
</div>"""
page2 = f"""
<div class="page land">
 <div class="eye" style="color:#8a6d2b">5654 Woodland Sage Drive · December 1, 2026</div>
 <h2 style="margin-top:0;font-size:17pt">Current Competition</h2>
 <p class="lead">Every Promenade Estates listing, plus the Palmer Ranch homes a buyer at our size and price would also see, lowest price first. {below} of the {len(others)} are priced below 5654.</p>
 <table><thead><tr><th>Address</th><th class="r">Built</th><th class="r">Heated sf</th><th class="r">Bed</th><th class="r">Bath</th><th class="r">Garage</th><th class="r">Pool</th><th class="r lp">List price<i class="up" title="Sorted low to high"></i></th><th class="r">Per sf</th><th class="r">Days</th><th class="r">Orig. list</th></tr></thead>
 <tbody>{"".join(tr(r) for r in rows)}{stat_rows()}</tbody></table>
 <p class="cap">Gold-edged rows are the other Promenade Estates listings. The summary covers all 18 homes. A dash means the MLS reports no garage figure. Tap an address to open the listing.</p>
 <div class="watch"><b>What we are watching</b><p>{lk("A4710936","5685 Soft Skies Dr")}, the larger home that just launched above us at $660,000 but a much lower $195 per sq ft against our $247; a contract or another cut at {lk("N6146289","5731 Woodland Sage Dr")} just below us; and December traffic.</p></div>
 <div class="foot"><b>The Adamson Group · Coldwell Banker Realty</b><br>Source: Stellar MLS active and pending listings as of the morning of December 1, 2026. Listings are offered by their respective brokerages and are displayed under the Stellar MLS Internet Data Exchange program. Information is deemed reliable but not guaranteed and may have changed since this update. This is a market update prepared for the owners of 5654 Woodland Sage Drive, not an appraisal. Equal Housing Opportunity.</div>
</div>"""
doc = f'<!doctype html><html><head><meta charset="utf-8"><title>5654 Woodland Sage Drive: Market Update, December 1, 2026</title><style>{css}</style></head><body>{page1}{page2}</body></html>'
pathlib.Path(out).with_suffix(".html").write_text(doc, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto(pathlib.Path(out).with_suffix(".html").resolve().as_uri()); pg.wait_for_timeout(600)
    over = pg.evaluate("[...document.querySelectorAll('.page')].map(p=>{const f=p.querySelector('.foot').getBoundingClientRect().top;let m=0;for(const e of p.children){if(!e.classList.contains('foot'))m=Math.max(m,e.getBoundingClientRect().bottom)}return Math.round(f-m)})")
    print("gap above footer per page (px, must be > 0):", over, "| rows:", len(rows), "below:", below)
    pg.pdf(path=out, print_background=True, prefer_css_page_size=True)
    b.close()
