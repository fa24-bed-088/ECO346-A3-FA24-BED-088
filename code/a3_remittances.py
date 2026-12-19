"""ECO346 Assignment 3 (Section B) - FA24-BED-088 - focus country k = 88 -> Indonesia (IDN)
Everything is read directly from the course repository. Run: python3 code/a3_remittances.py"""
import json, os, numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch, Circle
plt.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans"})

B = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data"
RAW = B + "/external/wb_remittances_raw/"
FIG = os.path.join(os.path.dirname(__file__), "..", "figures"); os.makedirs(FIG, exist_ok=True)
SRC = "World Bank WDI, BX.TRF.PWKR.DT.GD.ZS"
R = {}

# ---- focus country -------------------------------------------------------
N = 88; k = ((N - 1) % 217) + 1
cty = pd.read_csv(B + "/countries.csv")
focus = cty.iloc[k - 1]; FC = focus["iso3"]
R["k"] = k; R["focus"] = focus["country"]; R["focus_iso3"] = FC

# ---- Q1.1 read raw WB file, reshape, drop aggregates ----------------------
wb = pd.read_csv(RAW + "API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv", skiprows=4)
wb = wb.dropna(axis=1, how="all")
md = pd.read_csv(RAW + "Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv").dropna(axis=1, how="all")
chk = wb.merge(md, on="Country Code", how="left", indicator=True)
R["wb_rows"] = len(wb); R["join_both"] = int((chk._merge == "both").sum())
R["join_unmatched"] = chk.loc[chk._merge == "left_only", "Country Name"].tolist()
long = (chk.melt(id_vars=["Country Name", "Country Code", "Region", "IncomeGroup", "_merge"],
                 value_vars=[c for c in wb.columns if c.isdigit()], var_name="year", value_name="remit")
           .assign(year=lambda d: d.year.astype(int)))
ctry = long[long.Region.notna()]                       # aggregates have no Region; unmatched row dropped too
R["economies"] = ctry["Country Code"].nunique()
R["economies_2023"] = int(ctry[(ctry.year == 2023) & ctry.remit.notna()]["Country Code"].nunique())
R["aggregates_removed"] = int(long["Country Code"].nunique() - R["economies"])

# ---- Q1.2 three joins ------------------------------------------------------
world = gpd.read_file(B + "/geo/world_ne110.gpkg")
r23 = ctry[ctry.year == 2023].set_index("Country Code")["remit"].dropna()
keys = {}
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    keys[key] = int(world[key].isin(r23.index).sum())
R["join_counts"] = keys

# ---- Q1.3 anti-joins on best key, recode ----------------------------------
best = max(keys, key=keys.get); R["best_key"] = best
nomatch_map = world[~world[best].isin(r23.index)]
R["map_units_no_value_before"] = len(nomatch_map)
R["iso3_minus99"] = world.loc[world.ISO_A3 == "-99", "ADMIN"].tolist()
nomatch_data = sorted(set(r23.index) - set(world[best]))
R["data_not_on_map"] = nomatch_data                      # includes XKX
world["key"] = world[best]
world.loc[world.ADMIN == "Kosovo", "key"] = "XKX"        # recode: NE has -99, WB uses XKX
world = world.join(r23.rename("r2023"), on="key")
R["final_with_value"] = int(world.r2023.notna().sum())
R["data_with_value_not_on_map_after"] = sorted(set(r23.index) - set(world.key))
R["n_missing_data_but_on_map"] = int((world.r2023.isna() & (world.CONTINENT != "Antarctica")).sum())

# ---- Q1.4 focus country ------------------------------------------------------
fv = r23.get(FC, np.nan)
R["focus_2023"] = None if pd.isna(fv) else float(fv)
R["focus_on_map"] = bool((world.key == FC).any())

# ---- map helpers -----------------------------------------------------------
EE = "EPSG:8857"; WM = "EPSG:3857"
GRAY = "#d9d9d9"
def draw_choropleth(ax, gdf, col, cmap, norm, title_crs=None):
    gdf[gdf[col].isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.3)
    gdf[gdf[col].notna()].plot(ax=ax, column=col, cmap=cmap, norm=norm, edgecolor="white", linewidth=.3)
    ax.set_axis_off()

