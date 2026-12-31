"""Generate notebooks/01-which-stations-came-back.ipynb.

Regenerating overwrites the notebook (and Brian's outputs): copy it first.
"""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "01-which-stations-came-back.ipynb"

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 01 · Which L stations came back?

CTA counts every entry through the fare gates at every 'L' station, every day, and the city publishes
the daily totals back to 2001 (dataset `5neh-572f`). This notebook compares **2026 with 2019**, the
last year before COVID:

1. Load and clean the daily counts.
2. **The whole system**, year by year since 2001: weekdays, Saturdays and Sundays.
3. **Day of the week**: are Mondays and Fridays the emptiest?
4. **Station by station**: which came back, which didn't.
5. **Downtown vs the neighbourhoods**, and line by line.
6. **A map** of each station's recovery.
7. Save the tables for the figures and write-up.

⚖️ marks judgement calls. The main one: compare **January to October** of each year, because the data
runs through October 31, 2026.
""")

code("""
import os, json, urllib.request
from pathlib import Path

import polars as pl
import geopandas as gpd
import matplotlib.pyplot as plt

pl.Config(tbl_rows=30, fmt_str_lengths=40, tbl_width_chars=160)

PROJECT = Path(os.environ.get("LS_PROJECT", Path.home() / "l-station-recovery"))
RAW, REF, OUT = PROJECT / "data" / "raw", PROJECT / "data" / "ref", PROJECT / "data" / "processed"
for p in (RAW, REF, OUT):
    p.mkdir(parents=True, exist_ok=True)

DAILY = RAW / "l_daily.csv"
if not DAILY.exists():      # about 1.3 million rows, 60 MB; the portal's old export link is retired
    url = "https://data.cityofchicago.org/resource/5neh-572f.csv?$limit=2000000&$order=date,station_id"
    urllib.request.urlretrieve(url, DAILY)
STOPS = REF / "l_stops.json"            # city dataset 8pix-ypme: stations, lines, locations
if not STOPS.exists():
    urllib.request.urlretrieve("https://data.cityofchicago.org/resource/8pix-ypme.json?$limit=1000", STOPS)
AREAS = REF / "community_areas.geojson"
if not AREAS.exists():
    urllib.request.urlretrieve("https://data.cityofchicago.org/api/geospatial/igwz-8jzy?method=export&format=GeoJSON", AREAS)
print("ready")
""")

md("""
## 1 · Load and clean

Each row is one station on one day: `rides` = entries through the gates. `daytype` is **W** (weekday),
**A** (Saturday) or **U** (Sunday and holidays).

⚖️ 618 station-days in July and August 2011 appear twice with slightly different counts (2,017 vs
2,021, say). They're averaged. That's far from the years compared here.
""")

code("""
raw = pl.read_csv(DAILY, try_parse_dates=True).with_columns(pl.col("date").cast(pl.Date))
print(f"{raw.height:,} rows, {raw['date'].min()} to {raw['date'].max()}, {raw['station_id'].n_unique()} stations")

daily = (raw.group_by("station_id", "date", "daytype").agg(pl.col("rides").mean())
         .with_columns(y=pl.col("date").dt.year(), m=pl.col("date").dt.month(), dow=pl.col("date").dt.weekday()))
names = raw.sort("date").group_by("station_id").agg(pl.col("stationname").last().alias("station"))
print(f"{raw.height - daily.height} duplicate rows folded")
JAN_OCT = pl.col("m") <= 10             # ⚖️ the same ten months in every year
""")

md("""
## 2 · The whole system since 2001

Average daily entries, January to October, by type of day.
""")

code("""
system = daily.group_by("date", "daytype", "y", "m").agg(pl.col("rides").sum())
years = (system.filter(JAN_OCT).group_by("y", "daytype").agg(pl.col("rides").mean())
         .pivot(on="daytype", index="y", values="rides").sort("y")
         .rename({"W": "weekday", "A": "saturday", "U": "sunday"}).select("y", "weekday", "saturday", "sunday"))
base = years.filter(pl.col("y") == 2019)
years = years.with_columns([(pl.col(c) / base[c].item()).alias(f"{c}_vs_2019") for c in ("weekday", "saturday", "sunday")])
print(years.with_columns(pl.col("weekday", "saturday", "sunday").round(0), pl.selectors.ends_with("_vs_2019").round(3)))
""")

code("""
fig, ax = plt.subplots(figsize=(10, 4.5))
for c in ("weekday", "saturday", "sunday"):
    ax.plot(years["y"], years[c] / 1000, marker="o", ms=3, label=c)
