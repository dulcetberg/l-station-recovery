"""Build the bergstromgis.com page for the L station recovery post from draft/post.md.

Reuses the site's nav, hero, sidebar and footer from an existing case-study page so they
stay identical, converts the draft's small Markdown subset to HTML, and drops the dark
figures (from make_figures.py) in where the draft has [MAP: ...] / [CHART: ...] / [IMAGE: ...] lines.

Writes into the gis-portfolio repo; commit and push are done separately.
Run:  ~/miniconda3/envs/geo/bin/python site/build_page.py
"""
import html
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE = Path.home() / "gis-portfolio" / "docs"
TEMPLATE = SITE / "work" / "chicagoland-parking.html"
SLUG = "l-station-recovery"
PAGE = SITE / "work" / f"{SLUG}.html"
ASSETS = SITE / SLUG
CARD = SITE / "images" / f"{SLUG}.jpg"
URL = f"https://bergstromgis.com/work/{SLUG}.html"
REPO = "https://github.com/dulcetberg/l-station-recovery"
FIG = ROOT / "figures"

DESCRIPTION = ("Nearly seven years after COVID, Chicagoans ride the 'L' on weekends almost as much as in 2019, but "
               "weekdays are at 64%. Station by station: which came back, which didn't, and why Mondays and Fridays lag.")
OG_ALT = ("Map of Chicago's 'L' stations colored by how many weekday riders each has in 2026 compared with 2019. "
          "Most are at 50 to 80 percent. Cermak-Chinatown and Morgan are busier than in 2019; the Forest Park "
          "branch of the Blue Line is under 50 percent.")

FIGURES = {
    "[CHART: SYSTEM]": ("system_dark.png", "01-system.webp", "",
        "Line chart of average daily entries at all CTA 'L' stations, January to October of each year from 2001 to "
        "2026, as a share of 2019. Weekdays rose to about 108 percent of the 2019 level in 2015, fell to 37 percent "
        "in 2020 and 32 percent in 2021, and have climbed to 64 percent in 2026. Weekends peaked near 122 percent in "
        "2014, fell to under 40 percent in 2020, and have climbed to 91 percent in 2026.",
        "January to October of each year. Weekends are Saturdays and Sundays together."),
    "[CHART: DAY OF WEEK]": ("dow_dark.png", "02-day-of-week.webp", "",
        "Bar chart of weekday 'L' entries in 2026 as a share of 2019 by day of the week. Monday 60 percent "
        "(340,000 vs 569,000 entries), Tuesday 66 percent, Wednesday 67 percent, Thursday 67 percent, Friday 62 "
        "percent (361,000 vs 584,000). Monday and Friday are highlighted.",
        "Average entries per day at all 'L' stations, January to October, 2026 vs 2019."),
    "[MAP: STATIONS]": ("map_dark.png", "03-station-map.webp", "",
        "Map of Chicago with a dot for every 'L' station, sized by its 2019 weekday riders and colored by 2026 "
        "weekday riders as a share of 2019. Most stations are at 50 to 80 percent. Cermak-Chinatown (119 percent) "
        "and Morgan (108 percent) are busier than in 2019. O'Hare is at 88 percent. The Blue Line's Forest Park "
        "branch stations west of downtown are under 50 percent, Forest Park itself 38 percent, and Monroe/State "
        "in the Loop is at 44 percent.",
        "142 stations open through both periods. Bigger dot = busier in 2019. Orange = furthest behind, gray = about average, cream = close to 2019, blue = busier than 2019."),
    "[CHART: STATIONS]": ("stations_dark.png", "04-stations.webp", "",
        "Bar chart of the eight stations that came back most and the eight that came back least, weekday entries "
        "2026 as a share of 2019, among stations with at least 1,000 a day in 2019. Most: Cermak-Chinatown 119 "
        "percent, Morgan 108, Washington/Wabash 98, Grand/Milwaukee 97, Cermak-McCormick Place 92, O'Hare 88, "
        "Sox-35th 83, Addison on the Red Line 81. Least: Harlem-Forest Park 35, Oak Park-Forest Park 36, "
        "Pulaski-Forest Park 37, Forest Park 38, Western-Forest Park 38, Austin-Forest Park 39, Racine 39, "
        "Monroe/State 44.",
        "Stations with at least 1,000 weekday entries a day in 2019. Washington/Wabash is helped by the closure "
        "of nearby State/Lake."),
    "[CHART: DOWNTOWN]": ("downtown_dark.png", "05-downtown.webp", "",
        "Bar chart comparing 2026 with 2019. Downtown stations: weekdays 61 percent, weekends 94 percent. "
        "The rest of the system: weekdays 67 percent, weekends 90 percent.",
        "Downtown is the Loop, Near North, Near West and Near South Side. Every station counts, including "
        "State/Lake (closed in 2026) and Damen on the Green Line (opened 2024)."),
}