def add_legend(ax, cmap, labels, title, nodata=True, loc="lower left"):
    hs = [Patch(facecolor=cmap(i), edgecolor="none", label=l) for i, l in enumerate(labels)]
    if nodata: hs.append(Patch(facecolor=GRAY, edgecolor="none", label="No data (gray)"))
    return ax.legend(handles=hs, title=title, loc=loc, frameon=False, fontsize=8, title_fontsize=8.5)

world_noant = world[world.CONTINENT != "Antarctica"].copy()

# ---- Q1.5 Equal Earth map ----------------------------------------------------
bins = [0, 1, 2, 5, 10, 20, 60]
blabels = ["< 1", "1 – 2", "2 – 5", "5 – 10", "10 – 20", "> 20"]
cmap_seq = ListedColormap(plt.get_cmap("YlGnBu")(np.linspace(.12, .95, 6)))
norm_seq = BoundaryNorm(bins, cmap_seq.N)
def remit_map(crs, fname, ax=None, short=False):
    g = world_noant.to_crs(crs)
    own = ax is None
    if own: fig, ax = plt.subplots(figsize=(11, 5.8))
    draw_choropleth(ax, g, "r2023", cmap_seq, norm_seq)
    add_legend(ax, cmap_seq, blabels, "% of GDP", loc="lower left")
    name = "Equal Earth (EPSG:8857)" if crs == EE else "Web Mercator (EPSG:3857)"
    if own:
        ax.set_title("Personal remittances received, 2023 (% of GDP)", fontsize=13, fontweight="bold", loc="left")
        ax.text(0, 1.0, f"Source: {SRC}. Projection: {name}. Antarctica omitted.", transform=ax.transAxes, fontsize=8, va="bottom", color="#444")
        # push title above subtitle
        ax.set_title("Personal remittances received, 2023 (% of GDP)", fontsize=13, fontweight="bold", loc="left", pad=16)
        fig.tight_layout(); fig.savefig(os.path.join(FIG, fname), bbox_inches="tight"); plt.close(fig)
    else:
        ax.set_title(f"{name}", fontsize=10, loc="left")
remit_map(EE, "q1_remittances_2023_equal_earth.svg")

# ---- Q2.1 area shares -------------------------------------------------------------
na = world_noant[["CONTINENT", "geometry"]].copy()
a_wm = na.to_crs(WM).geometry.area; a_ee = na.to_crs(EE).geometry.area
tab = pd.DataFrame({"CONTINENT": na.CONTINENT, "wm": a_wm, "ee": a_ee}).groupby("CONTINENT").sum()
tab = (tab / tab.sum() * 100).round(1)
tab.columns = ["Web Mercator share (%)", "Equal Earth share (%)"]
tab = tab.sort_values("Equal Earth share (%)", ascending=False)
R["area_table"] = tab.reset_index().to_dict("records")
tab.to_csv(os.path.join(FIG, "..", "area_shares.csv"))

# ---- Q2.2 side by side ---------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(16, 4.6), gridspec_kw={"width_ratios": [1, 1.5]})
remit_map(WM, "", ax=axs[0]); remit_map(EE, "", ax=axs[1])
for a in axs: a.get_legend().remove() if a.get_legend() else None
add_legend(axs[1], cmap_seq, blabels, "% of GDP", loc="lower left")
fig.suptitle("Personal remittances received, 2023 (% of GDP) – Web Mercator vs Equal Earth", fontsize=13, fontweight="bold", x=.01, ha="left")
fig.text(.01, .925, f"Source: {SRC}. Left: Web Mercator (EPSG:3857). Right: Equal Earth (EPSG:8857). Antarctica omitted; gray = no data.", fontsize=8.5, color="#444")
fig.tight_layout(rect=[0, 0, 1, .92]); fig.savefig(os.path.join(FIG, "q2_mercator_vs_equal_earth.svg"), bbox_inches="tight"); plt.close(fig)