ax.set_ylabel("average daily entries (thousands)"); ax.set_ylim(0); ax.legend(); ax.grid(alpha=0.3)
ax.set_title("L entries, January to October of each year")
plt.show()
""")

md("""
## 3 · Day of the week

Weekdays only, January to October. If hybrid work is the story, Mondays and Fridays should have
come back least.
""")

code("""
dow = (system.filter(JAN_OCT & (pl.col("daytype") == "W") & pl.col("y").is_in([2019, 2026]))
       .with_columns(dow=pl.col("date").dt.weekday())
       .group_by("y", "dow").agg(pl.col("rides").mean())
       .pivot(on="y", index="dow", values="rides").sort("dow")
       .with_columns(day=pl.col("dow").replace_strict({1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri"}),
                     vs_2019=pl.col("2026") / pl.col("2019")))
print(dow.select("day", pl.col("2019").round(0), pl.col("2026").round(0), pl.col("vs_2019").round(3)))
""")

md("""
## 4 · Station by station

Average **weekday** entries, January to October, 2026 vs 2019, and the same for weekends (Saturdays
and Sundays together).

⚖️ A station is compared only if it was open through both periods: at least 200 weekdays with data in
each year and no more than 5 days at zero. That drops stations that closed (Randolph/Wabash in 2017,
State/Lake for rebuilding in 2026) and stations that are new since 2019 (Damen on the Green Line, 2024).
""")

code("""
win = daily.filter(JAN_OCT & pl.col("y").is_in([2019, 2026]))
def by_station(f, tag):
    s = (win.filter(f).group_by("station_id", "y")
         .agg(pl.col("rides").mean(), pl.len().alias("days"), (pl.col("rides") == 0).sum().alias("zero"))
         .pivot(on="y", index="station_id", values=["rides", "days", "zero"]))
    return s.rename({c: f"{tag}_{c}" for c in s.columns if c != "station_id"})

wk = by_station(pl.col("daytype") == "W", "wk")
we = by_station(pl.col("daytype") != "W", "we")
st = names.join(wk, on="station_id", how="left").join(we, on="station_id", how="left")
ok = ((pl.col("wk_days_2019") >= 200) & (pl.col("wk_days_2026") >= 200)
      & (pl.col("wk_zero_2019") <= 5) & (pl.col("wk_zero_2026") <= 5))
print("left out:", st.filter(~ok.fill_null(False))["station"].sort().to_list())
everything = st                           # kept for the area and line totals in section 5
st = st.filter(ok).with_columns(
    weekday_vs_2019=pl.col("wk_rides_2026") / pl.col("wk_rides_2019"),
    weekend_vs_2019=pl.col("we_rides_2026") / pl.col("we_rides_2019"))
print(f"{st.height} stations compared; median weekday {st['weekday_vs_2019'].median():.3f}, "
      f"weekend {st['weekend_vs_2019'].median():.3f}")
show = lambda df: df.select("station", pl.col("wk_rides_2019").round(0).alias("weekday_2019"),
                            pl.col("wk_rides_2026").round(0).alias("weekday_2026"),
                            pl.col("weekday_vs_2019").round(3), pl.col("weekend_vs_2019").round(3))
print("Came back most:"); print(show(st.sort("weekday_vs_2019", descending=True).head(15)))
print("Came back least:"); print(show(st.sort("weekday_vs_2019").head(15)))
""")

md("""
## 5 · Downtown vs the neighbourhoods, and by line

Each station is placed in its community area. ⚖️ **Downtown** = the Loop, Near North Side, Near West Side
and Near South Side. A station on several lines counts toward each of them.

⚖️ These totals count **every** station, not just the 142 compared above: State/Lake (closed for rebuilding
all of 2026) counts as zero in 2026, and Damen on the Green Line (opened 2024) as zero in 2019. Otherwise
State/Lake's riders, now entering at nearby Loop stations, would make downtown look better than it is.
""")

code("""
stops = json.loads(STOPS.read_text())
LINES = [("red", "Red"), ("blue", "Blue"), ("brn", "Brown"), ("g", "Green"), ("o", "Orange"),
         ("p", "Purple"), ("pnk", "Pink"), ("y", "Yellow")]
meta = {}
for r in stops:
    m = meta.setdefault(int(r["map_id"]), {"lat": float(r["location"]["latitude"]), "lon": float(r["location"]["longitude"]),
                                           "lines": set()})
    m["lines"] |= {n for k, n in LINES if r.get(k) in (True, "true")}
meta = pl.DataFrame([{"station_id": k, "lat": v["lat"], "lon": v["lon"],
                      "lines": ", ".join(n for _, n in LINES if n in v["lines"])} for k, v in meta.items()])
areas = gpd.read_file(AREAS)[["community", "geometry"]]
DOWNTOWN = ["Loop", "Near North Side", "Near West Side", "Near South Side"]
def place(df):
    df = df.join(meta, on="station_id", how="left")
    pts = gpd.GeoDataFrame(df.select("station_id", "lon", "lat").to_pandas(),
                           geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs=4326)
    pts = gpd.sjoin(pts, areas.to_crs(4326), how="left", predicate="within")
    return (df.join(pl.from_pandas(pts[["station_id", "community"]]), on="station_id", how="left")
            .with_columns(pl.col("community").str.to_titlecase().fill_null("Outside Chicago").alias("community"))
            .with_columns(downtown=pl.col("community").is_in(DOWNTOWN)))

st = place(st)
everything = place(everything.with_columns(pl.col("^w[ke]_rides_20(19|26)$").fill_null(0))
                   .filter((pl.col("wk_rides_2019") > 0) | (pl.col("wk_rides_2026") > 0)))   # drops stations closed before 2019
print("no location:", everything.filter(pl.col("lat").is_null())["station"].to_list())
print("in the totals but not compared:", everything.filter(~pl.col("station_id").is_in(st["station_id"].to_list()))
      .select("station", pl.col("wk_rides_2019", "wk_rides_2026").round(0)))

def rollup(df, key):
    return (df.group_by(key).agg(pl.len().alias("stations"),
                                 pl.col("wk_rides_2019").sum().alias("weekday_2019"), pl.col("wk_rides_2026").sum().alias("weekday_2026"),
                                 pl.col("we_rides_2019").sum().alias("weekend_2019"), pl.col("we_rides_2026").sum().alias("weekend_2026"))
            .with_columns(weekday_vs_2019=(pl.col("weekday_2026") / pl.col("weekday_2019")).round(3),
                          weekend_vs_2019=(pl.col("weekend_2026") / pl.col("weekend_2019")).round(3)))
print(rollup(everything, "downtown").select("downtown", "stations", pl.col("weekday_2019", "weekday_2026").round(0),
                                    "weekday_vs_2019", "weekend_vs_2019"))
by_line = rollup(everything.with_columns(pl.col("lines").str.split(", ")).explode("lines"), "lines").sort("weekday_vs_2019")
by_area = rollup(everything, "downtown")
print(by_line.select("lines", "stations", "weekday_vs_2019", "weekend_vs_2019"))
""")

md("""
## 6 · Map

Colour = weekday entries in 2026 as a share of 2019. Size = how busy the station was in 2019.
""")

code("""
g = gpd.GeoDataFrame(st.to_pandas(), geometry=gpd.points_from_xy(st["lon"], st["lat"]), crs=4326).to_crs(26971)
fig, ax = plt.subplots(figsize=(8, 10))
areas.to_crs(26971).plot(ax=ax, color="#eeeeee", edgecolor="white", linewidth=0.5)
g.sort_values("wk_rides_2019").plot(ax=ax, column="weekday_vs_2019", cmap="RdYlBu", vmin=0.3, vmax=1.1,
                                    markersize=8 + g["wk_rides_2019"] / 120, edgecolor="black", linewidth=0.3, legend=True,
                                    legend_kwds={"shrink": 0.5, "label": "weekday entries, 2026 vs 2019"})
ax.set_axis_off(); plt.show()
""")

md("""
## 7 · Save

`stations.csv` is one row per compared station; `system_years.csv` and `day_of_week.csv` are for the
figures; `by_line.csv` for the write-up.
""")

code("""
st.select("station_id", "station", "lines", "community", "downtown", "lat", "lon",
          pl.col("wk_rides_2019", "wk_rides_2026", "we_rides_2019", "we_rides_2026").round(1),
          pl.col("weekday_vs_2019", "weekend_vs_2019").round(4)).write_csv(OUT / "stations.csv")
years.write_csv(OUT / "system_years.csv")
dow.select("day", "2019", "2026", "vs_2019").write_csv(OUT / "day_of_week.csv")
by_line.write_csv(OUT / "by_line.csv")
by_area.write_csv(OUT / "downtown.csv")
print(sorted(p.name for p in OUT.glob("*.csv")))
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
OUT.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, OUT)
print(f"wrote {OUT}")