STYLE = """<style>
  /* Page-local only. Every colour is a brand.css token. */
  .project-body figure { margin: 2rem 0 0.6rem; }
  .project-body figure img { display: block; width: 100%; height: auto; }
  .project-body figure.wide { max-width: none; width: min(100%, 1000px); }
  .project-body figcaption { font-size: 0.8rem; color: var(--text-muted); margin-top: 0.9rem; line-height: 1.55; max-width: 640px; }
  .scroll { overflow-x: auto; border: 1px solid var(--rule); background: var(--bg-raised); margin: 1.5rem 0; }
  .project-body table { border-collapse: collapse; width: 100%; font-size: 0.88rem; }
  .project-body th { font-size: 0.66rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--text-muted);
    text-align: left; padding: 0.8rem 0.85rem; border-bottom: 1px solid var(--rule); font-weight: 700; white-space: nowrap; }
  .project-body td { padding: 0.7rem 0.85rem; border-bottom: 1px solid var(--rule); vertical-align: top;
    font-variant-numeric: tabular-nums; }
  .project-body th.num, .project-body td.num { text-align: right; }
  .project-body tbody tr:last-child td { border-bottom: none; }
  .figures { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--rule);
    border: 1px solid var(--rule); margin: 0 0 2rem; }
  .figures div { background: var(--bg-raised); padding: 1rem; }
  .figures b { display: block; font-family: var(--font-heading); font-size: 1.5rem; font-weight: 600;
    color: var(--text); font-variant-numeric: tabular-nums; }
  .figures span { display: block; font-size: 0.66rem; letter-spacing: 0.07em; text-transform: uppercase;
    color: var(--text-muted); margin-top: 0.35rem; line-height: 1.4; }
  @media (max-width: 720px) { .figures { grid-template-columns: repeat(2, 1fr); } }
</style>"""

STATS = [("64%", "Of 2019's weekday 'L' riders, January to October 2026"),
         ("91%", "Of 2019's weekend riders"),
         ("60%", "Mondays, the emptiest weekday (Fridays 62%)"),
         ("119%", "Cermak-Chinatown, the station that grew most")]


# ---------- tiny Markdown subset ----------
def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"(https?://[^\s<)]+)", r'<a href="\1">\1</a>', t)
    return t


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def table_html(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.match(r"^\|[-| ]+\|$", r.strip())]
    num = lambda c: bool(re.match(r"^[$\d.,%]+%?$", c))
    cols = len(cells[0])
    is_num = [all(num(r[k]) for r in cells[1:] if r[k]) for k in range(cols)]
    cl = lambda k: ' class="num"' if is_num[k] else ""
    head = "".join(f"<th{cl(k)}>{inline(c)}</th>" for k, c in enumerate(cells[0]))
    body = "".join("<tr>" + "".join(f"<td{cl(k)}>{inline(c)}</td>" for k, c in enumerate(r)) + "</tr>" for r in cells[1:])
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def body_html(md):
    lines, i, out = md.split("\n"), 0, []
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("CHECK:"):
            print("  WARNING: skipping unresolved line:", ln[:90])
            i += 1
        elif "[REPO LINK]" in ln:
            if REPO:
                out.append(f'<p>The code and notebooks are on GitHub: <a href="{REPO}">{REPO.replace("https://", "")}</a></p>')
            i += 1
        elif ln.startswith("Code:"):
            if REPO:
                out.append(f'<p>Code: <a href="{REPO}">{REPO.replace("https://", "")}</a></p>')
            i += 1
        elif ln.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append(table_html(lines[i:j]))
            i = j
        elif re.match(r"^\d+\. ", ln):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                items.append(re.sub(r"^\d+\. ", "", lines[i]).strip()); i += 1
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
        elif not ln or ln.startswith("# ") or ln.startswith("*Subtitle:*") or ln.startswith("*Stats row:*"):
            i += 1
        elif ln in FIGURES:
            _, src, cls, alt, cap = FIGURES[ln]
            w, h = Image.open(ASSETS / src).size
            out.append(f'<figure class="{cls}"><a href="../{SLUG}/{src}" title="Open full size">'
                       f'<img src="../{SLUG}/{src}" width="{w}" height="{h}" loading="lazy" '
                       f'alt="{html.escape(alt)}"></a><figcaption>{inline(cap)} Click to open full size.'
                       f'</figcaption></figure>')
            i += 1
        elif ln.startswith("## "):
            head = ln[3:].strip()
            out.append(f'<h2 id="{slugify(head)}">{inline(head)}</h2>')
            i += 1
        elif ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:].strip()); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
        else:
            j = i
            while (j < len(lines) and lines[j].strip() and not lines[j].startswith(("#", "- ", "[", "|", "CHECK:", "Code:"))
                   and not re.match(r"^\d+\. ", lines[j])):
                j += 1
            out.append(f"<p>{inline(' '.join(x.strip() for x in lines[i:j]))}</p>")
            i = j
    return "\n".join(out)