# ---- Q3 change 2013 -> 2023 -------------------------------------------------------------
p = ctry.pivot(index="Country Code", columns="year", values="remit")
chg = (p[2023] - p[2013]).dropna().rename("chg")
world = world.join(chg, on="key"); world_noant = world[world.CONTINENT != "Antarctica"].copy()
onmap = world[world.chg.notna()]
nm = dict(zip(ctry["Country Code"], ctry["Country Name"]))
R["chg_n_all"] = int(len(chg)); R["chg_n_map"] = int(len(onmap))
R["chg_falls_map"] = int((onmap.chg < 0).sum()); R["chg_rises_map"] = int((onmap.chg > 0).sum()); R["chg_falls_all"] = int((chg < 0).sum())
up = onmap.loc[onmap.chg.idxmax()]; dn = onmap.loc[onmap.chg.idxmin()]
R["max_rise"] = [up.key, nm[up.key], float(up.chg), float(p.loc[up.key, 2013]), float(p.loc[up.key, 2023])]
R["max_fall"] = [dn.key, nm[dn.key], float(dn.chg), float(p.loc[dn.key, 2013]), float(p.loc[dn.key, 2023])]
R["chg_all_extremes"] = [chg.idxmax(), float(chg.max()), chg.idxmin(), float(chg.min())]
R["focus_chg"] = float(chg[FC]) if FC in chg.index else None
R["top5_rise"] = [(nm[k_], round(float(v), 2)) for k_, v in chg.sort_values(ascending=False).head(5).items()]
R["top5_fall"] = [(nm[k_], round(float(v), 2)) for k_, v in chg.sort_values().head(5).items()]

L = float(np.ceil(onmap.chg.abs().max()))              # symmetric limit
edges = np.array([-L, -10, -5, -2, -1, -.25, .25, 1, 2, 5, 10, L])
edges = np.unique(np.concatenate([edges, -edges])) if False else edges
# symmetric by construction: build from positive half
half = [0.25, 1, 2, 5, 10]; half = [h for h in half if h < L]
edges = np.array([-L] + [-h for h in reversed(half)] + half + [L])
assert np.allclose(edges, -edges[::-1])
n = len(edges) - 1
cmap_div = ListedColormap(plt.get_cmap("RdBu")(np.linspace(0.05, 0.95, n)))   # red = fall, blue = rise
norm_div = BoundaryNorm(edges, n)
lab = [f"{edges[i]:g} to {edges[i+1]:g}" for i in range(n)]
lab[0] = f"< {edges[1]:g}"; lab[-1] = f"> {edges[-2]:g}"; lab[n // 2] = f"{edges[n//2]:g} to {edges[n//2+1]:g} (≈ no change)"
fig, ax = plt.subplots(figsize=(11, 5.8))
g = world_noant.to_crs(EE)
draw_choropleth(ax, g, "chg", cmap_div, norm_div)
add_legend(ax, cmap_div, lab, "Change, pp of GDP\n(red = fall, blue = rise;\nmidpoint 0, sides ±%g)" % L)
ax.set_title("Change in personal remittances received, 2013–2023 (percentage points of GDP)", fontsize=13, fontweight="bold", loc="left", pad=16)
ax.text(0, 1.0, f"Source: {SRC}; 2023 minus 2013. Projection: Equal Earth (EPSG:8857). Antarctica omitted; gray = no value in 2013 or 2023.", transform=ax.transAxes, fontsize=8, va="bottom", color="#444")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "q3_change_2013_2023_equal_earth.svg"), bbox_inches="tight"); plt.close(fig)
R["div_limit"] = L

# ---- Bonus: Dorling cartogram -------------------------------------------------------------
pop = pd.read_csv(B + "/wdi_multi.csv")
pop = pop[pop.year == 2023].set_index("iso3")["pop"].dropna()
d = world_noant.to_crs(EE).copy()
d["pop"] = d.key.map(pop)
R["dorling_units_no_pop"] = d.loc[d["pop"].isna(), "ADMIN"].tolist()
d = d[d["pop"].notna()].copy()
def anchor(geom):                                   # centroid of the largest polygon part
    parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    return max(parts, key=lambda q: q.area).centroid
cen = np.array([[anchor(gm).x, anchor(gm).y] for gm in d.geometry])
rad = np.sqrt(d["pop"].values); rad = rad / rad.max() * 1.9e6          # area proportional to population (m)
pos = cen.copy(); rng = np.random.default_rng(88)
for it in range(1500):
    delta = pos[:, None, :] - pos[None, :, :]; dist = np.hypot(delta[..., 0], delta[..., 1]) + 1e-9
    overlap = (rad[:, None] + rad[None, :] + 3e4) - dist; np.fill_diagonal(overlap, 0); overlap = np.clip(overlap, 0, None)
    # larger circles move less (weight by the other's area share)
    w_ = (rad[None, :] ** 2) / (rad[:, None] ** 2 + rad[None, :] ** 2)
    push = ((overlap * w_ / dist)[..., None] * delta).sum(1) * .5
    pull = (cen - pos) * .02
    pos = pos + push + pull
    if overlap.max() < 1e4 and it > 50: break
d["px"], d["py"] = pos[:, 0], pos[:, 1]; d["rad"] = rad
fig, ax = plt.subplots(figsize=(13, 7))
for _, r_ in d.iterrows():
    col = GRAY if pd.isna(r_.r2023) else cmap_seq(norm_seq(r_.r2023))
    ax.add_patch(Circle((r_.px, r_.py), r_.rad, facecolor=col, edgecolor="white", linewidth=.5))
ax.set_aspect("equal"); ax.set_axis_off(); ax.autoscale_view(); ax.set_xlim(d.px.min() - 2.2e6, d.px.max() + 2.2e6); ax.set_ylim(d.py.min() - 2.2e6, d.py.max() + 2.2e6)
big = d.sort_values("pop", ascending=False).head(12)
for _, r_ in big.iterrows(): ax.text(r_.px, r_.py, r_.key, ha="center", va="center", fontsize=7, color="black" if (pd.isna(r_.r2023) or r_.r2023 < 5) else "white")
add_legend(ax, cmap_seq, blabels, "Remittances, % of GDP", loc="lower left")
ax.set_title("Dorling cartogram: remittances received, 2023 (% of GDP); circle area = population 2023", fontsize=13, fontweight="bold", loc="left", pad=16)
ax.text(0, 1.0, f"Source: {SRC}; population from wdi_multi.csv (WDI). Circles positioned from Equal Earth (EPSG:8857) coordinates; Antarctica omitted; gray = no remittance data.", transform=ax.transAxes, fontsize=8, va="bottom", color="#444")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "bonus_dorling_2023.svg"), bbox_inches="tight"); plt.close(fig)
R["dorling_n"] = int(len(d)); R["dorling_n_val"] = int(d.r2023.notna().sum())
share = d.assign(has=d.r2023.notna()).groupby("has")["pop"].sum(); R["pop_share_with_data"] = float(share[True] / share.sum())
hi = d[d.r2023 >= 5]; R["pop_share_ge5"] = float(hi["pop"].sum() / d["pop"].sum())
R["pop_big_low"] = {kk: (None if pd.isna(v) else round(float(v), 2)) for kk, v in d.set_index("key").loc[["IND", "CHN", "IDN", "PAK", "NGA", "BGD", "PHL", "EGY"]]["r2023"].items()}
# mean-by-unit vs population weighted
R["mean_unweighted"] = float(d.r2023.mean()); R["mean_popweighted"] = float(np.average(d.r2023.dropna(), weights=d.loc[d.r2023.notna(), "pop"]))
R["n_units_ge10"] = int((d.r2023 >= 10).sum()); R["pop_share_ge10"] = float(d.loc[d.r2023 >= 10, "pop"].sum() / d["pop"].sum())

json.dump(R, open(os.path.join(os.path.dirname(__file__), "..", "results.json"), "w"), indent=1, default=str)
print(json.dumps(R, indent=1, default=str)); print(tab)