def field(md, label):
    m = re.search(rf"^\*{label}:\*\s*(.+)$", md, re.M)
    return m.group(1).strip()


# ---------- assets ----------
def build_assets():
    ASSETS.mkdir(exist_ok=True)
    for png, webp, *_ in FIGURES.values():
        Image.open(FIG / png).convert("RGB").save(ASSETS / webp, quality=88)
    hero = Image.open(FIG / "hero_dark.png").convert("RGB").resize((1200, 630), Image.LANCZOS)
    hero.save(ASSETS / "00-hero.webp", quality=88)
    hero.save(CARD, quality=88)


def build():
    md = (ROOT / "draft" / "post.md").read_text()
    title = re.search(r"^# (.+)$", md, re.M).group(1).strip()
    subtitle = field(md, "Subtitle")
    stats_row = [s.strip() for s in field(md, "Stats row").split("·")]

    build_assets()
    t = TEMPLATE.read_text()

    # <head>: title + social metadata, page-local style
    t_title = html.escape(title, quote=False)
    meta = f"""<title>{t_title} &mdash; Brian Bergstrom</title>
<meta name="description" content="{html.escape(DESCRIPTION)}">
<link rel="canonical" href="{URL}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Brian Bergstrom">
<meta property="og:title" content="{t_title} &mdash; Brian Bergstrom">
<meta property="og:description" content="{html.escape(DESCRIPTION)}">
<meta property="og:image" content="https://bergstromgis.com/images/{SLUG}.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(OG_ALT)}">
<meta property="og:url" content="{URL}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t_title} &mdash; Brian Bergstrom">
<meta name="twitter:description" content="{html.escape(DESCRIPTION)}">
<meta name="twitter:image" content="https://bergstromgis.com/images/{SLUG}.jpg">"""
    t = re.sub(r"<title>.*?<meta name=\"twitter:image\"[^>]*>", lambda _: meta, t, count=1, flags=re.S)
    t = re.sub(r"<style>.*?</style>", lambda _: STYLE, t, count=1, flags=re.S)
    # keep the template's #redmap SVG filter: the site header (brand.css) uses it to turn the map red

    stats = "".join(f'<span class="stat">{html.escape(s)}</span>' for s in stats_row)
    figures = "".join(f"<div><b>{b}</b><span>{s}</span></div>" for b, s in STATS)
    EVIDENCE = (f"""    <div class="evidence-panel">
      <p>The notebook and the figure script are in the repo, from downloading 25 years of daily station
      counts to the station-by-station comparison.</p>
      <a class="btn btn-outline" href="{REPO}" target="_blank" rel="noopener">
        View the code <span class="visually-hidden">(opens in a new tab)</span>
      </a>
    </div>""" if REPO else "")
    middle = f"""<a class="breadcrumb" href="../work-personal.html">&larr; Back to personal work</a>

    <header class="project-header">
      <span class="tag tag-personal">Personal &mdash; Data story</span>
      <h1>{t_title}</h1>
      <p class="subtitle">{inline(subtitle)}</p>
      <div class="meta-row">
        {stats}
      </div>
    </header>
  </div>

  <div class="project-hero-media">
    <div class="media-inner">
      <img src="../{SLUG}/00-hero.webp" width="1200" height="630" alt="{html.escape(OG_ALT)}">
    </div>
  </div>

  <div class="project-body">
    <div class="figures">{figures}</div>
{body_html(md)}

{EVIDENCE}
  </div>
    </div>

    <aside class="blog-sidebar\""""
    a = t.index('<a class="breadcrumb"')
    b = t.index('<aside class="blog-sidebar"') + len('<aside class="blog-sidebar"')
    t = t[:a] + middle + t[b:]

    # invisible visit count (no cookies), same GoatCounter account as the CTA elevator page.
    # Added 2026-12-31 because this page was posted to Reddit; pages get the counter when they're promoted.
    COUNTER = '<script data-goatcounter="https://bergstromgis.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
    if "gc.zgo.at/count.js" not in t:
        i = t.rindex("</body>")
        t = t[:i] + "<!-- invisible visit count (no cookies) -->\n" + COUNTER + "\n" + t[i:]
    PAGE.write_text(t)
    print(f"wrote {PAGE} ({len(t):,} bytes) and {len(list(ASSETS.iterdir()))} assets")


if __name__ == "__main__":
    build()
